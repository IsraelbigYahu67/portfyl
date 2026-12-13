"""Money, rounding and FX rules: the one place that states them.

Everything here is pure policy with no network and no database. Fetching rates
lives in `fx.py` (daily history, `fetch_fx_to_czk` / `bulk_fetch_fx`) and the
live-quote fallback chain in `routers.portfolio._live_fx_to_czk`; both feed the
rules below.

Rules (unchanged by the consolidation, pinned by
`tests/test_money_rules_characterization.py` and `tests/test_money.py`):

* **Money is normalised to CZK.** A transaction carries `fx_to_czk`, the rate
  of its own currency on its own date (CZK = 1.0; GBX pence = the pound rate
  / 100, see `currency_codes.SUBUNITS`).
* **Fill on write, never at startup.** A missing rate is looked up when the
  row is written (file import, API sync, manual trade or cash entry). There is
  no startup backfill. A lookup that finds nothing leaves `fx_to_czk` as None.
* **Value at today's rate on read.** A row still without a rate is valued at
  today's live rate when it is read (`DisplayFx.rate`), never a made-up 1.0.
* **Display currency pivots through CZK.** `amount x src->CZK / display->CZK`;
  an amount already in the display currency is never converted.
* **Rounding.** Stored/settled money is rounded to cents (`round_money`);
  precise ledger amounts and dedup keys to 6 places (`round_precise`);
  quantities to 8 (`round_qty`). Python's `round` (banker's rounding on the
  binary float) is the rule, exactly as it was when the calls were inline.
  Percent/ratio display figures (1 to 3 places) stay at their call sites: they
  are presentation, not ledger arithmetic.

Money columns are still authoritative `Float`. The move to `Numeric` is in
progress (plan W4 item 82, `docs/operations/money-numeric-migration.md`):
wave 1 added nullable shadow `*_num` columns that are written alongside the
Float ones (`money_numeric.py`), using `to_decimal` below. Reads still use
the Float columns.
"""
from __future__ import annotations

import math
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation
from typing import Any, Callable, Iterable, Mapping, MutableMapping

from currency_codes import normalize_currency

CZK = "CZK"

# --- rounding ----------------------------------------------------------------

MONEY_DP = 2     # cents: settled/stored money
PRICE_DP = 4     # per-share prices and dividend rates shown to the user
PRECISE_DP = 6   # exact ledger amounts, lot figures, dedup keys
QTY_DP = 8       # share quantities


def round_money(value: float) -> float:
    """Money to cents (settled cash amounts)."""
    return round(value, MONEY_DP)


def round_price(value: float) -> float:
    """Per-share price or dividend rate (4 places)."""
    return round(value, PRICE_DP)


def round_precise(value: float) -> float:
    """Exact ledger amount or dedup-key component (6 places)."""
    return round(value, PRECISE_DP)


def round_qty(value: float) -> float:
    """Share quantity (8 places)."""
    return round(value, QTY_DP)


def to_decimal(value: Any, scale: int, precision: int) -> Decimal | None:
    """A float (or int / Decimal / numeric string) as an exact `Decimal` for a
    `Numeric(precision, scale)` column, or None when it has no such value.

    The float is read through its shortest round-trip text (`Decimal(str(x))`),
    so `0.1` becomes exactly `0.1` and not the binary expansion
    `0.1000000000000000055...`. It is then rounded to `scale` places with
    round-half-even, the decimal counterpart of the banker's rounding Python's
    `round` applies to the float. The two can differ only on a tie that exists
    in the decimal text but not in the binary value (2.675 is stored as
    2.67499999999999982..., so `round(2.675, 2)` is 2.67 while this gives
    2.68); stored money is already rounded by `round_money` / `round_precise`
    before it gets here, so the case does not arise for ledger values.

    None in -> None out. NaN, infinity, unparsable input and a value that does
    not fit `precision` digits also give None: the dual write must never make
    the authoritative Float write fail, and the mismatch finder reports such a
    row (Float set, shadow NULL) instead."""
    if value is None:
        return None
    try:
        if isinstance(value, Decimal):
            exact = value
        elif isinstance(value, (int, str)) and not isinstance(value, bool):
            exact = Decimal(value.strip() if isinstance(value, str) else value)
        else:
            number = float(value)
            if not math.isfinite(number):
                return None
            exact = Decimal(repr(number))
        if not exact.is_finite():
            return None
        quantized = exact.quantize(Decimal(1).scaleb(-scale), rounding=ROUND_HALF_EVEN)
    except (InvalidOperation, TypeError, ValueError, OverflowError):
        return None
    if abs(quantized) >= Decimal(10) ** (precision - scale):
        return None
    return quantized


