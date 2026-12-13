"""yfinance 1.x returns (Price, Ticker) MultiIndex columns even for a single
ticker. A one-ticker portfolio used to 500 on /portfolio/summary because the
code assumed flat columns for that case."""

from __future__ import annotations

from datetime import date

import pandas as pd

import routers.portfolio as portfolio_router
from tests.conftest import make_txn


def _multi(tickers, rows=((10.0, 11.0), (12.0, 13.0))):
    """MultiIndex frame like yfinance 1.x; one (open, close) pair per day."""
    idx = pd.to_datetime(["2026-12-10", "2026-12-11"])
    cols = pd.MultiIndex.from_product([["Close", "Volume"], tickers], names=["Price", "Ticker"])
    data = {}
    for i, t in enumerate(tickers):
        data[("Close", t)] = [rows[0][0] + i, rows[1][0] + i]
        data[("Volume", t)] = [1, 1]
    return pd.DataFrame(data, index=idx)[cols]


def _flat():
    idx = pd.to_datetime(["2026-12-10", "2026-12-11"])
    return pd.DataFrame({"Close": [10.0, 12.0], "Volume": [1, 1]}, index=idx)


def test_close_columns_single_ticker_multiindex():
    out = portfolio_router._close_columns(_multi(["AAPL"]), ["AAPL"])
    assert list(out.columns) == ["AAPL"]
    assert out["AAPL"].tolist() == [10.0, 12.0]


def test_close_columns_single_ticker_flat():
    out = portfolio_router._close_columns(_flat(), ["AAPL"])
    assert list(out.columns) == ["AAPL"]
    assert out["AAPL"].tolist() == [10.0, 12.0]


def test_close_columns_several_tickers_multiindex():
    out = portfolio_router._close_columns(_multi(["AAPL", "MSFT"]), ["AAPL", "MSFT"])
    assert list(out.columns) == ["AAPL", "MSFT"]
    assert out["MSFT"].tolist() == [11.0, 13.0]


def test_two_day_closes_single_ticker_multiindex(monkeypatch):
    monkeypatch.setattr(portfolio_router.market_data, "download", lambda *a, **k: _multi(["AAPL"]))
    assert portfolio_router._two_day_closes(["AAPL"]) == {"AAPL": (10.0, 12.0)}


def test_two_day_closes_never_raises_on_odd_frame(monkeypatch):
    # Duplicate ticker columns make closes[ticker] a DataFrame; float() of it
    # used to escape the docstring's "never raises" promise.
    idx = pd.to_datetime(["2026-12-10", "2026-12-11"])
    odd = pd.DataFrame([[1.0, 2.0], [3.0, 4.0]], index=idx,
                       columns=pd.MultiIndex.from_tuples([("Close", "AAPL"), ("Close", "AAPL")]))
    monkeypatch.setattr(portfolio_router.market_data, "download", lambda *a, **k: odd)
    assert portfolio_router._two_day_closes(["AAPL"]) == {}


def test_movers_single_ticker_multiindex(db_session, pid, default_portfolio, monkeypatch):
    db_session.add(make_txn("AAPL", "buy", 2, 100.0, date=date(2024, 1, 15), portfolio_id=pid))
    db_session.commit()
    monkeypatch.setattr(portfolio_router.market_data, "download", lambda *a, **k: _multi(["AAPL"]))
    monkeypatch.setattr(portfolio_router, "_fetch_price_and_info", lambda t: (12.0, t, "USD"))
    monkeypatch.setattr(portfolio_router, "_live_fx_to_czk", lambda c, cache: 20.0)

    out = portfolio_router.get_movers(period="1w", db=db_session, portfolio=default_portfolio)

    assert [m["ticker"] for m in out["gainers"]] == ["AAPL"]


def test_heatmap_single_ticker_multiindex(db_session, pid, default_portfolio, monkeypatch):
    db_session.add(make_txn("AAPL", "buy", 2, 100.0, date=date(2024, 1, 15), portfolio_id=pid))
    db_session.commit()
    monkeypatch.setattr(portfolio_router.market_data, "download", lambda *a, **k: _multi(["AAPL"]))

    out = portfolio_router.get_heatmap(period="1w", db=db_session, portfolio=default_portfolio)

    assert [h["ticker"] for h in out] == ["AAPL"]
    assert out[0]["change_pct"] == 20.0
