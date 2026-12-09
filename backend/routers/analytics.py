from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from bisect import bisect_left
from datetime import date, timedelta
from collections import defaultdict
from typing import Callable
from uuid import UUID
import yfinance as yf
import pandas as pd
import numpy as np

from database import get_db
from entitlements import require_capability
from models import Portfolio, Transaction, Benchmark, BenchmarkComponent
from cash_ledger import (TRADE_TYPES, POSITION_TYPES, EXTERNAL_FLOW_TYPES,
                         has_external_cashflows, cash_balance_by_currency, signed_cash)
from routers.portfolios import require_portfolio
from tenancy import PortfolioScope, require_portfolio_scope
from ticker_map import yf_symbol
from transaction_ordering import chronological_key
from routers.portfolio import _xirr, _live_to_usd, _received_dividend_in_currency
import money
import market_data

router = APIRouter(prefix="/analytics", tags=["analytics"])

RISK_FREE_RATE = 0.05
TRADING_DAYS = 252


def _load_close_panel(
    yf_tickers: list[str],
    start: date,
    keep_split: Callable[[str, date], bool] | None = None,
) -> pd.DataFrame:
    """Download as-traded close prices for the given Yahoo symbols. Returns a
    DataFrame indexed by trading day, columns = yf_tickers (or fewer if Yahoo
    has no data for some). Dividends are represented by cash transactions, so
    dividend-adjusted closes would double-count them. Yahoo's Close still
    adjusts for splits with auto_adjust=False; undo that adjustment because
    broker transactions hold the share count applicable on each historical day.
    keep_split(yf_ticker, split_day) returning True leaves that one split
    adjusted, for a ledger that already holds post-split share counts (see
    _ledger_normalized_splits). Empty DataFrame on failure."""
    if not yf_tickers:
        return pd.DataFrame()
    try:
        raw = market_data.download(
            yf_tickers,
            start=start.isoformat(),
            auto_adjust=False,
            actions=True,
            progress=False,
        )
    except Exception:
        return pd.DataFrame()
    if raw is None or raw.empty:
        return pd.DataFrame()
    if isinstance(raw.columns, pd.MultiIndex):
        closes = raw["Close"] if "Close" in raw.columns.get_level_values(0) else pd.DataFrame()
        splits = raw["Stock Splits"] if "Stock Splits" in raw.columns.get_level_values(0) else pd.DataFrame()
        if isinstance(closes, pd.Series):
            closes = closes.to_frame(name=yf_tickers[0])
    elif len(yf_tickers) == 1:
        closes = raw[["Close"]].rename(columns={"Close": yf_tickers[0]}) if "Close" in raw.columns else pd.DataFrame()
        splits = raw[["Stock Splits"]].rename(columns={"Stock Splits": yf_tickers[0]}) if "Stock Splits" in raw.columns else pd.DataFrame()
    else:
        closes = raw["Close"] if "Close" in raw.columns else raw
        splits = pd.DataFrame()
    if closes is None or closes.empty:
        return pd.DataFrame()
    closes = closes.copy()
    for ticker in closes.columns:
        if ticker not in splits:
            continue
        ratios = splits[ticker].reindex(closes.index).fillna(0.0).replace(0.0, 1.0)
        if keep_split is not None:
            for day in ratios.index[ratios != 1.0]:
                if keep_split(ticker, day.date()):
                    ratios[day] = 1.0
        # A split changes the units from its effective date onwards. Only
        # later splits must be undone for a particular historical close.
        future_factor = ratios.iloc[::-1].cumprod().iloc[::-1].shift(-1, fill_value=1.0)
        closes[ticker] = closes[ticker] * future_factor
    return closes.ffill().dropna(how="all")


# Brokers and Yahoo can date the same split a few days apart.
_SPLIT_ROW_WINDOW = timedelta(days=5)


def _ledger_normalized_splits(transactions: list) -> Callable[[str, date], bool]:
    """Tell which Yahoo splits the ledger already holds in post-split units.

    A ledger records a split one of two ways. CSV and Flex imports keep the
    as-traded share counts and add split_close/split_open rows. The T212 API
    sync instead rescales every earlier buy/sell to post-split units and adds
    no rows (t212_corporate_actions.apply_splits). The first needs Yahoo's
    split adjustment undone; the second needs it kept, or the rescaled shares
    are valued at the pre-split price until the split day (BKNG 25:1).
    A split counts as normalized when shares were held going into it and no
    split row is near its date. A position closed before the split has
    as-traded rows, so it still gets the undo."""
    rows_by_symbol: dict[str, list] = defaultdict(list)
    for t in sorted(transactions, key=chronological_key):
        if t.ticker and t.type in ("buy", "sell", "split_open", "split_close"):
            rows_by_symbol[yf_symbol(t.ticker)].append(t)

    def normalized(yf_ticker: str, split_day: date) -> bool:
        rows = rows_by_symbol.get(yf_ticker, [])
        if any(t.type in ("split_open", "split_close")
               and abs(t.date - split_day) <= _SPLIT_ROW_WINDOW for t in rows):
            return False
        held = 0.0
        for t in rows:
            if t.date >= split_day:
                break
            if t.type in ("buy", "split_open"):
                held += t.shares or 0.0
            else:
                held = max(0.0, held - (t.shares or 0.0))
        return held > 1e-9

    return normalized


def _ticker_currencies(originals: list[str]) -> dict[str, str]:
    """Resolve each broker ticker to its listing currency via yfinance. Falls
    back to 'USD'. Notably, LSE tickers may report 'GBp' (pence) — we keep that
    distinction so prices can be divided by 100 later."""
    out: dict[str, str] = {}
    infos = market_data.get_infos(originals)  # one bounded, concurrent batch
    for orig in originals:
        ccy = (infos.get(orig, {}).get("currency") or "USD").strip()
        out[orig] = ccy if ccy else "USD"
    return out


def _ccy_to_usd(ccy: str) -> float:
    """Live conversion factor from a listing currency to USD, applying the
    pence→pound divisor for LSE 'GBp' quotes. Returns 1.0 for USD/unknown."""
    if ccy == "GBp":
        return _live_to_usd("GBP") / 100.0
    return _live_to_usd(ccy or "USD")


def _fx_to_usd_series(currencies: set[str], start: date, index: pd.Index) -> dict[str, pd.Series]:
    """Return a per-currency FX series reindexed onto `index`. GBp shares the
    GBP series (with a pence-to-pound divisor applied later at the price-use
    site, not here)."""
    out: dict[str, pd.Series] = {}
    for ccy in currencies:
        c = "GBP" if ccy == "GBp" else ccy.upper()
        if c == "USD":
            continue
        try:
            raw = market_data.download(f"{c}USD=X", start=start.isoformat(), auto_adjust=True, progress=False)
            if raw is None or raw.empty:
                continue
            col = raw["Close"]
            if isinstance(col, pd.DataFrame):
                col = col.squeeze()
            out[ccy] = col.reindex(index, method="ffill").ffill()
        except Exception:
            pass
    return out


def _price_to_usd(price: float, ccy: str, fx_series: dict[str, pd.Series], idx) -> float:
    """Convert one close price to USD using the given FX series at idx. Returns
    NaN if the FX is missing for a non-USD ccy (caller should skip)."""
    if not pd.notna(price):
        return float("nan")
    divisor = 100.0 if ccy == "GBp" else 1.0
    if ccy == "USD" or ccy == "":
        return float(price) / divisor
    s = fx_series.get(ccy)
    if s is None:
        return float("nan")
    try:
        rate = float(s.loc[idx])
    except Exception:
        return float("nan")
    if not pd.notna(rate) or rate <= 0:
        return float("nan")
    return (float(price) / divisor) * rate


# The display currencies the app offers (Settings). Anything else stays USD.
DISPLAY_CURRENCIES = {"USD", "CZK", "EUR", "GBP", "PLN"}


def _usd_series_to_display(
    V: pd.Series,
    C: pd.Series,
    start_date: date,
    display_currency: str,
) -> tuple[pd.Series, pd.Series]:
    """Convert aligned USD value/flow series to the dashboard display currency.

    Any currency the app offers as a display currency is converted with daily
    FX (live rate when no history exists); USD and anything unknown stay USD,
    so a label never claims a currency the numbers are not in."""
    target = (display_currency or "USD").upper()
    if target not in DISPLAY_CURRENCIES or target == "USD":
        return V, C
    to_usd = _fx_to_usd_series({target}, start_date, V.index).get(target)
    if to_usd is None:
        fallback = _ccy_to_usd(target)
        if not fallback or fallback <= 0:
            return V, C
        factor = pd.Series(1.0 / fallback, index=V.index)
    else:
        factor = 1.0 / to_usd.replace(0, np.nan)
    factor = factor.reindex(V.index, method="ffill").ffill().bfill()
    return V * factor, C * factor


def _get_transactions(db: Session, portfolio: Portfolio):
    rows = (
        db.query(Transaction)
        .filter(
            Transaction.portfolio_id == portfolio.id,
            Transaction.workspace_id == portfolio.workspace_id,
        )
        .order_by(Transaction.date)
        .all()
    )
    # Single choke point for position analytics: cash-only rows never reach
    # holdings/tax math, while corporate actions must remain present so share
    # counts and FIFO cost bases survive stock splits.
    return [t for t in rows if t.type in POSITION_TYPES and t.ticker]


def _load_scope_rows(db: Session, scope: PortfolioScope) -> list:
    """Every transaction of the scope's portfolios, oldest first. Always
    filtered by the scope's workspace as well (RLS is the second layer)."""
    return (
        db.query(Transaction)
        .filter(
            Transaction.portfolio_id.in_(scope.ids),
            Transaction.workspace_id == scope.workspace_id,
        )
        .order_by(Transaction.date)
        .all()
    )


