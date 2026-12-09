"""Characterization of the rounding of presented figures (plan W4 item 83).

Written BEFORE the inline `round(x, N)` calls in `jobs.py`, `routers/portfolio.py`,
`routers/market.py` and `routers/analytics.py` were routed through the named
helpers in `money.py`. The expected numbers are deliberately awkward (long
fractions, banker's-rounding ties) so any change of rule or of the number of
places would show up. Each section pins one module's behaviour.
"""
from __future__ import annotations

from datetime import date
from unittest.mock import patch

import pandas as pd


# --- jobs.py -------------------------------------------------------------------

class _FakeTicker:
    def __init__(self, info, dividends):
        self.info = info
        self.dividends = dividends
        self.calendar = None


def _dividend_history(values):
    idx = pd.to_datetime(["2025-01-10", "2025-04-10", "2025-07-10", "2025-10-10"][-len(values):])
    return pd.Series(values, index=idx)


class TestJobsDividendInfoRounding:
    def test_amount_per_share_is_rounded_to_four_places(self):
        import jobs
        fake = _FakeTicker({"dividendYield": 1.23456, "dividendRate": 2.34567},
                           _dividend_history([0.123456789, 0.234565, 0.34567891, 0.456789012]))
        with patch.object(jobs.yf, "Ticker", return_value=fake):
            out = jobs._next_dividend_info("AAPL")
        assert out["amount_per_share"] == 0.4568
        assert out["trailing_yield_pct"] == 1.23
        assert out["frequency"] == "quarterly"

    def test_fallback_amount_from_rate_when_history_is_empty(self):
        import jobs
        fake = _FakeTicker({"dividendYield": 0.5, "dividendRate": 2.34567},
                           pd.Series([], dtype=float, index=pd.to_datetime([])))
        with patch.object(jobs.yf, "Ticker", return_value=fake):
            out = jobs._next_dividend_info("AAPL")
        # dividendRate itself is first rounded to cents (2.35), then used unchanged
        assert out["amount_per_share"] == 2.35
        assert out["frequency"] == "unknown"

    def test_single_payment_history_infers_frequency_from_rate(self):
        import jobs
        fake = _FakeTicker({"dividendYield": 0.5, "dividendRate": 2.34567},
                           _dividend_history([0.5]))
        with patch.object(jobs.yf, "Ticker", return_value=fake):
            out = jobs._next_dividend_info("AAPL")
        assert out["frequency"] == "quarterly"
        assert out["amount_per_share"] == 0.5


class TestJobsUpcomingEstimate:
    def test_est_payment_is_rounded_to_cents(self, db_session, default_portfolio):
        import jobs
        from tests.helpers import TEST_WORKSPACE_ID, make_txn
        db_session.add(make_txn("AAPL", "buy", 7, 100.0, date=date(2024, 1, 15),
                                portfolio_id=default_portfolio.id))
        db_session.commit()
        info = {"ticker": "AAPL", "ex_date": "2026-07-14", "amount_per_share": 0.123456, "frequency": "quarterly"}
        with patch("jobs._next_dividend_info", lambda t: info):
            upcoming = jobs._upcoming_dividends(db_session, TEST_WORKSPACE_ID,
                                                default_portfolio.id, date(2026, 7, 12), 3)
        assert upcoming[0]["est_payment"] == 0.86
        assert upcoming[0]["amount_per_share"] == 0.123456


# --- routers/portfolio.py ------------------------------------------------------

from datetime import datetime, timedelta  # noqa: E402

import pytest  # noqa: E402

from routers import portfolio as rp  # noqa: E402
from tests.helpers import make_txn  # noqa: E402

_PORTFOLIO_PRICES = {"AAPL": 150.123456, "MSFT": 411.11175}


class _Stubs:
    """Offline quotes and a fixed, awkward live FX rate."""

    def __enter__(self):
        self._p = (
            patch("market_data.get_infos", return_value={}),
            patch("routers.portfolio._fetch_price_and_info",
                  side_effect=lambda t: (_PORTFOLIO_PRICES.get(t, 100.0), t, "USD")),
            patch("routers.portfolio._live_fx_to_czk", return_value=21.3456789),
            patch("routers.portfolio._two_day_closes", return_value={}),
        )
        for p in self._p:
            p.start()

    def __exit__(self, *exc):
        for p in self._p:
            p.stop()


def _seed_awkward_ledger(db, pid):
    db.add_all([
        make_txn("AAPL", "buy", 3, 101.33335, fx_to_czk=22.2222, portfolio_id=pid, date=date(2024, 1, 2)),
        make_txn("AAPL", "buy", 4.123456789, 99.98765, fx_to_czk=22.5, portfolio_id=pid, date=date(2024, 2, 3)),
        make_txn("MSFT", "buy", 2, 300.555, fx_to_czk=22.0, portfolio_id=pid, date=date(2024, 1, 5)),
        make_txn("MSFT", "sell", 2, 310.44495, fx_to_czk=23.0, portfolio_id=pid, date=date(2024, 3, 5)),
    ])
    div = make_txn("AAPL", "dividend", 7, 0.2345678, fx_to_czk=22.4, portfolio_id=pid, date=date(2024, 5, 5))
    div.cash_amount = 1.2345678
    div.cash_currency = "USD"
    db.add(div)
    db.commit()


