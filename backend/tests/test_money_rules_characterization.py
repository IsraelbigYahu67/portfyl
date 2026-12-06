"""Characterization of the Money / FX rules, written BEFORE they were
consolidated into `backend/money.py` (plan W4 item 83).

These tests go through the long-standing entry points (`routers.portfolio`,
`t212_sync`), so they pin the behaviour that must stay identical whatever
module now owns the rule:

* a row without a stored rate is filled once, when it is written
  (CZK = 1.0, otherwise the historical daily close, else None);
* a row still without a rate is valued at today's rate when it is read;
* manual-trade settlement cash is `round(shares * price * fx, 2)`;
* the CZK-pivot cross rate used for the display currency.
"""
from __future__ import annotations

from datetime import date
from unittest.mock import patch

import pytest

from models import Transaction
from routers import portfolio as rp
from schemas import TransactionCreate
from tests.helpers import make_txn


# --- _DisplayFx ---------------------------------------------------------------

def _live(rates):
    return lambda ccy, cache: rates[ccy]


class TestDisplayFxCharacterization:
    def test_czk_display_uses_the_row_snapshot_untouched(self):
        with patch.object(rp, "_live_fx_to_czk", _live({"CZK": 1.0})):
            fx = rp._DisplayFx("CZK", [])
        assert fx.rate("USD", date(2026, 1, 2), 22.5) == 22.5
        assert fx.rate("CZK", date(2026, 1, 2), None) == 1.0
        assert fx.rate("czk", date(2026, 1, 2), 99.0) == 1.0

    def test_same_currency_is_never_converted(self):
        with patch.object(rp, "_live_fx_to_czk", _live({"USD": 20.0})), \
             patch.object(rp, "bulk_fetch_fx", return_value={}):
            fx = rp._DisplayFx("USD", [])
        assert fx.rate("USD", date(2026, 1, 2), 22.5) == 1.0
        assert fx.rate(None, date(2026, 1, 2), 22.5) == 1.0  # None -> USD default

    def test_foreign_row_converts_at_snapshot_over_display_rate_of_that_day(self):
        d = date(2026, 1, 2)
        txns = [make_txn("SAP", "buy", 1, 100, currency="EUR", date=d)]
        with patch.object(rp, "_live_fx_to_czk", _live({"USD": 20.0})), \
             patch.object(rp, "bulk_fetch_fx", return_value={("USD", d): 25.0}):
            fx = rp._DisplayFx("USD", txns)
        assert fx.rate("EUR", d, 27.5) == pytest.approx(27.5 / 25.0)

    def test_czk_row_pivots_through_one(self):
        d = date(2026, 1, 2)
        txns = [make_txn("CEZ.PR", "buy", 1, 100, currency="CZK", date=d)]
        with patch.object(rp, "_live_fx_to_czk", _live({"USD": 20.0})), \
             patch.object(rp, "bulk_fetch_fx", return_value={("USD", d): 25.0}):
            fx = rp._DisplayFx("USD", txns)
        assert fx.rate("CZK", d, None) == pytest.approx(1.0 / 25.0)

    def test_missing_history_for_the_day_falls_back_to_live_display_rate(self):
        d = date(2026, 1, 2)
        txns = [make_txn("SAP", "buy", 1, 100, currency="EUR", date=d)]
        with patch.object(rp, "_live_fx_to_czk", _live({"USD": 20.0})), \
             patch.object(rp, "bulk_fetch_fx", return_value={}):
            fx = rp._DisplayFx("USD", txns)
        assert fx.rate("EUR", d, 27.5) == pytest.approx(27.5 / 20.0)

    def test_history_lookup_failure_degrades_to_todays_display_rate(self):
        d = date(2026, 1, 2)
        txns = [make_txn("SAP", "buy", 1, 100, currency="EUR", date=d)]
        with patch.object(rp, "_live_fx_to_czk", _live({"USD": 20.0})), \
             patch.object(rp, "bulk_fetch_fx", side_effect=RuntimeError("down")):
            fx = rp._DisplayFx("USD", txns)
        assert fx.rate("EUR", d, 27.5) == pytest.approx(27.5 / 20.0)

    def test_row_without_snapshot_is_valued_at_todays_cross_rate(self):
        """The 'no rate stored -> today's rate when read' rule."""
        d = date(2026, 1, 2)
        txns = [make_txn("SAP", "buy", 1, 100, currency="EUR", date=d)]
        with patch.object(rp, "_live_fx_to_czk", _live({"USD": 20.0, "EUR": 25.0})), \
             patch.object(rp, "bulk_fetch_fx", return_value={("USD", d): 99.0}):
            fx = rp._DisplayFx("USD", txns)
            assert fx.rate("EUR", d, None) == pytest.approx(25.0 / 20.0)
            assert fx.rate("EUR", d, 0) == pytest.approx(25.0 / 20.0)

    def test_history_is_requested_only_for_dates_that_need_conversion(self):
        d1, d2 = date(2026, 1, 2), date(2026, 1, 3)
        txns = [
            make_txn("AAPL", "buy", 1, 100, currency="USD", date=d1),   # already USD
            make_txn("SAP", "buy", 1, 100, currency="EUR", date=d2),
        ]
        seen = {}

        def bulk(pairs):
            seen["pairs"] = set(pairs)
            return {}

        with patch.object(rp, "_live_fx_to_czk", _live({"USD": 20.0})), \
             patch.object(rp, "bulk_fetch_fx", bulk):
            rp._DisplayFx("USD", txns)
        assert seen["pairs"] == {("USD", d2)}