def _get_scope_transactions(db: Session, scope: PortfolioScope):
    """`_get_transactions` for a scope: position rows of one or all portfolios."""
    return [t for t in _load_scope_rows(db, scope) if t.type in POSITION_TYPES and t.ticker]


def _benchmark_portfolio(scope: PortfolioScope) -> Portfolio:
    """The portfolio whose benchmark catalog and default a scope uses: the
    portfolio itself, or the workspace default when combined (the scope lists
    the default portfolio first)."""
    return scope.single or scope.portfolios[0]


# Czech Income Tax Act §4: capital gain on a security is exempt if the period
# between acquisition and sale exceeds 3 years. That is decided by the calendar
# anniversary (see _first_exempt_day), not by a day count. Cap of CZK
# 40,000,000/year on the time test introduced 2024-01-01. Separately, the
# "value test" exempts gains for any tax year where total gross sale proceeds
# ≤ CZK 100,000.
CZ_VALUE_TEST_LIMIT_CZK = 100_000
CZ_TIME_TEST_CAP_CZK = 40_000_000
CZ_TIME_TEST_CAP_FROM_YEAR = 2024
LOT_EPSILON = 1e-8


def _position_events(transactions: list) -> list:
    """Stable accounting order, including paired split legs on the same date."""
    return [
        txn for _, txn in sorted(
            enumerate(transactions),
            key=lambda pair: (*chronological_key(pair[1]), pair[0]),
        )
    ]


def _split_ratios(transactions: list) -> dict[tuple, float]:
    """Return new/old share ratios for complete T212 split pairs."""
    legs: dict[tuple, dict[str, float]] = defaultdict(lambda: {"open": 0.0, "close": 0.0})
    for txn in transactions:
        if txn.type not in {"split_open", "split_close"} or not txn.ticker:
            continue
        key = (txn.ticker, txn.date)
        leg = "open" if txn.type == "split_open" else "close"
        legs[key][leg] += abs(float(txn.shares or 0.0))
    return {
        key: values["open"] / values["close"]
        for key, values in legs.items()
        if values["open"] > 0 and values["close"] > 0
    }


def _apply_split_to_lots(ticker_lots: list[dict], ratio: float) -> None:
    """Change lot quantity/per-share basis while preserving total cost basis."""
    if ratio <= 0:
        return
    for lot in ticker_lots:
        lot["shares"] *= ratio
        lot["remaining"] *= ratio
        lot["price"] /= ratio


def _consume_fifo(ticker_lots: list[dict], shares: float) -> list[tuple[dict, float]]:
    matched: list[tuple[dict, float]] = []
    remaining = float(shares or 0.0)
    if abs(remaining) <= LOT_EPSILON:
        return matched
    for lot in ticker_lots:
        if remaining <= LOT_EPSILON:
            break
        if lot["remaining"] <= LOT_EPSILON:
            lot["remaining"] = 0.0
            continue
        sold = min(remaining, lot["remaining"])
        if sold <= LOT_EPSILON:
            continue
        lot["remaining"] -= sold
        remaining -= sold
        if abs(lot["remaining"]) <= LOT_EPSILON:
            lot["remaining"] = 0.0
        if abs(remaining) <= LOT_EPSILON:
            remaining = 0.0
        matched.append((lot, sold))
    return matched


def _new_lot(txn) -> dict:
    return {
        "date": txn.date,
        "shares": float(txn.shares or 0.0),
        "price": float(txn.price or 0.0),
        "remaining": float(txn.shares or 0.0),
        "fx_to_czk": txn.fx_to_czk,  # FX captured at acquisition
        "currency": txn.currency,    # native currency of the buy price
    }


def _build_lot_queue(transactions: list) -> dict[str, list[dict]]:
    """Build final open FIFO lots after buys, sells and stock splits."""
    lots: dict[str, list[dict]] = defaultdict(list)
    ratios = _split_ratios(transactions)
    applied_splits: set[tuple] = set()
    for txn in _position_events(transactions):
        if txn.type == "buy":
            lots[txn.ticker].append(_new_lot(txn))
        elif txn.type == "split_open":
            key = (txn.ticker, txn.date)
            if key in ratios and key not in applied_splits:
                _apply_split_to_lots(lots[txn.ticker], ratios[key])
                applied_splits.add(key)
        elif txn.type == "sell":
            _consume_fifo(lots.get(txn.ticker, []), txn.shares)
    return lots


def _to_czk(amount: float, fx: float | None) -> float | None:
    """Return the amount in CZK, or None if FX is unknown so callers can flag
    the data gap rather than silently emitting wrong totals."""
    return money.to_czk(amount, fx)


def _add_years(d: date, years: int) -> date:
    """Add `years` calendar years to d. Handles Feb 29 by falling to Feb 28."""
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        return d.replace(year=d.year + years, day=28)


def _first_exempt_day(buy_date: date) -> date:
    """First day a sale passes the Czech 3-year time test.

    The period must *exceed* 3 years, so the third anniversary itself is still
    taxable and the next day is the first exempt one. A buy on 29 Feb has its
    anniversary on 28 Feb of a non-leap year (see _add_years), so the first
    exempt day is 1 Mar."""
    return _add_years(buy_date, 3) + timedelta(days=1)


def _compute_capital_gains(transactions: list, tax_year: int | None = None):
    lots: dict[str, list[dict]] = defaultdict(list)
    ratios = _split_ratios(transactions)
    applied_splits: set[tuple] = set()
    gains = []

    for txn in _position_events(transactions):
        if txn.type == "buy":
            lots[txn.ticker].append(_new_lot(txn))
            continue
        if txn.type == "split_open":
            key = (txn.ticker, txn.date)
            if key in ratios and key not in applied_splits:
                _apply_split_to_lots(lots[txn.ticker], ratios[key])
                applied_splits.add(key)
            continue
        if txn.type != "sell":
            continue
        sell_fx = txn.fx_to_czk  # may be None

        # Always consume historical sells so a year-filtered report starts from
        # the right remaining lots; only emission is scoped to the selected year.
        matched = _consume_fifo(lots.get(txn.ticker, []), txn.shares)
        if tax_year and txn.date.year != tax_year:
            continue

        for lot, sold_from_lot in matched:

            cost_basis = sold_from_lot * lot["price"]
            proceeds = sold_from_lot * txn.price
            gain = proceeds - cost_basis
            holding_days = (txn.date - lot["date"]).days
            is_long_term = holding_days > 365
            first_exempt_day = _first_exempt_day(lot["date"])
            cz_exempt_time_test = txn.date >= first_exempt_day

            buy_fx = lot.get("fx_to_czk")
            cost_basis_czk = _to_czk(cost_basis, buy_fx)
            proceeds_czk = _to_czk(proceeds, sell_fx)
            gain_czk = (
                proceeds_czk - cost_basis_czk
                if (proceeds_czk is not None and cost_basis_czk is not None)
                else None
            )

            gains.append({
                "ticker": txn.ticker,
                "sell_date": txn.date.isoformat(),
                "buy_date": lot["date"].isoformat(),
                "shares": money.round_qty(sold_from_lot),
                "cost_basis": money.round_precise(cost_basis),
                "proceeds": money.round_precise(proceeds),
                "gain": money.round_precise(gain),
                "gain_pct": None if abs(cost_basis) < 0.005 else round(gain / cost_basis * 100, 2),
                "holding_days": holding_days,
                "term": "long" if is_long_term else "short",
                # Czech tax fields — booleans are unconditional; CZK amounts may
                # be None if any FX rate is missing.
                "cz_exempt_time_test": cz_exempt_time_test,
                "cz_exempt_date": first_exempt_day.isoformat(),
                "cost_basis_czk": money.round_precise(cost_basis_czk) if cost_basis_czk is not None else None,
                "proceeds_czk": money.round_precise(proceeds_czk) if proceeds_czk is not None else None,
                "gain_czk": money.round_precise(gain_czk) if gain_czk is not None else None,
                "_gain_raw": gain,
                "_cost_basis_czk_raw": cost_basis_czk,
                "_proceeds_czk_raw": proceeds_czk,
                "_gain_czk_raw": gain_czk,
            })

    return gains


def _compute_czech_tax_by_year(gains: list) -> list[dict]:
    """Per-tax-year Czech exemption summary (value test, time test, 40M cap).
    Operates on the already-filtered `gains` produced by _compute_capital_gains
    so the same FIFO match feeds both views."""
    by_year: dict[int, list[dict]] = defaultdict(list)
    for g in gains:
        by_year[int(g["sell_date"][:4])].append(g)

    out: list[dict] = []
    for yr in sorted(by_year):
        ygains = by_year[yr]
        proceeds_czk_vals = [
            g.get("_proceeds_czk_raw", g["proceeds_czk"])
            for g in ygains
            if g["proceeds_czk"] is not None
        ]
        gain_czk_vals = [
            g.get("_gain_czk_raw", g["gain_czk"])
            for g in ygains
            if g["gain_czk"] is not None
        ]
        incomplete = (
            len(proceeds_czk_vals) != len(ygains) or len(gain_czk_vals) != len(ygains)
        )

        gross_proceeds_czk = sum(proceeds_czk_vals)
        value_test_passed = gross_proceeds_czk <= CZ_VALUE_TEST_LIMIT_CZK and not incomplete

        time_test_exempt_gain_czk = sum(
            g.get("_gain_czk_raw", g["gain_czk"]) for g in ygains
            if g["cz_exempt_time_test"] and g["gain_czk"] is not None
        )
        taxable_gain_czk_pre_cap = sum(
            g.get("_gain_czk_raw", g["gain_czk"]) for g in ygains
            if not g["cz_exempt_time_test"] and g["gain_czk"] is not None
        )

        cap_active = yr >= CZ_TIME_TEST_CAP_FROM_YEAR
        cap_excess = (
            max(0.0, time_test_exempt_gain_czk - CZ_TIME_TEST_CAP_CZK)
            if cap_active else 0.0
        )
        exempt_via_time_test = time_test_exempt_gain_czk - cap_excess

        if value_test_passed:
            # Below the value-test threshold: everything is exempt, time test
            # and the 40M cap don't enter into it.
            exempt_total = time_test_exempt_gain_czk + max(0.0, taxable_gain_czk_pre_cap)
            taxable_total = 0.0
        else:
            exempt_total = exempt_via_time_test
            taxable_total = taxable_gain_czk_pre_cap + cap_excess

        out.append({
            "tax_year": yr,
            "gross_proceeds_czk": money.round_money(gross_proceeds_czk),
            "value_test_threshold_czk": CZ_VALUE_TEST_LIMIT_CZK,
            "value_test_passed": value_test_passed,
            "time_test_exempt_gain_czk": money.round_money(time_test_exempt_gain_czk),
            "time_test_cap_active": cap_active,
            "time_test_cap_czk": CZ_TIME_TEST_CAP_CZK if cap_active else None,
            "time_test_cap_excess_czk": money.round_money(cap_excess),
            "taxable_gain_czk_pre_cap": money.round_money(taxable_gain_czk_pre_cap),
            "exempt_total_czk": money.round_money(exempt_total),
            "taxable_total_czk": money.round_money(taxable_total),
            "incomplete_fx": incomplete,
            "trades": len(ygains),
        })
    return out