# --- rate lookup and fill-on-write ---------------------------------------------

FxMap = Mapping[tuple[str, date], float]


def lookup_fx(fx_map: FxMap, currency: str, on: date) -> float | None:
    """Rate currency->CZK on `on` from a `bulk_fetch_fx` result: 1.0 for CZK,
    None when the batch did not resolve it (the read-time rule then applies).
    `currency` must already be normalised (`currency_codes.normalize_currency`),
    exactly as the batch keys are."""
    return 1.0 if currency == CZK else fx_map.get((currency, on))


def missing_fx_keys(rows: Iterable[Mapping[str, Any]]) -> set[tuple[str, date]]:
    """`(currency, date)` of every row dict that has no usable `fx_to_czk`
    yet: the argument for one `bulk_fetch_fx` call."""
    return {(row["currency"], row["date"]) for row in rows if not row.get("fx_to_czk")}


def fill_missing_fx(rows: Iterable[MutableMapping[str, Any]], fx_map: FxMap) -> None:
    """Set `fx_to_czk` on row dicts that lack one: CZK 1.0, else the batch
    rate, else None. A rate already on the row (exact, from the file) wins."""
    for row in rows:
        if not row.get("fx_to_czk"):
            row["fx_to_czk"] = lookup_fx(fx_map, normalize_currency(row["currency"]), row["date"])


# The ledger columns `ck_transactions_finite_numbers` (migration 0037) keeps
# NaN and +-Infinity out of; the application rejects them first so the CHECK is
# only a last line of defence and never turns into an HTTP 500.
FINITE_LEDGER_FIELDS: tuple[str, ...] = ("shares", "price", "amount", "cash_amount", "fx_to_czk")


def require_finite_ledger_row(row: Mapping[str, Any]) -> None:
    """Raise `ValueError` naming the first ledger number of a row dict that is
    NaN or infinite (None is fine: those columns are nullable or defaulted).
    Callers collect the message into the import preview's row errors."""
    for field in FINITE_LEDGER_FIELDS:
        value = row.get(field)
        if value is None:
            continue
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{field} must be a number, got {value!r}") from None
        if not math.isfinite(number):
            raise ValueError(f"{field} must be a finite number, got {value!r}")


def settlement_cash_amount(shares: float, price: float, fx_to_czk: float | None) -> float | None:
    """CZK settlement of a manual trade: `shares x price x fx` to cents, or
    None without a rate (settlement stays unset, `signed_cash` falls back to
    the native amount)."""
    return round_money(shares * price * fx_to_czk) if fx_to_czk else None


def native_cash_to_czk(native_amount: float, fx_to_czk: float) -> float:
    """A provider's paid/settled native amount converted to CZK cents."""
    return round_money(native_amount * fx_to_czk)


def to_czk(amount: float, fx_to_czk: float | None) -> float | None:
    """`amount x fx_to_czk`, or None when the rate is unknown, so a caller can
    flag the data gap instead of emitting a wrong total. A rate of 0.0 is a
    rate (the result is 0.0): only None means unknown."""
    if fx_to_czk is None:
        return None
    return amount * fx_to_czk


def convert_via_czk(amount: float, src_to_czk: float, display_to_czk: float) -> float:
    """`amount` of one currency in another, pivoting through CZK:
    `amount x src->CZK / display->CZK`. The operation order is part of the
    rule (float arithmetic is not associative); `cross_rate` is the same pivot
    as a factor for callers that convert many amounts with one pair."""
    return amount * src_to_czk / display_to_czk


# --- cash interest -------------------------------------------------------------------

INTEREST_DAY_COUNT = 365.0  # actual/365, straight line (no compounding)


