"""Per-ticker dividend-growth analytics: annual DPS series, growth streak,
CAGR, YoY, and payout ratio. Prefers Shibui's quarterly `dividends_per_share`
(one point per fiscal quarter, NYSE/NASDAQ common stock only); falls back to
yfinance's per-payment `.dividends` history for anything Shibui doesn't
cover. Cached in-process. Leaf module — must not import from routers.*."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from typing import Optional

import pandas as pd
import yfinance as yf

import market_data
import money

import shibui_client
from cache import ttl_cache
from ticker_map import yf_symbol

_GROWTH_TTL = 3600  # 1h — dividend schedules change slowly


def _to_pct(v: Optional[float]) -> Optional[float]:
    """Decimal fraction (0.42) -> percent (42.0)."""
    return None if v is None else round(v * 100, 2)


def _annual_dps(dividends: pd.Series) -> list[dict]:
    """Sum per-share payments into calendar-year totals, ascending by year."""
    totals: dict[int, float] = defaultdict(float)
    for ts, amt in dividends.items():
        try:
            year = pd.Timestamp(ts).year
            totals[year] += float(amt)
        except (TypeError, ValueError):
            continue
    return [{"year": y, "dps": money.round_price(totals[y])} for y in sorted(totals)]


def _closed(annual: list[dict], current_year: int) -> list[dict]:
    """Only fully-elapsed years — the in-progress year has partial data."""
    return [a for a in annual if a["year"] < current_year]


def _streak(annual: list[dict], current_year: int) -> int:
    """Consecutive most-recent closed years with a strictly higher DPS than
    the prior year (dividend-aristocrat style count of consecutive raises)."""
    closed = _closed(annual, current_year)
    streak = 0
    for i in range(len(closed) - 1, 0, -1):
        if closed[i]["dps"] > closed[i - 1]["dps"] and closed[i]["year"] == closed[i - 1]["year"] + 1:
            streak += 1
        else:
            break
    return streak


def _cagr(annual: list[dict], current_year: int, max_years: int = 5) -> tuple[Optional[float], int]:
    """CAGR of annual DPS over up to the last `max_years` closed years.
    Returns (cagr_pct, years_spanned). None cagr if start<=0 or <2 points."""
    closed = _closed(annual, current_year)
    if len(closed) < 2:
        return None, 0
    window = closed[-(max_years + 1):]
    start = window[0]["dps"]
    end = window[-1]["dps"]
    years = window[-1]["year"] - window[0]["year"]
    if start <= 0 or years <= 0:
        return None, max(years, 0)
    cagr = (end / start) ** (1.0 / years) - 1.0
    return round(cagr * 100, 2), years


def _yoy(annual: list[dict], current_year: int) -> Optional[float]:
    """Last closed year vs. the year before it, in percent."""
    closed = _closed(annual, current_year)
    if len(closed) < 2:
        return None
    prev, last = closed[-2]["dps"], closed[-1]["dps"]
    if prev <= 0:
        return None
    return round((last / prev - 1.0) * 100, 2)


def _quarterly_dividends_from_shibui(symbol: str) -> Optional[pd.Series]:
    """Best-effort quarterly per-share dividend series from Shibui's
    `fundamentals_derived_quarterly.dividends_per_share` -- one point per
    fiscal quarter-end date, already $-per-share (no aggregation needed).
    Returns None on any failure or when Shibui has no coverage for this
    ticker (non NYSE/NASDAQ common stock), so the caller falls back to
    yfinance's per-payment `.dividends` series."""
    if not shibui_client.TICKER_RE.match(symbol):
        return None
    sql = (
        "SELECT date, dividends_per_share"
        " FROM shibui.fundamentals_derived_quarterly"
        f" WHERE ticker = '{symbol}' AND dividends_per_share IS NOT NULL"
        " ORDER BY date"
        " LIMIT 200"
    )
    try:
        rows = shibui_client.query(sql, f"Quarterly dividend payments for {symbol}")
    except shibui_client.ShibuiError:
        return None
    if not rows:
        return None
    try:
        idx = pd.to_datetime([r["date"] for r in rows])
        return pd.Series([float(r["dividends_per_share"]) for r in rows], index=idx)
    except (TypeError, ValueError, KeyError):
        return None


@ttl_cache(_GROWTH_TTL)
def compute_dividend_growth(symbol: str, _current_year: int | None = None) -> dict:
    """Growth stats for one ticker. Best-effort; never raises on bad data.

    `_current_year` is injectable for tests; defaults to today's year.
    """
    current_year = _current_year if _current_year is not None else date.today().year
    empty = {
        "ticker": symbol, "streak_years": 0, "cagr_pct": None,
        "cagr_years_used": 0, "yoy_pct": None, "payout_ratio_pct": None,
        "annual": [], "payments": [], "source": "yfinance",
    }

    div = _quarterly_dividends_from_shibui(symbol)
    source = "shibui" if div is not None else "yfinance"

    try:
        tk = market_data.ticker(yf_symbol(symbol))
    except Exception:
        tk = None

    if div is None and tk is not None:
        try:
            div = tk.dividends
        except Exception:
            div = None

    # Payout ratio from yfinance .info (best-effort, independent of source/history).
    payout = None
    try:
        info = (tk.info or {}) if tk is not None else {}
        pr = info.get("payoutRatio")
        payout = _to_pct(float(pr)) if pr is not None else None
    except Exception:
        payout = None

    if div is None or getattr(div, "empty", True):
        return {**empty, "payout_ratio_pct": payout, "source": source}

    try:
        # Shibui reports 0.0 (not null) for every quarter a company paid nothing,
        # so the raw series can start years before the first real dividend (or be
        # all zeros for a company that never paid). Start at the first payment.
        div = pd.to_numeric(div, errors="coerce")
        paid = div[div > 0]
        if paid.empty:
            return {**empty, "payout_ratio_pct": payout, "source": source}
        annual = _annual_dps(div[div.index >= paid.index.min()].dropna())
        payments = sorted(
            (
                {"ex_date": pd.Timestamp(ts).date().isoformat(), "amount": money.round_price(float(a))}
                for ts, a in paid.items()
            ),
            key=lambda p: p["ex_date"],
        )
    except Exception:
        return {**empty, "payout_ratio_pct": payout, "source": source}

    cagr_pct, years_used = _cagr(annual, current_year)
    return {
        "ticker": symbol,
        "streak_years": _streak(annual, current_year),
        "cagr_pct": cagr_pct,
        "cagr_years_used": years_used,
        "yoy_pct": _yoy(annual, current_year),
        "payout_ratio_pct": payout,
        "annual": annual,
        "payments": payments,
        "source": source,
    }