def tax_report(
    year: int | None = None,
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
):
    transactions = _get_transactions(db, portfolio)
    if not transactions:
        return {"gains": [], "summary": {}, "dividend_income": [], "available_years": []}

    all_years = sorted({t.date.year for t in transactions})
    gains = _compute_capital_gains(transactions, year)

    short_gains = [g for g in gains if g["term"] == "short"]
    long_gains = [g for g in gains if g["term"] == "long"]

    total_short = sum(g.get("_gain_raw", g["gain"]) for g in short_gains)
    total_long = sum(g.get("_gain_raw", g["gain"]) for g in long_gains)

    # CZK totals from the per-transaction FX captured at trade time (not today's
    # live rate). None when any contributing leg is missing its FX snapshot.
    short_gain_czk = [
        g.get("_gain_czk_raw", g["gain_czk"])
        for g in short_gains
        if g["gain_czk"] is not None
    ]
    long_gain_czk = [
        g.get("_gain_czk_raw", g["gain_czk"])
        for g in long_gains
        if g["gain_czk"] is not None
    ]
    total_short_czk = sum(short_gain_czk)
    total_long_czk = sum(long_gain_czk)
    realized_fx_complete = (
        len(short_gain_czk) == len(short_gains) and len(long_gain_czk) == len(long_gains)
    )

    dividend_txns = [t for t in transactions if t.type == "dividend"]
    if year:
        dividend_txns = [t for t in dividend_txns if t.date.year == year]

    div_by_ticker: dict[str, float] = defaultdict(float)
    div_czk_by_ticker: dict[str, float] = defaultdict(float)
    div_fx_complete = True
    for t in dividend_txns:
        paid_ccy, paid_amount = signed_cash(t)
        div_by_ticker[t.ticker] += _received_dividend_in_currency(t, None, {})
        if paid_ccy == "CZK":
            div_czk_by_ticker[t.ticker] += paid_amount
        elif paid_ccy == (t.currency or "USD").upper() and t.fx_to_czk is not None:
            div_czk_by_ticker[t.ticker] += money.to_czk(paid_amount, t.fx_to_czk)
        else:
            div_fx_complete = False

    dividend_income = [
        {
            "ticker": ticker,
            "amount": money.round_money(amount),
            "amount_czk": money.round_money(div_czk_by_ticker[ticker]) if ticker in div_czk_by_ticker else None,
        }
        for ticker, amount in sorted(div_by_ticker.items(), key=lambda x: -x[1])
    ]
    total_dividends = sum(d["amount"] for d in dividend_income)
    total_dividends_czk = sum(div_czk_by_ticker.values())

    unrealized = _compute_unrealized_gains(transactions)

    # Czech §4 exemption summary. When a specific year is requested we scope to
    # that year; for "all years" we return a per-year breakdown.
    czech_tax = _compute_czech_tax_by_year(gains)

    response_gains = [
        {key: value for key, value in gain.items() if not key.startswith("_")}
        for gain in gains
    ]

    return {
        "year": year or "all",
        "available_years": all_years,
        "gains": response_gains,
        "summary": {
            "total_realized": money.round_money(total_short + total_long),
            "short_term_gains": money.round_money(total_short),
            "long_term_gains": money.round_money(total_long),
            "short_term_count": len(short_gains),
            "long_term_count": len(long_gains),
            "total_trades": len(gains),
            "total_dividends": money.round_money(total_dividends),
            # CZK figures use trade-time FX; prefer these for Czech filing.
            "total_realized_czk": money.round_money(total_short_czk + total_long_czk),
            "short_term_gains_czk": money.round_money(total_short_czk),
            "long_term_gains_czk": money.round_money(total_long_czk),
            "total_dividends_czk": money.round_money(total_dividends_czk),
            "fx_complete": realized_fx_complete and div_fx_complete,
        },
        "dividend_income": dividend_income,
        "unrealized": unrealized,
        "czech_tax": czech_tax,
    }


def _compute_unrealized_gains(transactions: list):
    lots = _build_lot_queue(transactions)

    unrealized = []
    tickers_with_lots = {
        ticker: ticker_lots
        for ticker, ticker_lots in lots.items()
        if any(lot["remaining"] > LOT_EPSILON for lot in ticker_lots)
    }
    infos = market_data.get_infos(list(tickers_with_lots.keys()))  # bounded batch

    for ticker, ticker_lots in tickers_with_lots.items():
        info = infos.get(ticker, {})
        current_price, _, listing_ccy = market_data.quote(info, ticker)
        price_to_usd = _ccy_to_usd(listing_ccy)

        for lot in ticker_lots:
            if lot["remaining"] <= LOT_EPSILON:
                continue
            # Normalize both legs to USD so a non-USD listing (incl. GBp pence)
            # can't mix native cost basis with a differently-denominated market
            # price and produce nonsensical unrealized gains.
            cost_basis = lot["remaining"] * lot["price"] * _ccy_to_usd(lot.get("currency") or "USD")
            market_value = lot["remaining"] * current_price * price_to_usd
            gain = market_value - cost_basis
            holding_days = (date.today() - lot["date"]).days

            exempt_date = _first_exempt_day(lot["date"])
            days_to_exemption = (exempt_date - date.today()).days
            unrealized.append({
                "ticker": ticker,
                "buy_date": lot["date"].isoformat(),
                "shares": money.round_qty(lot["remaining"]),
                "cost_basis": money.round_precise(cost_basis),
                "market_value": money.round_precise(market_value),
                "unrealized_gain": money.round_precise(gain),
                "gain_pct": None if abs(cost_basis) < 0.005 else round(gain / cost_basis * 100, 2),
                "holding_days": holding_days,
                "term": "long" if holding_days > 365 else "short",
                "cz_exempt_date": exempt_date.isoformat(),
                "cz_days_to_exemption": max(0, days_to_exemption),
                "cz_exempt_time_test": days_to_exemption <= 0,
            })

    # Sort by closest-to-exemption first so the user sees what's about to flip
    # tax-free at the top. Already-exempt lots fall to the bottom.
    unrealized.sort(key=lambda u: (
        0 if not u["cz_exempt_time_test"] else 1,
        u["cz_days_to_exemption"] if not u["cz_exempt_time_test"] else 0,
    ))
    return unrealized


PERIOD_DAYS = {"7d": 7, "1m": 30, "3m": 90, "6m": 180, "1y": 365, "2y": 730}


def _resolve_window(transactions: list, period: str) -> tuple[date, date] | None:
    """Returns (start_date_for_data_pull, window_start_for_trimming) or None."""
    first_txn_date = min(t.date for t in transactions)
    key = period.lower()
    if key == "all":
        window_start = first_txn_date
    elif key == "mtd":
        window_start = date.today().replace(day=1)
    elif key == "ytd":
        window_start = date.today().replace(month=1, day=1)
    else:
        window_start = date.today() - timedelta(days=PERIOD_DAYS.get(key, 365))
    # Pull a couple extra days so we have a valid V_{t-1} baseline for the
    # first transaction inside the requested window.
    start_date = max(first_txn_date - timedelta(days=5), window_start - timedelta(days=5))
    return start_date, window_start


def _bucket_by_trading_day(
    txns_by_date: dict[date, list], trading_days: list[date]
) -> list[list]:
    """Hand every date's transactions to the first trading day on or after it,
    so the series loops read their rows from a list instead of rescanning the
    date keys each day. Within a day the keys keep their insertion order and
    each key its row order: that is exactly the order in which the previous
    "every key <= today" scan visited them, which the cash sums depend on.
    Dates after the last trading day get no bucket, as before. The running
    maximum makes the lookup right even for an index that is not sorted."""
    running_max: list[date] = []
    for d in trading_days:
        running_max.append(d if not running_max or d > running_max[-1] else running_max[-1])
    buckets: list[list] = [[] for _ in trading_days]
    for d_key, rows in txns_by_date.items():
        i = bisect_left(running_max, d_key)
        if i < len(buckets):
            buckets[i].extend(rows)
    return buckets


