"""Direct tests of the single Money / FX rules module (`backend/money.py`)."""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import pytest

import money
from tests.helpers import make_txn

D = date(2026, 1, 2)


# --- rounding ----------------------------------------------------------------

@pytest.mark.parametrize("value", [0.005, 1.005, 2.675, 10.005 * 3 * 22.0, -1.005, 1e-9, 123456.789])
def test_rounding_helpers_are_python_round_at_the_documented_places(value):
    assert money.round_money(value) == round(value, 2)
    assert money.round_price(value) == round(value, 4)
    assert money.round_precise(value) == round(value, 6)
    assert money.round_qty(value) == round(value, 8)


# --- fill on write -------------------------------------------------------------

def test_lookup_fx_czk_is_one_and_a_miss_is_none():
    assert money.lookup_fx({}, "CZK", D) == 1.0
    assert money.lookup_fx({("USD", D): 22.0}, "USD", D) == 22.0
    assert money.lookup_fx({("USD", D): 22.0}, "EUR", D) is None
    # Keys are normalised currency codes; no re-normalising happens here.
    assert money.lookup_fx({("USD", D): 22.0}, "usd", D) is None


def test_missing_fx_keys_skips_rows_that_already_have_a_rate():
    rows = [
        {"currency": "USD", "date": D, "fx_to_czk": None},
        {"currency": "EUR", "date": D, "fx_to_czk": 25.0},
        {"currency": "GBp", "date": D},
        {"currency": "USD", "date": D, "fx_to_czk": 0},
    ]
    assert money.missing_fx_keys(rows) == {("USD", D), ("GBp", D)}


def test_fill_missing_fx_rules():
    rows = [
        {"currency": "USD", "date": D, "fx_to_czk": None},
        {"currency": "czk", "date": D, "fx_to_czk": None},
        {"currency": "EUR", "date": D, "fx_to_czk": 24.9},
        {"currency": "JPY", "date": D},
        {"currency": "GBp", "date": D},
    ]
    money.fill_missing_fx(rows, {("USD", D): 22.0, ("GBX", D): 0.29})
    assert [r["fx_to_czk"] for r in rows] == [22.0, 1.0, 24.9, None, 0.29]


def test_settlement_cash_amount():
    assert money.settlement_cash_amount(3, 10.0, 22.0) == 660.0
    assert money.settlement_cash_amount(3, 10.0, None) is None
    assert money.settlement_cash_amount(3, 10.0, 0) is None
    assert money.settlement_cash_amount(0.3333, 7.77, 21.987) == round(0.3333 * 7.77 * 21.987, 2)


def test_native_cash_to_czk_rounds_to_cents():
    assert money.native_cash_to_czk(10.0, 22.123456) == 221.23


# --- Trading 212 export conventions ----------------------------------------------

def test_t212_split_fx():
    assert money.t212_split_fx("CZK", 0.5) == 1.0
    assert money.t212_split_fx("USD", 0.05) == pytest.approx(20.0)
    assert money.t212_split_fx("USD", None) is None
    assert money.t212_split_fx("USD", 0.0) is None


def _trade(**kw):
    base = dict(currency="USD", total_currency="CZK", txn_type="buy", total=2200.0,
                shares=10.0, price=10.0, exchange_rate=0.05)
    base.update(kw)
    return money.t212_trade_fx(**base)


def test_t212_trade_rate_is_the_inverse_of_the_quoted_exchange_rate():
    assert _trade() == pytest.approx(20.0)
    assert _trade(exchange_rate=None) is None


def test_t212_dividend_rate_is_total_over_gross():
    assert _trade(txn_type="dividend", total=-2150.0, exchange_rate=None) == pytest.approx(21.5)
    # No usable total: the quoted rate is already CZK per price-ccy.
    assert _trade(txn_type="dividend", total=None, exchange_rate=21.0) == 21.0
    assert _trade(txn_type="dividend", total=None, exchange_rate=None) is None


def test_t212_czk_instrument_is_one_and_non_czk_total_is_left_for_the_lookup():
    assert _trade(currency="CZK") == 1.0
    assert _trade(currency="CZK", total_currency="EUR") == 1.0
    assert _trade(total_currency="EUR") is None


# --- DisplayFx -----------------------------------------------------------------------

def test_display_fx_injected_collaborators_and_read_time_rule():
    txns = [make_txn("SAP", "buy", 1, 100, currency="EUR", date=D)]
    live = {"USD": 20.0, "EUR": 25.0}
    asked = []

    def history(pairs):
        asked.extend(pairs)
        return {("USD", D): 25.0}

    fx = money.DisplayFx("USD", txns, {}, live_rate=lambda c, cache: live[c], history=history)
    assert asked == [("USD", D)]
    assert fx.rate("USD", D, 22.5) == 1.0                      # never converted
    assert fx.rate("EUR", D, 27.5) == pytest.approx(1.1)       # snapshot / that day's USD rate
    assert fx.rate("CZK", D) == pytest.approx(0.04)
    assert fx.rate("EUR", D, None) == pytest.approx(1.25)      # no rate stored: today's cross rate


def test_display_fx_czk_view_needs_no_history():
    def boom(pairs):
        raise AssertionError("history must not be fetched for the CZK view")

    fx = money.DisplayFx("CZK", [make_txn(currency="EUR", date=D)], None,
                         live_rate=lambda c, cache: 1.0, history=boom)
    assert fx.rate("EUR", D, 24.0) == 24.0


# --- single place guard ------------------------------------------------------------

BACKEND = Path(__file__).resolve().parent.parent
_FILL_PATTERNS = [
    re.compile(r"fx_map\.get\("),
    re.compile(r"round\([^()\n]*\*[^()\n]*fx[^()\n]*, ?2\)"),
]


@pytest.mark.parametrize("name", [
    "routers/portfolio.py", "routers/cash.py", "t212_sync.py", "ledger_import.py",
    "import_workflow.py", "routers/analytics.py",
])
def test_no_inline_fx_fill_or_settlement_rounding_outside_money(name):
    """Fill-on-write lookups and settlement rounding live in money.py only."""
    text = (BACKEND / name).read_text(encoding="utf8")
    for pattern in _FILL_PATTERNS:
        assert not pattern.search(text), f"{name} re-implements a money.py rule: {pattern.pattern}"
