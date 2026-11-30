"""/portfolios/overview must answer in the display currency asked for.

It used to collapse every non-CZK request (EUR, GBP, PLN) to USD for the
sector/country/asset-type totals while the net worth came back in the asked
currency, and it labelled the whole answer "USD".
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from datetime import date
from unittest.mock import patch

import pytest

from routers.portfolios import portfolios_overview
from tests.helpers import make_txn

CZK_RATES = {"CZK": 1.0, "USD": 20.0, "EUR": 25.0, "GBP": 30.0, "PLN": 5.0}
INFO = {"AAPL": {"currentPrice": 100.0, "currency": "USD", "sector": "Technology",
                 "quoteType": "EQUITY", "country": "United States"}}


def _fake_live_fx_to_czk(currency, cache):
    return CZK_RATES[currency.upper()]


def _fake_live_to_usd(ccy):
    return CZK_RATES[ccy.upper()] / CZK_RATES["USD"]


def _fake_bulk_fetch_fx(pairs):
    return {(c, d): CZK_RATES[c] for c, d in pairs}


SUMMARY_CALLS = []


def _fake_summary(currency, db, portfolio):
    SUMMARY_CALLS.append(currency)
    return {"net_worth": 1.0, "day_change": 0.0}


def _run(db_session, request_context, currency):
    SUMMARY_CALLS.clear()
    with patch("routers.portfolio.get_summary", side_effect=_fake_summary), patch("market_data.get_infos", return_value=INFO), \
         patch("routers.portfolio._live_fx_to_czk", side_effect=_fake_live_fx_to_czk), \
         patch("routers.portfolio._live_to_usd", side_effect=_fake_live_to_usd), \
         patch("routers.portfolio.bulk_fetch_fx", side_effect=_fake_bulk_fetch_fx):
        return portfolios_overview(currency=currency, context=request_context, db=db_session)


@pytest.mark.parametrize(
    ("currency", "expected_value"),
    [("USD", 1000.0), ("CZK", 20000.0), ("EUR", 800.0), ("eur", 800.0), ("PLN", 4000.0)],
)
def test_overview_sectors_use_requested_currency(
    db_session, request_context, default_portfolio, currency, expected_value
):
    db_session.add(make_txn("AAPL", "buy", 10, 100.0, currency="USD", date=date(2024, 1, 2),
                            portfolio_id=default_portfolio.id, fx_to_czk=20.0))
    db_session.commit()

    result = _run(db_session, request_context, currency)

    assert result["currency"] == currency.upper()
    assert SUMMARY_CALLS == [currency.upper()]  # net worth uses the same currency
    assert result["sectors"][0]["value"] == pytest.approx(expected_value, abs=0.01)


def test_overview_unknown_currency_falls_back_to_usd(
    db_session, request_context, default_portfolio
):
    db_session.add(make_txn("AAPL", "buy", 10, 100.0, currency="USD", date=date(2024, 1, 2),
                            portfolio_id=default_portfolio.id, fx_to_czk=20.0))
    db_session.commit()

    result = _run(db_session, request_context, "not-a-currency")

    assert result["currency"] == "USD"
    assert result["sectors"][0]["value"] == pytest.approx(1000.0, abs=0.01)