def _build_value_cashflow_series(
    transactions: list,
    start_date: date,
    display_currency: str = "USD",
):
    """Construct V (net worth) and C (external cashflow) series
    over every trading day on/after start_date. Returns (V, C, closes_index)
    or (None, None, None) if there's no usable price data.

    V uses actual closes and the cash ledger, so dividends, interest and lending
    income raise net worth while fees reduce it. None of those events enter C.

    When the portfolio has deposit/withdrawal rows (has_external_cashflows),
    C switches to deposit(+)/withdrawal(-) and V additionally folds in the
    running cash balance, so V represents whole-portfolio net worth rather
    than holdings-only -- buys/sells become internal reallocation between
    cash and positions instead of external cashflow. Portfolios with zero
    deposit/withdrawal rows take the untouched original path (else branch)."""
    transactions = sorted(transactions, key=chronological_key)
    held_tickers = sorted({t.ticker for t in transactions if t.type in POSITION_TYPES and t.ticker})
    if not held_tickers:
        return None, None, None

    yf_to_orig: dict[str, str] = {}
    for t in held_tickers:
        yf_to_orig.setdefault(yf_symbol(t), t)
    yf_tickers = list(yf_to_orig.keys())

    closes = _load_close_panel(
        yf_tickers, start_date, keep_split=_ledger_normalized_splits(transactions)
    )
    if closes.empty:
        return None, None, None
    closes = closes.rename(columns=yf_to_orig)

    ticker_ccy = _ticker_currencies(held_tickers)
    fx_series = _fx_to_usd_series(set(ticker_ccy.values()), start_date, closes.index)

    txns_by_date: dict[date, list] = defaultdict(list)
    for t in transactions:
        txns_by_date[t.date].append(t)

    # Pre-seed holdings from txns strictly before the first trading day so day-1
    # has a real V_0 baseline (not cashflow that zeroes out the denominator).
    first_trading_day = closes.index[0].date()
    holdings: dict[str, float] = {}
    for d_key in [d for d in list(txns_by_date.keys()) if d < first_trading_day]:
        for txn in txns_by_date.pop(d_key):
            if txn.type == "buy":
                holdings[txn.ticker] = holdings.get(txn.ticker, 0) + txn.shares
            elif txn.type == "sell":
                prev = holdings.get(txn.ticker, 0)
                holdings[txn.ticker] = max(0.0, prev - min(txn.shares, prev))
            elif txn.type == "split_close":
                holdings[txn.ticker] = max(0.0, holdings.get(txn.ticker, 0) - txn.shares)
            elif txn.type == "split_open":
                holdings[txn.ticker] = holdings.get(txn.ticker, 0) + txn.shares

    if has_external_cashflows(transactions):
        # Cash-aware path: deposits(+)/withdrawals(-) are the external
        # cashflow; buys/sells are internal reallocation (cash <-> positions)
        # so they no longer feed C. V additionally folds in the running cash
        # balance (from cash_balance_by_currency, walked forward over the
        # date index) so it reflects whole-portfolio net worth. Actual closes
        # are used, therefore dividend settlement belongs in cash and is not
        # double-counted in the position price.
        # Settlement currencies: signed_cash routes trades through their
        # cash_currency (CZK for T212), so build the FX set from it, not from
        # the trade's price currency.
        cash_ccys = {signed_cash(t)[0] for t in transactions}
        extra_ccys = cash_ccys - set(fx_series.keys()) - {"USD"}
        cash_fx_series = _fx_to_usd_series(extra_ccys, start_date, closes.index) if extra_ccys else {}
        combined_fx = {**fx_series, **cash_fx_series}

        # Running per-currency balance instead of re-summing the whole ledger
        # every day. It starts from the pre-window rows and then adds each
        # row once, in the same order the full re-sum used, so every balance
        # is the same float, not just a close one.
        balances = cash_balance_by_currency(
            [t for t in transactions if t.date < first_trading_day]
        )
        day_buckets = _bucket_by_trading_day(
            txns_by_date, [d.date() for d in closes.index]
        )

        values: list[float] = []
        cashflows: list[float] = []
        for day_no, date_idx in enumerate(closes.index):
            cf_today = 0.0
            for txn in day_buckets[day_no]:
                if txn.type == "buy":
                    holdings[txn.ticker] = holdings.get(txn.ticker, 0) + txn.shares
                elif txn.type == "sell":
                    prev = holdings.get(txn.ticker, 0)
                    sold = min(txn.shares, prev)
                    holdings[txn.ticker] = max(0.0, prev - sold)
                elif txn.type == "split_close":
                    holdings[txn.ticker] = max(
                        0.0, holdings.get(txn.ticker, 0) - txn.shares
                    )
                elif txn.type == "split_open":
                    holdings[txn.ticker] = holdings.get(txn.ticker, 0) + txn.shares

                if txn.type in EXTERNAL_FLOW_TYPES:
                    # deposit/cashback add external money; withdrawal/card
                    # debit remove it.
                    amt_usd = _price_to_usd(txn.amount, (txn.currency or "USD").upper(), combined_fx, date_idx)
                    if pd.notna(amt_usd):
                        cf_today += amt_usd if txn.type in ("deposit", "cashback") else -amt_usd
                # Every transaction participates in the cash ledger. Split
                # rows contribute zero; income/fees/dividends move V but not C.
                ccy, amt = signed_cash(txn)
                balances[ccy] = balances.get(ccy, 0.0) + amt

            v = 0.0
            for tk, sh in holdings.items():
                if sh <= 0 or tk not in closes.columns:
                    continue
                try:
                    p = float(closes.loc[date_idx, tk])
                except Exception:
                    continue
                p_usd = _price_to_usd(p, ticker_ccy.get(tk, "USD"), fx_series, date_idx)
                if pd.notna(p_usd):
                    v += sh * p_usd

            for ccy, bal in balances.items():
                bal_usd = _price_to_usd(bal, ccy, combined_fx, date_idx)
                if pd.notna(bal_usd):
                    v += bal_usd

            values.append(v)
            cashflows.append(cf_today)

        V = pd.Series(values, index=closes.index)
        C = pd.Series(cashflows, index=closes.index)
        V, C = _usd_series_to_display(V, C, start_date, display_currency)
        return V, C, closes.index
    else:
        day_buckets = _bucket_by_trading_day(
            txns_by_date, [d.date() for d in closes.index]
        )
        values: list[float] = []
        cashflows: list[float] = []
        for day_no, date_idx in enumerate(closes.index):
            cf_today = 0.0
            for txn in day_buckets[day_no]:
                ccy = ticker_ccy.get(txn.ticker, "USD")
                if txn.type == "buy":
                    holdings[txn.ticker] = holdings.get(txn.ticker, 0) + txn.shares
                    px_usd = _price_to_usd(txn.price, ccy, fx_series, date_idx)
                    if pd.notna(px_usd):
                        cf_today += txn.shares * px_usd
                elif txn.type == "sell":
                    prev = holdings.get(txn.ticker, 0)
                    sold = min(txn.shares, prev)
                    holdings[txn.ticker] = max(0.0, prev - sold)
                    px_usd = _price_to_usd(txn.price, ccy, fx_series, date_idx)
                    if pd.notna(px_usd):
                        cf_today -= sold * px_usd

            v = 0.0
            for tk, sh in holdings.items():
                if sh <= 0 or tk not in closes.columns:
                    continue
                try:
                    p = float(closes.loc[date_idx, tk])
                except Exception:
                    continue
                p_usd = _price_to_usd(p, ticker_ccy.get(tk, "USD"), fx_series, date_idx)
                if pd.notna(p_usd):
                    v += sh * p_usd

            values.append(v)
            cashflows.append(cf_today)

        V = pd.Series(values, index=closes.index)
        C = pd.Series(cashflows, index=closes.index)
        V, C = _usd_series_to_display(V, C, start_date, display_currency)
        return V, C, closes.index


def _build_scope_value_cashflow_series(
    transactions: list,
    start_date: date,
    display_currency: str = "USD",
):
    """V, C and the date index for a set of portfolios added together.

    Each portfolio's series is built on its own by `_build_value_cashflow_series`
    from its own rows only, so it picks its own trades-only or cash-aware mode
    (a trades-only portfolio never flips mode because another has deposits).
    The results are summed by date over the union of the trading calendars:
    V is carried forward over days only one exchange traded (no dip) and is 0
    before a portfolio's first day (no NaN); C is a flow, so a missing day is 0.
    Returns (None, None, None) when no portfolio has usable price data; a
    portfolio without any is skipped. With one portfolio its result is returned
    unchanged."""
    by_portfolio: dict = {}
    for txn in transactions:
        by_portfolio.setdefault(txn.portfolio_id, []).append(txn)
    if len(by_portfolio) <= 1:
        return _build_value_cashflow_series(transactions, start_date, display_currency)

    parts = []
    for rows in by_portfolio.values():
        v, c, index = _build_value_cashflow_series(rows, start_date, display_currency)
        if v is None or c is None or index is None:
            continue
        parts.append((v, c, index))
    if not parts:
        return None, None, None

    union = parts[0][2]
    for _, _, index in parts[1:]:
        union = union.union(index)
    union = union.sort_values()
    total_v = pd.Series(0.0, index=union)
    total_c = pd.Series(0.0, index=union)
    for v, c, _ in parts:
        total_v = total_v + v.reindex(union).ffill().fillna(0.0)
        total_c = total_c + c.reindex(union).fillna(0.0)
    return total_v, total_c, union