# --- fill-on-write -------------------------------------------------------------

def _rows():
    d = date(2026, 1, 2)
    return [
        {"ticker": "AAPL", "type": "buy", "shares": 1.0, "price": 10.0,
         "currency": "USD", "date": d, "fx_to_czk": None},
        {"ticker": "CEZ", "type": "buy", "shares": 1.0, "price": 10.0,
         "currency": "CZK", "date": d, "fx_to_czk": None},
        {"ticker": "SAP", "type": "buy", "shares": 1.0, "price": 10.0,
         "currency": "EUR", "date": d, "fx_to_czk": 24.9},
        {"ticker": "GBX", "type": "buy", "shares": 1.0, "price": 10.0,
         "currency": "GBp", "date": d},
    ]


def test_import_fills_only_rows_without_a_rate(default_portfolio):
    d = date(2026, 1, 2)
    with patch.object(rp, "bulk_fetch_fx", return_value={("USD", d): 22.0}) as bulk:
        prepared = rp._prepare_import_transactions(_rows(), default_portfolio)
    asked = set(bulk.call_args.args[0])
    assert ("USD", d) in asked and ("EUR", d) not in asked
    by_ticker = {t.ticker: t.fx_to_czk for t in prepared}
    assert by_ticker["AAPL"] == 22.0   # filled from the batch
    assert by_ticker["CEZ"] == 1.0     # CZK is always 1.0
    assert by_ticker["SAP"] == 24.9    # exact rate from the file is kept
    assert by_ticker["GBX"] is None    # no rate resolved -> stays None (read-time rule)


def test_import_leaves_none_when_no_rate_is_available(default_portfolio):
    with patch.object(rp, "bulk_fetch_fx", return_value={}):
        prepared = rp._prepare_import_transactions(_rows()[:1], default_portfolio)
    assert prepared[0].fx_to_czk is None


# --- manual trade settlement ---------------------------------------------------

def _manual(shares, price, currency="USD"):
    return TransactionCreate(
        ticker="aapl", type="buy", shares=shares, price=price,
        currency=currency, date=date(2026, 1, 2),
    )


@pytest.mark.parametrize("shares,price,fx,expected", [
    (3, 10.0, 22.0, 660.0),
    (3, 10.005, 22.0, round(3 * 10.005 * 22.0, 2)),
    (0.3333, 7.77, 21.987, round(0.3333 * 7.77 * 21.987, 2)),
])
def test_manual_trade_settles_rounded_to_cents_in_czk(
    db_session, default_portfolio, shares, price, fx, expected,
):
    with patch("routers.portfolio.market_data.get_info", return_value={}), \
         patch("routers.portfolio.fetch_fx_to_czk", return_value=fx):
        rp.create_transaction(_manual(shares, price), db=db_session, portfolio=default_portfolio)
    row = db_session.query(Transaction).one()
    assert row.fx_to_czk == fx
    assert row.cash_amount == expected
    assert row.cash_currency == "CZK"


def test_manual_trade_without_a_rate_leaves_settlement_unset(db_session, default_portfolio):
    with patch("routers.portfolio.market_data.get_info", return_value={}), \
         patch("routers.portfolio.fetch_fx_to_czk", return_value=None):
        rp.create_transaction(_manual(3, 10.0), db=db_session, portfolio=default_portfolio)
    row = db_session.query(Transaction).one()
    assert row.fx_to_czk is None
    assert row.cash_amount is None and row.cash_currency is None