def interest_for_days(balance: float, annual_rate: float, days: int) -> float:
    """Straight-line interest on `balance` for `days` at `annual_rate` (a
    fraction: 0.05 = 5 %), actual/365. Unrounded; the accrual total is rounded
    to cents once with `round_money`."""
    return balance * annual_rate * days / INTEREST_DAY_COUNT


# --- broker export conventions ---------------------------------------------------

def t212_split_fx(currency: str, exchange_rate: float | None) -> float | None:
    """Trading 212 CSV split rows quote `Exchange rate` as price-ccy per CZK."""
    if currency == CZK:
        return 1.0
    return 1.0 / exchange_rate if exchange_rate else None


def t212_trade_fx(
    *, currency: str, total_currency: str, txn_type: str, total: float | None,
    shares: float | None, price: float | None, exchange_rate: float | None,
) -> float | None:
    """`fx_to_czk` for a Trading 212 CSV trade/dividend row, exact from the
    export rather than a rate lookup. Trades quote `Exchange rate` as
    price-ccy per 1 CZK (~0.048 for USD); dividends quote it inverted, CZK per
    1 price-ccy (~21), and Total / (shares x price) reproduces it exactly
    (fees don't apply). Only CZK-settled rows carry a rate; a row whose Total
    is not CZK is left for the fill-on-write lookup."""
    if currency == CZK or total_currency != CZK:
        return 1.0 if currency == CZK else None
    if txn_type == "dividend":
        if total and shares and price:
            return abs(total) / (shares * price)
        return exchange_rate or None
    if exchange_rate:
        return 1.0 / exchange_rate
    return None


# --- display currency ---------------------------------------------------------------

def cross_rate(src_to_czk: float, display_to_czk: float) -> float:
    """Factor turning an amount in `src` into the display currency, pivoting
    through CZK."""
    return src_to_czk / display_to_czk


LiveRate = Callable[[str, dict], float]
HistoryFetch = Callable[[Iterable[tuple[str, date]]], dict]


class DisplayFx:
    """Converts money booked on a past date into the display currency at the
    rate of that date, pivoting through CZK:

        amount x (its ccy -> CZK on the date) / (display -> CZK on the date)

    The first leg is the transaction's own `fx_to_czk` snapshot; the second
    comes from one batched daily history. An amount already in the display
    currency is never converted, so a US stock in the USD view is pure
    dollars: its return is the stock's own, untouched by the koruna. In the
    CZK view the second leg is 1, i.e. exactly the per-transaction snapshot.
    Today's value is converted at live rates by the callers, as before.

    `live_rate(ccy, cache)` (today's rate to CZK) and `history(pairs)` (the
    batched daily history, `fx.bulk_fetch_fx`) are injected so this class stays
    free of the network layer."""

    def __init__(self, display_ccy: str, transactions, live_cache: dict | None,
                 *, live_rate: LiveRate, history: HistoryFetch):
        self.display = normalize_currency(display_ccy)
        self._live = live_cache if live_cache is not None else {}
        self._live_rate = live_rate
        self.live_display_to_czk = live_rate(self.display, self._live)
        self._hist: dict = {}
        if self.display == CZK:
            return
        dates = {
            t.date for t in transactions
            if t.date and (
                normalize_currency(t.currency) != self.display
                or normalize_currency(getattr(t, "cash_currency", None),
                                      default=self.display) != self.display
            )
        }
        if dates:
            try:
                self._hist = history((self.display, d) for d in dates)
            except Exception:
                self._hist = {}  # no history: degrade to today's display rate

    def _display_to_czk_on(self, on) -> float:
        if self.display == CZK:
            return 1.0
        return self._hist.get((self.display, on)) or self.live_display_to_czk

    def rate(self, ccy: str | None, on, snapshot_to_czk: float | None = None) -> float:
        src = normalize_currency(ccy)
        if src == self.display:
            return 1.0
        if src == CZK:
            src_to_czk = 1.0
        elif snapshot_to_czk:
            src_to_czk = snapshot_to_czk
        else:
            # No rate stored with the row: today's cross rate is all we have.
            return cross_rate(self._live_rate(src, self._live), self.live_display_to_czk)
        return cross_rate(src_to_czk, self._display_to_czk_on(on))