_HOLDING_KEYS = ("shares", "avg_cost", "current_price", "market_value", "cost_basis", "pnl",
                 "pnl_percent", "weight", "dividends", "live_price", "pnl_if_held",
                 "pnl_if_held_pct", "pnl_if_held_delta")


# Pinned from the inline `round(...)` implementation, before the refactor.
HOLDINGS_EXPECTED = {
    "AAPL": {"shares": 7.1235, "avg_cost": 100.55, "current_price": 150.12, "market_value": 1069.4,
             "cost_basis": 716.29, "pnl": 353.1, "pnl_percent": 49.3, "weight": 100.0, "dividends": 1.23},
    "MSFT": {"shares": 0, "avg_cost": 300.56, "current_price": 310.44, "market_value": 0,
             "cost_basis": 601.11, "pnl": 19.78, "pnl_percent": 3.29, "weight": 0.0, "dividends": 0.0,
             "live_price": 411.11, "pnl_if_held": 221.11, "pnl_if_held_pct": 36.78,
             "pnl_if_held_delta": 201.33},
}
SUMMARY_EXPECTED = {
    "total_value": 1069.4, "total_invested": 716.29, "total_pnl": 374.12, "total_pnl_percent": 28.4,
    "day_change": None, "day_change_percent": None, "total_dividends": 1.23, "cash": 0.0,
    "accrued_interest": 0.0, "net_worth": 1069.4, "cash_as_of": None, "cash_updated_at": None,
    "prices_as_of": None, "price_delay_minutes": None,
}
DAY_CHANGE_EXPECTED = (9.59, 0.9)
DIVIDEND_ROW_EXPECTED = {"shares": 7.12345679, "dividend_rate": 2.3457, "dividend_yield": 1.56,
                         "annual_income": 16.71}
PERFORMANCE_EXPECTED = [
    (1000.55, 1000.55, 0.0, 0.0), (1009.89, 1000.55, 9.34, 0.93), (998.83, 1000.55, -1.73, -0.17),
    (1023.03, 1000.55, 22.47, 2.25), (1027.7, 1000.55, 27.14, 2.71),
]
MOVERS_EXPECTED = {"current_price": 150.12, "change_pct": 0.9, "period_pnl": 9.82,
                   "period_pnl_czk": 209.69, "period_pnl_display": 9.82}
INSIDER_EXPECTED = [(333.33, -549.62, -54.96), (14.29, 950.83, 950.55)]


class TestPortfolioHoldingsRounding:
    def test_holdings_open_and_closed_rows(self, db_session, default_portfolio, pid):
        _seed_awkward_ledger(db_session, pid)
        with _Stubs():
            rows = rp.get_holdings(include_closed=True, currency="USD",
                                   db=db_session, portfolio=default_portfolio)
        got = {r["ticker"]: {k: r[k] for k in _HOLDING_KEYS if k in r} for r in rows}
        assert got == HOLDINGS_EXPECTED

    def test_summary_totals(self, db_session, default_portfolio, pid):
        _seed_awkward_ledger(db_session, pid)
        with _Stubs():
            s = rp.get_summary(currency="USD", db=db_session, portfolio=default_portfolio)
        got = {k: v for k, v in s.items() if isinstance(v, (int, float)) or v is None}
        got.pop("holdings_count", None)
        assert got == SUMMARY_EXPECTED

    def test_summary_day_change(self, db_session, default_portfolio, pid):
        _seed_awkward_ledger(db_session, pid)
        with _Stubs(), patch("routers.portfolio._two_day_closes",
                             return_value={"AAPL": (148.77775, 150.123456)}):
            s = rp.get_summary(currency="USD", db=db_session, portfolio=default_portfolio)
        assert (s["day_change"], s["day_change_percent"]) == DAY_CHANGE_EXPECTED


class TestDividendRowRounding:
    def test_rate_yield_and_income(self):
        out = rp._normalize_dividend_row(
            ticker="AAPL", name="Apple", shares=7.123456789, currency="USD",
            dividend_rate=2.34567891, provider_yield=1.56456, price=150.123456,
            ex_date="2026-08-20", pay_date="2026-09-10", as_of="2026-09-13T10:30:00Z",
        )
        got = {k: out[k] for k in ("shares", "dividend_rate", "dividend_yield", "annual_income")}
        assert got == DIVIDEND_ROW_EXPECTED