def _modified_dietz_daily_returns(V: pd.Series, C: pd.Series, window_start: date) -> pd.Series:
    """Trim V/C to the requested window and compute daily Modified-Dietz returns.
    r_t = (V_t - V_{t-1} - C_t) / (V_{t-1} + 0.5*C_t)
    Returns an empty Series if there's not enough data."""
    first_held = V[V > 0].first_valid_index()
    if first_held is None:
        return pd.Series(dtype=float)
    effective_start = max(first_held, pd.Timestamp(window_start))
    if effective_start not in V.index:
        idx_after = V.index[V.index >= effective_start]
        if len(idx_after) == 0:
            return pd.Series(dtype=float)
        effective_start = idx_after[0]

    V = V.loc[effective_start:]
    C = C.loc[effective_start:]
    if len(V) < 2:
        return pd.Series(dtype=float)

    out_vals: list[float] = []
    out_idx: list = []
    for i in range(1, len(V)):
        prev = V.iloc[i - 1]
        curr = V.iloc[i]
        cf = C.iloc[i]
        denom = prev + 0.5 * cf
        if denom <= 0:
            continue
        r = (curr - prev - cf) / denom
        if not np.isfinite(r):
            continue
        out_vals.append(r)
        out_idx.append(V.index[i])

    return pd.Series(out_vals, index=out_idx)


BASIS_NATIVE = "benchmark_native_currency"


def _normalize_display_currency(display_currency: str | None) -> str | None:
    """The series builder only knows USD and CZK (anything else is USD, see
    `_usd_series_to_display`). None means "do not convert"."""
    if display_currency is None:
        return None
    return "CZK" if display_currency.upper() == "CZK" else "USD"


def _close_to_display(
    close: pd.Series,
    ccy: str | None,
    display_currency: str,
    start_date: date,
    index: pd.Index,
) -> pd.Series | None:
    """Convert a native-currency close series to `display_currency` ("USD" or
    "CZK") using the *daily* FX history, the same series the portfolio value
    uses, so currency drift is in both sides of a comparison. None when the FX
    history for the quote currency (or CZK) is unavailable."""
    ccy = (ccy or "USD").strip() or "USD"
    divisor = 100.0 if ccy == "GBp" else 1.0
    if ccy.upper() == "USD":
        usd = close / divisor
    else:
        fx = _fx_to_usd_series({ccy}, start_date, index).get(ccy)
        if fx is None:
            return None
        usd = close / divisor * fx
    if display_currency == "CZK":
        czk_usd = _fx_to_usd_series({"CZK"}, start_date, index).get("CZK")
        if czk_usd is None:
            return None
        return usd / czk_usd.replace(0, np.nan)
    return usd


def _quote_currency(symbol: str) -> str | None:
    """Listing currency of a Yahoo symbol, None when Yahoo does not say."""
    try:
        info = market_data.get_infos([symbol]).get(symbol) or {}
    except Exception:
        return None
    ccy = (info.get("currency") or "").strip()
    return ccy or None


def _ticker_daily_returns(
    ticker: str,
    start_date: date,
    target_index,
    display_currency: str | None = None,
) -> pd.Series:
    """Daily simple returns for a single yfinance symbol, reindexed onto target_index.

    With `display_currency` ("USD"/"CZK") the close is first converted to that
    currency with daily FX, so the return includes currency drift exactly like
    the portfolio's. If that conversion is impossible the native-currency
    return is returned and `.attrs["currency_basis"]` says so."""
    try:
        raw = market_data.download(ticker, start=start_date.isoformat(), auto_adjust=True, progress=False)
    except Exception:
        return pd.Series(dtype=float)
    if raw is None or raw.empty or "Close" not in raw.columns:
        return pd.Series(dtype=float)
    c = raw["Close"]
    if isinstance(c, pd.DataFrame):
        c = c.squeeze()
    c = c.reindex(target_index, method="ffill").ffill()
    target = _normalize_display_currency(display_currency)
    basis = BASIS_NATIVE
    if target is not None:
        ccy = _quote_currency(ticker)
        converted = _close_to_display(c, ccy, target, start_date, target_index) if ccy else None
        if converted is not None:
            c, basis = converted, target
    out = c.pct_change()
    out.attrs["currency_basis"] = basis
    return out


def _basket_daily_returns(
    components: list[dict],
    start_date: date,
    target_index,
    display_currency: str | None = None,
) -> pd.Series:
    """Weighted daily returns of a basket. Components: [{ticker, weight}].
    Missing tickers are dropped and remaining weights renormalised so a partial
    failure produces a best-effort series rather than zeroing out the metric.
    With `display_currency` each component is converted with daily FX first;
    if any component cannot be, the whole basket stays in native currencies
    (mixing bases inside one basket would be worse) and the basis says so."""
    if not components:
        return pd.Series(dtype=float)
    yf_to_orig: dict[str, str] = {}
    for c in components:
        yf_to_orig.setdefault(yf_symbol(c["ticker"]), c["ticker"])
    # Returns need one continuous unit, so every split stays adjusted.
    closes = _load_close_panel(list(yf_to_orig.keys()), start_date, keep_split=lambda *_: True)
    if closes.empty:
        return pd.Series(dtype=float)
    yf_cols = list(closes.columns)
    closes = closes.rename(columns=yf_to_orig)
    closes = closes.reindex(target_index, method="ffill").ffill()
    target = _normalize_display_currency(display_currency)
    basis = BASIS_NATIVE
    if target is not None:
        converted: dict[str, pd.Series] = {}
        for yf_col, orig in zip(yf_cols, closes.columns):
            ccy = _quote_currency(yf_col)
            series = _close_to_display(closes[orig], ccy, target, start_date, target_index) if ccy else None
            if series is None:
                converted = {}
                break
            converted[orig] = series
        if converted:
            closes = pd.DataFrame(converted, index=target_index)
            basis = target
    returns = closes.pct_change()
    weights = {c["ticker"]: float(c["weight"]) for c in components}
    available = [t for t in returns.columns if t in weights]
    if not available:
        return pd.Series(dtype=float)
    w = pd.Series({t: weights[t] for t in available})
    if w.sum() <= 0:
        return pd.Series(dtype=float)
    w = w / w.sum()
    out = returns[available].mul(w, axis=1).sum(axis=1, min_count=1)
    out.attrs["currency_basis"] = basis
    return out


def _benchmark_daily_returns(
    db: Session,
    bench: Benchmark | None,
    start_date: date,
    target_index,
    display_currency: str | None = None,
) -> pd.Series:
    """Dispatch on benchmark.kind. Empty series if bench is None.

    `display_currency` ("USD"/"CZK") must be the currency the portfolio series
    was built in; the result carries `.attrs["currency_basis"]` (that currency,
    or BASIS_NATIVE when FX data was missing or no currency was requested)."""
    if bench is None:
        return pd.Series(dtype=float)
    if bench.kind == "ticker" and bench.ticker:
        return _ticker_daily_returns(bench.ticker, start_date, target_index, display_currency)
    if bench.kind == "basket":
        # `workspace_id IS NULL` (shared presets) can't be matched with `== None`
        # in SQL, so branch on it explicitly rather than risk silently returning
        # zero rows for a preset basket.
        workspace_filter = (
            BenchmarkComponent.workspace_id.is_(None)
            if bench.workspace_id is None
            else BenchmarkComponent.workspace_id == bench.workspace_id
        )
        rows = db.query(BenchmarkComponent).filter(
            BenchmarkComponent.benchmark_id == bench.id,
            workspace_filter,
        ).all()
        components = [{"ticker": r.ticker, "weight": r.weight} for r in rows]
        return _basket_daily_returns(components, start_date, target_index, display_currency)
    return pd.Series(dtype=float)


def resolve_benchmark(db: Session, portfolio: Portfolio, benchmark_id: UUID | None) -> Benchmark | None:
    """Pick the benchmark to use: explicit public id (own workspace+portfolio,
    or a shared preset) → portfolio default → S&P preset → None.

    A benchmark_id that doesn't resolve inside this call's own tenant falls
    through to the default lookup exactly like an unknown id always has --
    it is never treated as a hard 404, just ignored."""
    if benchmark_id is not None:
        b = db.query(Benchmark).filter(Benchmark.public_id == benchmark_id).first()
        if b and (
            b.is_preset
            or (b.workspace_id == portfolio.workspace_id and b.portfolio_id == portfolio.id)
        ):
            return b
    b = (
        db.query(Benchmark)
        .filter(
            Benchmark.workspace_id == portfolio.workspace_id,
            Benchmark.portfolio_id == portfolio.id,
            Benchmark.is_default.is_(True),
        )
        .first()
    )
    if b:
        return b
    return (
        db.query(Benchmark)
        .filter(Benchmark.is_preset.is_(True), Benchmark.ticker == "^GSPC")
        .first()
    )


def _benchmark_compare_metrics(port: pd.Series, bench: pd.Series) -> dict:
    """Active-return / capture / beta / alpha metrics for two aligned daily-return series."""
    aligned = pd.DataFrame({"p": port, "b": bench}).dropna()
    if len(aligned) < 10:
        return {}
    active = aligned["p"] - aligned["b"]
    te = float(active.std(ddof=1) * np.sqrt(TRADING_DAYS))
    info_ratio = float((active.mean() * TRADING_DAYS) / te) if te > 0 else 0.0

    var_b = aligned["b"].var()
    beta = float(aligned["p"].cov(aligned["b"]) / var_b) if var_b > 0 else None
    p_ann = float(aligned["p"].mean() * TRADING_DAYS)
    b_ann = float(aligned["b"].mean() * TRADING_DAYS)
    alpha = (p_ann - (RISK_FREE_RATE + beta * (b_ann - RISK_FREE_RATE))) if beta is not None else None
    corr = float(aligned["p"].corr(aligned["b"]))

    up = aligned[aligned["b"] > 0]
    dn = aligned[aligned["b"] < 0]
    up_capture = float(up["p"].mean() / up["b"].mean()) if len(up) > 0 and up["b"].mean() != 0 else None
    down_capture = float(dn["p"].mean() / dn["b"].mean()) if len(dn) > 0 and dn["b"].mean() != 0 else None

    return {
        "tracking_error": round(te * 100, 2),
        "information_ratio": round(info_ratio, 3),
        "beta": round(beta, 3) if beta is not None else None,
        "alpha": round(alpha * 100, 2) if alpha is not None else None,
        "correlation": round(corr, 3) if np.isfinite(corr) else None,
        "up_capture": round(up_capture, 3) if up_capture is not None else None,
        "down_capture": round(down_capture, 3) if down_capture is not None else None,
        "observations": len(aligned),
    }


