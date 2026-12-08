"""Golden values for the money / FX arithmetic that plan W4 item 83 moved
into `money.py` (`convert_via_czk`, `to_czk`, `accrued_interest_amount`, the
`round_*` call sites). Written and run against the code BEFORE it was moved:
the pinned numbers are what the inline expressions produced, so any change in
operation order (float arithmetic is not associative) or rounding fails here.
"""
from __future__ import annotations

from datetime import date
from unittest.mock import patch

import pytest

import fx
import money
from cash_ledger import accrued_interest
from routers import analytics
from tests.helpers import make_txn

RATES = {"USD": 22.123, "EUR": 24.456, "CZK": 1.0}


@pytest.fixture
def rates():
    with patch.object(fx, "fetch_fx_to_czk", lambda ccy, on: RATES.get(ccy)):
        yield


# --- fx.convert_amount: native -> CZK -> display, `amount * src / display` ----------

@pytest.mark.parametrize("amount, src, dst, expected", [
    (100.0, "USD", "EUR", 90.46041871115473),
    (1234.56, "eur", "usd", 1364.7515870361162),
    (0.1, "USD", "CZK", 2.2123000000000004),
    (5.0, "CZK", "EUR", 0.20444880601897286),
    (5.0, "USD", "USD", 5.0),      # same currency is never converted
    (5.0, "USD", "XXX", 5.0),      # unknown display rate: amount left as is
    (5.0, "XXX", "USD", 5.0),      # unknown source rate: amount left as is
])
def test_convert_amount_golden(rates, amount, src, dst, expected):
    assert fx.convert_amount(amount, src, dst) == expected  # exact, not approx


# --- cash_ledger.accrued_interest: balance x rate x days / 365, cents -----------------

def _cash(kind, amount, ccy, on):
    return make_txn(None, kind, 0, 0, currency=ccy, date=on, amount=amount)


def test_accrued_interest_golden_two_currencies_with_a_withdrawal():
    txns = [_cash("deposit", 1000.0, "CZK", date(2026, 1, 1)),
            _cash("withdrawal", 300.0, "CZK", date(2026, 3, 1)),
            _cash("deposit", 777.77, "USD", date(2026, 2, 1))]
    rates = {"CZK": {"enabled": True, "annual_rate": 0.025, "start_date": None},
             "USD": {"enabled": True, "annual_rate": 0.045, "start_date": None}}
    assert accrued_interest(txns, rates, as_of=date(2026, 7, 1)) == {"CZK": 9.89, "USD": 14.38}


def test_accrued_interest_golden_starts_after_the_last_real_interest_row():
    txns = [_cash("deposit", 1000.0, "CZK", date(2026, 1, 1)),
            _cash("interest", 1.0, "CZK", date(2026, 3, 10))]
    rates = {"CZK": {"enabled": True, "annual_rate": 0.025, "start_date": None}}
    assert accrued_interest(txns, rates, as_of=date(2026, 7, 1)) == {"CZK": 7.68}


def test_accrued_interest_golden_honours_the_configured_start_date():
    txns = [_cash("deposit", 1000.0, "CZK", date(2026, 1, 1))]
    rates = {"CZK": {"enabled": True, "annual_rate": 0.025, "start_date": date(2026, 4, 1)}}
    assert accrued_interest(txns, rates, as_of=date(2026, 7, 1)) == {"CZK": 6.23}


# --- analytics._to_czk ---------------------------------------------------------------

def test_to_czk_golden():
    assert analytics._to_czk(10.0, 22.5) == 225.0
    assert analytics._to_czk(0.1, 3.0) == 0.30000000000000004
    assert analytics._to_czk(10.0, None) is None  # unknown FX is a data gap, not 0
    assert analytics._to_czk(10.0, 0.0) == 0.0


# --- the rounding helpers are Python's round, exactly ------------------------------------

TIES = [0.0, 0.125, 0.375, 1.005, 2.675, 1234.565, -2.675, 99.995, 1e-7, 123456.785, 0.5, 1.5, 2.5]


@pytest.mark.parametrize("value", TIES)
def test_round_helpers_equal_builtin_round(value):
    assert money.round_money(value) == round(value, 2)
    assert money.round_price(value) == round(value, 4)
    assert money.round_precise(value) == round(value, 6)
    assert money.round_qty(value) == round(value, 8)


# --- the new money.py helpers themselves ---------------------------------------------------

def test_money_helpers_match_the_inline_expressions_they_replaced():
    assert money.convert_via_czk(100.0, 22.123, 24.456) == 100.0 * 22.123 / 24.456
    assert money.to_czk(0.1, 3.0) == 0.1 * 3.0
    assert money.to_czk(5.0, None) is None
    assert money.interest_for_days(1000.0, 0.025, 181) == 1000.0 * 0.025 * 181 / 365.0
    assert money.interest_for_days(1000.0, 0.025, 0) == 0.0