class TestDividendForecastRounding:
    def test_paid_and_estimated_amounts_are_cents(self, db_session, default_portfolio, pid, monkeypatch):
        today = datetime.now().date()
        db_session.add(make_txn("QRT", "buy", 7.3, 100, portfolio_id=pid))
        for when, cash in ((today, 8.12345), (today.replace(day=1) - timedelta(days=400), 4.00555)):
            d = make_txn("QRT", "dividend", 7, 1.0, portfolio_id=pid, date=when)
            d.cash_amount, d.cash_currency = cash, "USD"
            db_session.add(d)
        db_session.commit()
        offsets = [-308, -217, -126, -35]
        history = pd.Series(
            [0.2012345, 0.3012345, 0.4012345, 0.5012345],
            index=pd.DatetimeIndex([pd.Timestamp(today + timedelta(days=d)) for d in offsets]),
        )
        infos = {"QRT": {"shortName": "Quarterly Corp", "currency": "USD"}}
        monkeypatch.setattr(rp.market_data, "get_infos", lambda _: infos)
        monkeypatch.setattr(rp.market_data, "get_info", lambda t: infos[t])
        monkeypatch.setattr(rp.market_data, "ticker_attrs",
                            lambda symbols, attr: {s: history for s in symbols})
        monkeypatch.setattr(rp, "_live_to_usd", lambda _: 1.0123457)

        out = rp.get_dividend_forecast(db=db_session, portfolio=default_portfolio)

        assert out["total_paid"] == 8.22
        assert out["total_paid_all_time"] == 12.28
        month = out["months"][today.month - 1]
        assert month["paid"] == 8.22
        assert [e["amount"] for e in month["entries"] if e["status"] == "paid"] == [8.22]
        # every presented sum is already whole cents
        for m in out["months"]:
            assert m["paid"] == round(m["paid"], 2) and m["estimated"] == round(m["estimated"], 2)
            for e in m["entries"]:
                assert e["amount"] == round(e["amount"], 2)
        assert out["total_estimated"] == round(sum(m["estimated"] for m in out["months"]), 2)
        assert out["total_paid"] == round(sum(m["paid"] for m in out["months"]), 2)


class TestPerformanceRounding:
    def test_value_invested_pnl_rows(self, db_session, default_portfolio, pid):
        first = date.today() - timedelta(days=4)
        db_session.add_all([
            make_txn(ticker=None, type="deposit", shares=0, price=0, amount=1000.555,
                     currency="USD", date=first, portfolio_id=pid),
            make_txn("AAPL", "buy", 7, 100.123, currency="USD", cash_amount=700.861,
                     cash_currency="USD", date=first, portfolio_id=pid),
        ])
        db_session.commit()
        idx = pd.date_range(first, date.today(), freq="D")
        panel = pd.DataFrame({"Close": [100.123, 101.4567, 99.87654, 103.33333, 104.00049]}, index=idx)
        with patch("routers.analytics.yf.download", return_value=panel), \
             patch("routers.analytics.market_data.get_infos", return_value={"AAPL": {"currency": "USD"}}):
            rows = rp.get_performance(currency="USD", period="all",
                                      db=db_session, portfolio=default_portfolio)
        assert [(r["value"], r["invested"], r["pnl"], r["pnl_pct"]) for r in rows] == PERFORMANCE_EXPECTED


class TestMoversRounding:
    def test_period_pnl_and_prices(self, db_session, default_portfolio, pid):
        db_session.add(make_txn("AAPL", "buy", 7.3, 100, portfolio_id=pid))
        db_session.commit()
        with _Stubs(), patch("routers.portfolio._two_day_closes",
                             return_value={"AAPL": (148.77775, 150.123456)}):
            out = rp.get_movers(period="1d", currency="EUR", db=db_session, portfolio=default_portfolio)
        row = (out["gainers"] + out["losers"])[0]
        got = {k: row[k] for k in ("current_price", "change_pct", "period_pnl",
                                   "period_pnl_czk", "period_pnl_display")}
        assert got == MOVERS_EXPECTED


class TestInsiderBuysRounding:
    def test_buy_price_and_pnl(self, db_session, default_portfolio, pid):
        db_session.add(make_txn("AAPL", "buy", 7, 100, portfolio_id=pid))
        db_session.commit()
        rp._insider_buys_cache.clear()
        recent = (datetime.now() - timedelta(days=10)).strftime("%Y-%m-%d")
        filings = [{"insider": "A. Person", "position": "CEO", "side": "buy",
                    "shares": 3.0, "value": 1000.0, "date": recent},
                   {"insider": "B. Person", "position": "CFO", "side": "buy",
                    "shares": 7.0, "value": 100.00499, "date": recent}]
        with patch("market_data.get_infos", return_value={"AAPL": {"currentPrice": 150.123456, "currency": "USD"}}), \
             patch("market_data.ticker_attrs", return_value={"AAPL": None}), \
             patch("routers.market._build_insider_transactions", return_value=filings):
            out = rp.get_insider_buys(db=db_session, portfolio=default_portfolio)
        assert [(r["buy_price"], r["pnl"], r["pnl_pct"]) for r in out] == INSIDER_EXPECTED