@router.get("/risk-metrics", dependencies=[Depends(require_capability("portfolio_analytics"))])
def risk_metrics(
    period: str = "1y",
    benchmark_id: UUID | None = None,
    currency: str = "USD",
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    """Time-weighted return based risk metrics, plus benchmark-relative metrics
    against the chosen (or portfolio-default) benchmark.

    Basis: portfolio and benchmark returns are both measured in `currency`
    ("USD" by default, or "CZK"), each converted with daily FX history, so the
    comparison carries the same currency drift on both sides. `currency_basis`
    in the response is that currency, or "benchmark_native_currency" when the
    benchmark could not be converted (missing FX data). `lifetime` money values
    stay in USD (see `_lifetime_money_weighted`)."""
    display_ccy = _normalize_display_currency(currency) or "USD"
    transactions = _load_scope_rows(db, scope)
    if not transactions:
        return {}

    window = _resolve_window(transactions, period)
    if window is None:
        return {}
    start_date, window_start = window

    V_usd, C_usd, closes_index = _build_scope_value_cashflow_series(transactions, start_date)
    if V_usd is None:
        return {}
    # V_usd stays untouched for the (USD) lifetime block; the returns use V/C
    # in the requested currency.
    V, C = _usd_series_to_display(V_usd, C_usd, start_date, display_ccy)

    bench = resolve_benchmark(db, _benchmark_portfolio(scope), benchmark_id)
    bench_daily_full = _benchmark_daily_returns(db, bench, start_date, closes_index, display_ccy)
    currency_basis = bench_daily_full.attrs.get("currency_basis", display_ccy) if bench is not None else display_ccy

    daily_returns = _modified_dietz_daily_returns(V, C, window_start)
    if len(daily_returns) < 2:
        return {}

    daily_rf = RISK_FREE_RATE / TRADING_DAYS

    ann_return = float(daily_returns.mean() * TRADING_DAYS)
    ann_vol = float(daily_returns.std(ddof=1) * np.sqrt(TRADING_DAYS))
    sharpe = float((ann_return - RISK_FREE_RATE) / ann_vol) if ann_vol > 0 else 0

    downside = daily_returns[daily_returns < daily_rf]
    downside_std = float(downside.std(ddof=1) * np.sqrt(TRADING_DAYS)) if len(downside) > 1 else 0
    sortino = float((ann_return - RISK_FREE_RATE) / downside_std) if downside_std > 0 else 0

    cumulative = (1 + daily_returns).cumprod()
    rolling_max = cumulative.cummax()
    drawdowns = (cumulative - rolling_max) / rolling_max
    max_dd = float(drawdowns.min()) if len(drawdowns) else 0.0
    if max_dd < 0:
        max_dd_end_idx = drawdowns.idxmin()
        max_dd_start_idx = cumulative.loc[:max_dd_end_idx].idxmax()
        recovery = cumulative.loc[max_dd_end_idx:]
        recovery = recovery[recovery >= cumulative.loc[max_dd_start_idx]]
        max_dd_recovery = str(recovery.index[0].date()) if len(recovery) > 0 else None
        max_dd_start_str = str(max_dd_start_idx.date())
        max_dd_end_str = str(max_dd_end_idx.date())
    else:
        max_dd = 0.0
        max_dd_start_str = None
        max_dd_end_str = None
        max_dd_recovery = None

    current_dd = float(drawdowns.iloc[-1]) if len(drawdowns) else 0.0
    positive_days = int((daily_returns > 0).sum())
    negative_days = int((daily_returns < 0).sum())
    best_day = float(daily_returns.max())
    worst_day = float(daily_returns.min())
    total_return = float(cumulative.iloc[-1] - 1)

    span_days = (daily_returns.index[-1] - daily_returns.index[0]).days
    years = max(span_days / 365.25, 1e-9)
    cagr = ((cumulative.iloc[-1]) ** (1 / years) - 1) if cumulative.iloc[-1] > 0 else -1.0

    bench_metrics = _benchmark_compare_metrics(daily_returns, bench_daily_full) if not bench_daily_full.empty else {}

    lifetime = _lifetime_money_weighted_scope(transactions, V_usd, start_date)

    return {
        "period": period,
        "trading_days": len(daily_returns),
        "total_return": round(total_return * 100, 2),
        "annualized_return": round(ann_return * 100, 2),
        "cagr": round(cagr * 100, 2),
        "annualized_volatility": round(ann_vol * 100, 2),
        "sharpe_ratio": round(sharpe, 3),
        "sortino_ratio": round(sortino, 3),
        "max_drawdown": round(max_dd * 100, 2),
        "max_drawdown_start": max_dd_start_str,
        "max_drawdown_end": max_dd_end_str,
        "max_drawdown_recovery": max_dd_recovery,
        "current_drawdown": round(current_dd * 100, 2),
        "beta": bench_metrics.get("beta"),
        "alpha": bench_metrics.get("alpha"),
        "tracking_error": bench_metrics.get("tracking_error"),
        "information_ratio": bench_metrics.get("information_ratio"),
        "up_capture": bench_metrics.get("up_capture"),
        "down_capture": bench_metrics.get("down_capture"),
        "benchmark": {"id": str(bench.public_id), "name": bench.name, "kind": bench.kind} if bench else None,
        "positive_days": positive_days,
        "negative_days": negative_days,
        "win_rate": round(positive_days / (positive_days + negative_days) * 100, 1) if (positive_days + negative_days) > 0 else 0,
        "best_day": round(best_day * 100, 2),
        "worst_day": round(worst_day * 100, 2),
        "risk_free_rate": RISK_FREE_RATE,
        "method": "modified-dietz-twr",
        "currency": display_ccy,
        "currency_basis": currency_basis,
        "lifetime": lifetime,
    }


def _lifetime_money_weighted(transactions, V_usd: pd.Series, flows_out: list | None = None) -> dict:
    """Lifetime money-weighted metrics in USD: simple ROI (matches dashboard
    semantics) and annualized XIRR. Uses live FX for converting historical
    transactions to USD — acceptable for the per-position % since amounts
    cancel; for portfolios where this is mostly USD already, it's exact.

    When the portfolio has deposit/withdrawal rows (has_external_cashflows),
    xirr_flows are built from deposits(-)/withdrawals(+) instead of buys/
    sells/dividends — buys/sells become internal reallocation (mirrors
    _build_value_cashflow_series) — and the XIRR terminal flow uses ending
    NET WORTH (V_usd already folds in the cash balance in this case).
    Portfolios with zero deposit/withdrawal rows take the untouched original
    path (else branch)."""
    shares_open: dict[str, float] = {}
    cost_open: dict[str, float] = {}
    cum_buys_cost_usd = 0.0
    realized_pnl_usd = 0.0
    dividends_usd = 0.0
    xirr_flows: list[tuple] = []

    if has_external_cashflows(transactions):
        for txn in sorted(transactions, key=chronological_key):
            if txn.type in EXTERNAL_FLOW_TYPES:
                ccy = (txn.currency or "USD").upper()
                rate = _live_to_usd("GBP" if ccy == "GBp" else ccy)
                amt_usd = float(txn.amount or 0.0) * rate
                # Money entering the portfolio (deposit/cashback) is a negative
                # XIRR flow; money leaving (withdrawal/card debit) positive.
                if txn.type in ("deposit", "cashback"):
                    xirr_flows.append((txn.date, -amt_usd))
                else:
                    xirr_flows.append((txn.date, +amt_usd))
                continue
            if txn.shares is None or txn.shares <= 0:
                continue
            ccy = (txn.currency or "USD").upper()
            rate = _live_to_usd("GBP" if ccy in ("GBP", "GBP") or ccy == "GBp" else ccy)
            price_usd = txn.price * rate
            amt_usd = txn.shares * price_usd
            if txn.type == "buy":
                shares_open[txn.ticker] = shares_open.get(txn.ticker, 0.0) + txn.shares
                cost_open[txn.ticker] = cost_open.get(txn.ticker, 0.0) + amt_usd
                cum_buys_cost_usd += amt_usd
                # NOTE: buys no longer feed xirr_flows here -- internal
                # reallocation (cash -> position), not an external cashflow.
            elif txn.type == "sell":
                prev = shares_open.get(txn.ticker, 0.0)
                sold = min(txn.shares, prev)
                if sold > 0:
                    avg = cost_open[txn.ticker] / prev
                    proceeds_matched = sold * price_usd
                    realized_pnl_usd += proceeds_matched - sold * avg
                    shares_open[txn.ticker] = prev - sold
                    cost_open[txn.ticker] = max(0.0, cost_open[txn.ticker] - sold * avg)
                    # NOTE: sells no longer feed xirr_flows here either --
                    # internal reallocation (position -> cash).
            elif txn.type == "dividend":
                paid_ccy, paid_amount = signed_cash(txn)
                dividends_usd += paid_amount * _live_to_usd("GBP" if paid_ccy == "GBp" else paid_ccy)
                # NOTE: excluded from xirr_flows -- auto_adjust already prices
                # the dividend into V_usd, so adding the cash again here would
                # double-count it (same reasoning as _build_value_cashflow_series).
    else:
        for txn in sorted(transactions, key=chronological_key):
            ccy = (txn.currency or "USD").upper()
            rate = _live_to_usd("GBP" if ccy in ("GBP", "GBP") or ccy == "GBp" else ccy)
            if txn.shares <= 0:
                continue
            price_usd = txn.price * rate
            amt_usd = txn.shares * price_usd
            if txn.type == "buy":
                shares_open[txn.ticker] = shares_open.get(txn.ticker, 0.0) + txn.shares
                cost_open[txn.ticker] = cost_open.get(txn.ticker, 0.0) + amt_usd
                cum_buys_cost_usd += amt_usd
                xirr_flows.append((txn.date, -amt_usd))
            elif txn.type == "sell":
                prev = shares_open.get(txn.ticker, 0.0)
                # Match only against shares we know the cost basis for. Unmatched
                # portions (sells without a prior buy in this DB) are skipped from
                # every lifetime metric — we don't know their cost basis, so
                # counting them as profit would inflate both Simple ROI and XIRR.
                sold = min(txn.shares, prev)
                if sold > 0:
                    avg = cost_open[txn.ticker] / prev
                    proceeds_matched = sold * price_usd
                    realized_pnl_usd += proceeds_matched - sold * avg
                    shares_open[txn.ticker] = prev - sold
                    cost_open[txn.ticker] = max(0.0, cost_open[txn.ticker] - sold * avg)
                    xirr_flows.append((txn.date, +proceeds_matched))
            elif txn.type == "dividend":
                paid_ccy, paid_amount = signed_cash(txn)
                received_usd = paid_amount * _live_to_usd("GBP" if paid_ccy == "GBp" else paid_ccy)
                dividends_usd += received_usd
                xirr_flows.append((txn.date, +received_usd))

    net_worth_usd = float(V_usd.iloc[-1]) if len(V_usd) else 0.0
    if has_external_cashflows(transactions):
        # current_value/unrealized_pnl/simple_roi stay positions-only (matches
        # get_summary's total_value-vs-net_worth split) -- back the still-idle
        # cash balance out of V_usd's net worth so it isn't double counted as
        # "profit". The XIRR terminal flow below uses the full net worth,
        # since deposits/withdrawals are flows against the WHOLE portfolio.
        cash_bal_native = cash_balance_by_currency([t for t in transactions if t.type != "dividend"])
        cash_usd = 0.0
        for ccy, bal in cash_bal_native.items():
            c = (ccy or "USD").upper()
            cash_usd += bal * _live_to_usd("GBP" if c == "GBp" else c)
        current_value_usd = net_worth_usd - cash_usd
    else:
        current_value_usd = net_worth_usd

    total_invested_usd = sum(cost_open.values())
    unrealized_pnl_usd = current_value_usd - total_invested_usd
    net_profit_usd = unrealized_pnl_usd + realized_pnl_usd + dividends_usd
    simple_roi = (net_profit_usd / cum_buys_cost_usd) if cum_buys_cost_usd > 0 else 0.0

    xirr_ending_value = net_worth_usd if has_external_cashflows(transactions) else current_value_usd
    if xirr_ending_value > 0:
        xirr_flows.append((date.today(), xirr_ending_value))
    xirr_rate = _xirr(xirr_flows)  # None when it cannot be computed
    if flows_out is not None:
        flows_out.extend(xirr_flows)  # the combined view pools every portfolio's flows

    return {
        "currency": "USD",
        "current_value": money.round_money(current_value_usd),
        "total_invested": money.round_money(total_invested_usd),
        "cum_buys_cost": money.round_money(cum_buys_cost_usd),
        "realized_pnl": money.round_money(realized_pnl_usd),
        "dividends": money.round_money(dividends_usd),
        "unrealized_pnl": money.round_money(unrealized_pnl_usd),
        "net_profit": money.round_money(net_profit_usd),
        "simple_roi": round(simple_roi * 100, 2),
        "xirr": round(xirr_rate * 100, 2) if xirr_rate is not None else None,
    }


def _lifetime_money_weighted_scope(transactions, V_usd: pd.Series, start_date: date) -> dict:
    """`_lifetime_money_weighted` for one or several portfolios.

    One portfolio: exactly `_lifetime_money_weighted`. Several: each portfolio
    is evaluated on its own (its own trades-only or cash-aware mode, sells
    matched only against its own shares, its own net worth), then the money
    amounts are added and the XIRR is solved over all portfolios' flows
    together, so the result is money-weighted, not an average of rates."""
    by_portfolio: dict = {}
    for txn in transactions:
        by_portfolio.setdefault(txn.portfolio_id, []).append(txn)
    if len(by_portfolio) <= 1:
        return _lifetime_money_weighted(transactions, V_usd)

    money_keys = ("current_value", "total_invested", "cum_buys_cost", "realized_pnl",
                  "dividends", "unrealized_pnl", "net_profit")
    totals = {k: 0.0 for k in money_keys}
    flows: list[tuple] = []
    for rows in by_portfolio.values():
        v_i, _c, _idx = _build_value_cashflow_series(rows, start_date)
        if v_i is None:
            continue  # no price data: it is left out of the combined series too
        part = _lifetime_money_weighted(rows, v_i, flows_out=flows)
        for key in money_keys:
            totals[key] += part[key]
    xirr_rate = _xirr(flows)
    return {
        "currency": "USD",
        **{k: money.round_money(v) for k, v in totals.items()},
        "simple_roi": round(totals["net_profit"] / totals["cum_buys_cost"] * 100, 2)
        if totals["cum_buys_cost"] > 0 else 0.0,
        "xirr": round(xirr_rate * 100, 2) if xirr_rate is not None else None,
    }


_QUOTE_TYPE_LABEL = {
    "EQUITY": "Stocks",
    "ETF": "ETFs",
    "MUTUALFUND": "Funds",
    "INDEX": "Indices",
    "CRYPTOCURRENCY": "Crypto",
    "CURRENCY": "FX",
    "BOND": "Bonds",
}


def _classify_sector(info: dict) -> str:
    """yfinance only fills `sector` for individual stocks. For ETFs/funds we
    fall back to the fund category (e.g. 'Large Growth', 'Technology') so the
    pie chart doesn't bucket every ETF into 'Unknown'."""
    sector = info.get("sector")
    if sector:
        return sector
    quote_type = (info.get("quoteType") or "").upper()
    if quote_type in ("ETF", "MUTUALFUND"):
        category = info.get("category") or info.get("legalType")
        if category:
            return category
        return "Diversified ETF"
    if quote_type == "CRYPTOCURRENCY":
        return "Crypto"
    return "Other"


def _classify_country(info: dict) -> str:
    country = info.get("country")
    if country:
        return country
    # ETFs often expose region/domicile rather than country.
    region = info.get("region") or info.get("market")
    if region:
        return region
    return "Other"


def _weighted(totals: dict, profit: dict | None = None) -> list:
    """[{name, value, weight%, profit}] sorted desc; weight base is the dict's own sum.

    `profit` maps a row name to its realized + unrealized profit; rows without
    an entry (Cash) get None, which the dashboard renders as a dash."""
    denom = sum(totals.values())
    profit = profit or {}
    return [
        {"name": name, "value": money.round_money(value),
         "weight": round(value / denom * 100, 2) if denom > 0 else 0,
         "profit": money.round_money(profit[name]) if name in profit else None}
        for name, value in sorted(totals.items(), key=lambda x: -x[1])
    ]


def _cash_currency_breakdown(
    db: Session, portfolio: Portfolio, txns: list, cash, display_ccy: str,
    inputs=None,
) -> dict[str, float]:
    """One portfolio's cash split by native currency (value in `display_ccy`),
    for the FX-exposure ("currencies") dimension. `cash` is that portfolio's
    `networth_cash` result, so the split follows the same rule (T212 snapshot,
    else ledger, else none) and its parts add up to `cash.amount`."""
    from broker_cash import current_t212_cash, interest_rate_config
    from cash_ledger import cash_balance_by_currency, accrued_interest
    from fx import cash_amount_to_display
    from models import CashInterestRate

    if cash.source == "broker":
        snapshot = current_t212_cash(
            db, portfolio, display_ccy,
            **({"balance": inputs.balances.get(portfolio.id)} if inputs else {}),
        )
        if snapshot is not None and abs(cash.amount) > 0.005:
            return {snapshot.currency: cash.amount}
        return {}
    if cash.source != "ledger":
        return {}
    rates = interest_rate_config(
        inputs.rates.get(portfolio.id, []) if inputs else
        db.query(CashInterestRate).filter(
            CashInterestRate.portfolio_id == portfolio.id,
            CashInterestRate.workspace_id == portfolio.workspace_id,
        ).all()
    )
    balances = cash_balance_by_currency(txns)
    accrued = accrued_interest(txns, rates)
    out: dict[str, float] = {}
    for ccy in set(balances) | set(accrued):
        v = cash_amount_to_display(balances.get(ccy, 0.0) + accrued.get(ccy, 0.0), ccy, display_ccy)
        if abs(v) > 0.005:
            out[ccy] = v
    return out


def _allocation_totals(db: Session, scope: PortfolioScope, display_ccy: str) -> dict:
    """Raw (un-weighted) per-dimension market-value totals for a scope (one
    portfolio, or every active portfolio combined), in `display_ccy` (any
    display currency; EUR/GBP/PLN cross through CZK).
    Cash is folded into sectors/asset_types/
    currencies (never countries), matching get_summary's Cash figure; in a
    combined scope each portfolio's cash follows its own rule and is then added.
    This is the shared core behind both /sector-breakdown and the
    cross-portfolio Overview."""
    from broker_cash import networth_cash, preload_cash_inputs
    from currency_codes import normalize_currency

    if isinstance(scope, Portfolio):  # a bare portfolio is a one-portfolio scope
        scope = PortfolioScope((scope,), scope.workspace_id, False)

    display_ccy = normalize_currency(display_ccy)
    in_czk = display_ccy == "CZK"

    transactions = _get_scope_transactions(db, scope)

    # Cash bucket: guarded on external cashflows (deposit/withdrawal rows), same
    # semantic as get_summary -- a portfolio with none does not get a Cash bucket
    # at all (holdings-only breakdown, weights sum to 100 as before the cash
    # model). When gated on, the value is FOLDED (balance + accrued interest),
    # matching get_summary's "Cash" figure so the allocation bucket and the
    # dashboard headline agree. Sourced from the FULL transaction list (all
    # types) -- _get_scope_transactions above is trade-guarded (TRADE_TYPES + ticker)
    # and excludes cash rows entirely, so it cannot be reused for this.
    txns = db.query(Transaction).filter(
        Transaction.portfolio_id.in_(scope.ids), Transaction.workspace_id == scope.workspace_id,
    ).all()
    txns_by_portfolio: dict = defaultdict(list)
    for t in txns:
        txns_by_portfolio[t.portfolio_id].append(t)
    # Per-currency cash (native ccy -> display value) feeds the FX-exposure
    # ("currencies") dimension. Same per-portfolio rule as the folded Cash
    # bucket; the sum of these equals cash_total so the dimensions reconcile.
    cash_by_ccy_display: dict[str, float] = {}
    cash_total = 0.0
    cash_inputs = preload_cash_inputs(db, scope.portfolios)  # two statements, not three per portfolio
    for portfolio in scope.portfolios:
        own_txns = txns_by_portfolio.get(portfolio.id, [])
        cash = networth_cash(db, portfolio, own_txns, display_ccy, inputs=cash_inputs)
        cash_total += cash.amount
        for ccy, v in _cash_currency_breakdown(
            db, portfolio, own_txns, cash, display_ccy, inputs=cash_inputs,
        ).items():
            cash_by_ccy_display[ccy] = cash_by_ccy_display.get(ccy, 0.0) + v
    has_cash = abs(cash_total) > 0.005

    if not transactions:
        # Cash-only portfolio (no trades yet): still surface the Cash slice —
        # it's 100% of the (non-holdings) allocation -- but only when the guard
        # above found an actual deposit/withdrawal (has_cash already reflects it).
        # Countries stays empty: cash has no country, so it's excluded from that
        # dimension entirely (holdings-only pie).
        sectors = {"Cash": money.round_money(cash_total)} if has_cash else {}
        return {"sectors": sectors, "countries": {}, "asset_types": dict(sectors),
                "currencies": dict(cash_by_ccy_display) if has_cash else {},
                "total_value": 0.0, "profit": {}}

    from routers.portfolio import _build_holdings, _live_fx_to_czk, _live_to_usd

    active = _build_holdings(transactions)  # shares only; values converted live below
    # Cost basis and realized P&L per ticker in the display currency, closed
    # positions included so a fully sold name still counts its realized gain.
    ledger = _build_holdings(transactions, include_closed=True, display_ccy=display_ccy)

    sector_totals: dict[str, float] = defaultdict(float)
    country_totals: dict[str, float] = defaultdict(float)
    type_totals: dict[str, float] = defaultdict(float)
    currency_totals: dict[str, float] = defaultdict(float)  # native trading ccy -> display value
    # Realized + unrealized profit per dimension row, keyed like the *_totals.
    profit_totals: dict[str, dict[str, float]] = {
        "sectors": defaultdict(float), "countries": defaultdict(float),
        "asset_types": defaultdict(float), "currencies": defaultdict(float),
    }
    total_value = 0.0
    fx_cache: dict[str, float] = {}
    closed = [t for t in ledger if t not in active]
    infos = market_data.get_infos(list(active.keys()) + closed)  # one bounded, concurrent batch

    for ticker, data in active.items():
        try:
            info = infos.get(ticker, {})
            price = info.get("currentPrice") or info.get("regularMarketPrice") or 0
            ticker_ccy = (info.get("currency") or "USD")
            # Normalize pence-denominated LSE quotes to GBP, then apply FX.
            divisor = 100.0 if ticker_ccy == "GBp" else 1.0
            native_value = data["shares"] * float(price) / divisor
            fx_ccy = "GBP" if ticker_ccy == "GBp" else ticker_ccy
            if in_czk:
                live_fx = _live_fx_to_czk(fx_ccy, fx_cache)
            elif display_ccy == "USD":
                live_fx = _live_to_usd(fx_ccy)
            else:  # EUR, GBP, PLN...: native -> CZK -> display, as get_holdings does
                live_fx = _live_fx_to_czk(fx_ccy, fx_cache) / _live_fx_to_czk(display_ccy, fx_cache)
            market_value = native_value * live_fx

            sector = _classify_sector(info)
            country = _classify_country(info)
            quote_type = (info.get("quoteType") or "EQUITY").upper()
            type_label = _QUOTE_TYPE_LABEL.get(quote_type, quote_type.title() if quote_type else "Other")
            # FX exposure groups by the security's native trading currency
            # (pence-quoted LSE names normalized to GBP, matching the value calc).
            trade_ccy = "GBP" if ticker_ccy == "GBp" else (ticker_ccy or "USD").upper()

            sector_totals[sector] += market_value
            country_totals[country] += market_value
            type_totals[type_label] += market_value
            currency_totals[trade_ccy] += market_value
            total_value += market_value

            held = ledger.get(ticker, {})
            profit = held.get("realized_pnl", 0.0)
            if price:  # no quote -> value is 0, so an "unrealized loss" would be fiction
                profit += market_value - held.get("cost", 0.0)
            for key, label in (("sectors", sector), ("countries", country),
                               ("asset_types", type_label), ("currencies", trade_ccy)):
                profit_totals[key][label] += profit
        except Exception:
            continue

    # Fully sold names add their realized gain to the row that classifies them,
    # but never create a row of their own (the card lists current holdings).
    for ticker in closed:
        realized = ledger[ticker]["realized_pnl"]
        if not realized:
            continue
        try:
            info = infos.get(ticker, {})
            quote_type = (info.get("quoteType") or "EQUITY").upper()
            ticker_ccy = info.get("currency") or "USD"
            for key, label in (
                ("sectors", _classify_sector(info)),
                ("countries", _classify_country(info)),
                ("asset_types", _QUOTE_TYPE_LABEL.get(quote_type, quote_type.title() if quote_type else "Other")),
                ("currencies", "GBP" if ticker_ccy == "GBp" else ticker_ccy.upper()),
            ):
                profit_totals[key][label] += realized
        except Exception:
            continue

    if has_cash:
        # Append Cash to sector/asset-type — it has no dimension of its own.
        # Country deliberately gets NO Cash slice (cash has no country); its
        # weights renormalize over holdings alone. For currencies, cash is
        # folded into its actual native currency (real FX exposure).
        sector_totals["Cash"] = cash_total
        type_totals["Cash"] = cash_total
        for ccy, v in cash_by_ccy_display.items():
            currency_totals[ccy] += v

    return {
        "sectors": dict(sector_totals),
        "countries": dict(country_totals),
        "asset_types": dict(type_totals),
        "currencies": dict(currency_totals),
        "total_value": total_value,
        "profit": {key: dict(values) for key, values in profit_totals.items()},
    }


# The Allocation page (a Free feature) renders this, so it is gated by the Free
# `allocation` capability. Do not move it back to `portfolio_analytics`: that
# gave every Free account a 403 and an upgrade toast on the Allocation page.
@router.get("/sector-breakdown", dependencies=[Depends(require_capability("allocation"))])
def sector_breakdown(
    currency: str = "USD",
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    from currency_codes import normalize_currency
    display_ccy = normalize_currency(currency)
    if len(display_ccy) != 3 or not display_ccy.isalpha() or display_ccy == "GBX":
        display_ccy = "USD"  # not a currency code: keep the historic default
    raw = _allocation_totals(db, scope, display_ccy)
    return {
        "currency": display_ccy,
        "sectors": _weighted(raw["sectors"], raw["profit"].get("sectors")),
        "countries": _weighted(raw["countries"], raw["profit"].get("countries")),
        "asset_types": _weighted(raw["asset_types"], raw["profit"].get("asset_types")),
        "currencies": _weighted(raw["currencies"], raw["profit"].get("currencies")),
        "total_value": money.round_money(raw["total_value"]),
    }


@router.get("/correlation", dependencies=[Depends(require_capability("portfolio_analytics"))])
def correlation_matrix(
    period: str = "1y",
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
):
    transactions = _get_transactions(db, portfolio)
    if not transactions:
        return {"tickers": [], "matrix": []}

    from routers.portfolio import _build_holdings
    active = _build_holdings(transactions)
    tickers = list(active.keys())
    if len(tickers) < 2:
        return {"tickers": tickers, "matrix": [[1.0]] if tickers else []}

    period_map = {"3m": 90, "6m": 180, "1y": 365, "2y": 730}
    days = period_map.get(period, 365)
    start_date = date.today() - timedelta(days=days)

    yf_to_orig: dict[str, str] = {}
    for t in tickers:
        yf_to_orig.setdefault(yf_symbol(t), t)
    yf_tickers = list(yf_to_orig.keys())

    # Returns need one continuous unit, so every split stays adjusted.
    closes = _load_close_panel(yf_tickers, start_date, keep_split=lambda *_: True)
    if closes.empty:
        return {"tickers": [], "matrix": []}
    closes = closes.rename(columns=yf_to_orig)

    returns = closes.pct_change().dropna(how="all")

    # Drop columns with too few observations to produce a stable correlation.
    min_obs = max(20, len(returns) // 4)
    available = [t for t in tickers if t in returns.columns and returns[t].count() >= min_obs]
    if len(available) < 2:
        return {"tickers": available, "matrix": [[1.0]] if available else []}

    corr = returns[available].corr(min_periods=min_obs)
    matrix = []
    for a in available:
        row = []
        for b in available:
            v = corr.loc[a, b]
            row.append(round(float(v), 3) if pd.notna(v) else 0.0)
        matrix.append(row)

    return {
        "tickers": available,
        "matrix": matrix,
        "observations": len(returns),
    }
