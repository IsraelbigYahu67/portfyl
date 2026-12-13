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
    "prices_as_of": None, "price_delay_minutes": None, "prices_fetched_at": None,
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


# --- routers/analytics.py ------------------------------------------------------

import pandas as pd  # noqa: E402,F811  (already imported above; kept for section locality)

from routers import analytics as ra  # noqa: E402


class _FrozenToday(date):
    @classmethod
    def today(cls):
        return date(2024, 2, 1)


_CZECH_2024 = {
    "tax_year": 2024, "gross_proceeds_czk": 18564.35, "value_test_threshold_czk": 100000,
    "value_test_passed": True, "time_test_exempt_gain_czk": 1443.85, "time_test_cap_active": True,
    "time_test_cap_czk": 40000000, "time_test_cap_excess_czk": 0.0,
    "taxable_gain_czk_pre_cap": 3190.59, "exempt_total_czk": 4634.45, "taxable_total_czk": 0.0,
    "incomplete_fx": False, "trades": 3,
}
TAX_REPORT_EXPECTED = {
    "summary": {
        "total_realized": 180.51, "short_term_gains": 118.78, "long_term_gains": 61.73,
        "short_term_count": 2, "long_term_count": 1, "total_trades": 3, "total_dividends": 2.28,
        "total_realized_czk": 4634.45, "short_term_gains_czk": 3190.59, "long_term_gains_czk": 1443.85,
        "total_dividends_czk": 51.28, "fx_complete": True,
    },
    "dividend_income": [{"ticker": "MSFT", "amount": 2.28, "amount_czk": 51.28}],
    "czech_tax": [_CZECH_2024],
}
CZECH_TAX_EXPECTED = [
    {"tax_year": 2023, "gross_proceeds_czk": 50000.12, "value_test_threshold_czk": 100000,
     "value_test_passed": True, "time_test_exempt_gain_czk": 1234.57, "time_test_cap_active": False,
     "time_test_cap_czk": None, "time_test_cap_excess_czk": 0.0, "taxable_gain_czk_pre_cap": 0,
     "exempt_total_czk": 1234.57, "taxable_total_czk": 0.0, "incomplete_fx": False, "trades": 1},
    {"tax_year": 2024, "gross_proceeds_czk": 50001235.25, "value_test_threshold_czk": 100000,
     "value_test_passed": False, "time_test_exempt_gain_czk": 41000001.43, "time_test_cap_active": True,
     "time_test_cap_czk": 40000000, "time_test_cap_excess_czk": 1000001.43,
     "taxable_gain_czk_pre_cap": 345.68, "exempt_total_czk": 40000000.0, "taxable_total_czk": 1000347.11,
     "incomplete_fx": False, "trades": 3},
]
LIFETIME_EXPECTED = {
    "currency": "USD", "current_value": 1234.57, "total_invested": 647.86, "cum_buys_cost": 1046.54,
    "realized_pnl": 45.76, "dividends": 8.12, "unrealized_pnl": 586.71, "net_profit": 640.59,
    "simple_roi": 61.21, "xirr": 93154.93,
}
LIFETIME_SCOPE_EXPECTED = {
    "currency": "USD", "current_value": 1345.68, "total_invested": 748.97, "cum_buys_cost": 1147.65,
    "realized_pnl": 45.76, "dividends": 8.12, "unrealized_pnl": 596.71, "net_profit": 650.59,
    "simple_roi": 56.69, "xirr": 58130.85,
}
WEIGHTED_EXPECTED = [
    {"name": "A", "value": 30.12, "weight": 70.57, "profit": 5.56},
    {"name": "B", "value": 10.56, "weight": 24.73, "profit": -1.0},
    {"name": "Cash", "value": 2.0, "weight": 4.7, "profit": None},
]
SECTOR_HOLDINGS_EXPECTED = {
    "currency": "CZK",
    "sectors": [{"name": "Technology", "value": 1314.9, "weight": 87.61, "profit": 584.0},
                {"name": "Software", "value": 185.96, "weight": 12.39, "profit": 19.3}],
    "countries": [{"name": "United States", "value": 1314.9, "weight": 87.61, "profit": 584.0},
                  {"name": "Germany", "value": 185.96, "weight": 12.39, "profit": 19.3}],
    "asset_types": [{"name": "Stocks", "value": 1500.86, "weight": 100.0, "profit": 603.3}],
    "currencies": [{"name": "USD", "value": 1500.86, "weight": 100.0, "profit": 603.3}],
    "total_value": 1500.86,
}
SECTOR_CASH_EXPECTED = {
    "currency": "USD",
    "sectors": [{"name": "Cash", "value": 2000.56, "weight": 100.0, "profit": None}],
    "countries": [],
    "asset_types": [{"name": "Cash", "value": 2000.56, "weight": 100.0, "profit": None}],
    "currencies": [{"name": "USD", "value": 2000.56, "weight": 100.0, "profit": None}],
    "total_value": 0.0,
}


class TestTaxReportRounding:
    def test_summary_dividends_and_gains(self, db_session, default_portfolio, pid):
        d1 = make_txn("MSFT", "dividend", 5, 0.3333333, fx_to_czk=22.4, portfolio_id=pid,
                      date=date(2024, 5, 5))
        d1.cash_amount, d1.cash_currency = 1.6666665, "USD"
        d2 = make_txn("MSFT", "dividend", 5, 0.1234567, fx_to_czk=22.6, portfolio_id=pid,
                      date=date(2024, 8, 5))
        d2.cash_amount, d2.cash_currency = 0.6172835, "USD"
        db_session.add_all([
            make_txn("AAPL", "buy", 3, 101.33335, fx_to_czk=22.2222, portfolio_id=pid, date=date(2024, 1, 2)),
            make_txn("AAPL", "buy", 4.5, 99.98765, fx_to_czk=22.5, portfolio_id=pid, date=date(2024, 2, 3)),
            make_txn("AAPL", "sell", 6, 120.45678, fx_to_czk=23.1, portfolio_id=pid, date=date(2024, 6, 3)),
            make_txn("NVDA", "buy", 2, 10.123456, fx_to_czk=21.0, portfolio_id=pid, date=date(2019, 1, 2)),
            make_txn("NVDA", "sell", 2, 40.987654, fx_to_czk=22.8, portfolio_id=pid, date=date(2024, 7, 2)),
            d1, d2,
        ])
        db_session.commit()
        r = ra.tax_report(year=None, db=db_session, portfolio=default_portfolio)
        got = {
            "summary": r["summary"],
            "dividend_income": r["dividend_income"],
            "czech_tax": r["czech_tax"],
        }
        assert got == TAX_REPORT_EXPECTED


class TestCzechTaxRounding:
    def test_cents_after_cap_split(self):
        def gain(sell_date, proceeds, gain_, exempt):
            return {"sell_date": sell_date, "proceeds_czk": proceeds, "gain_czk": gain_,
                    "cz_exempt_time_test": exempt}

        gains = [
            gain("2024-03-01", 30_000_000.123456, 29_000_000.987654, True),
            gain("2024-04-01", 20_000_000.555555, 12_000_000.444444, True),
            gain("2024-05-01", 1_234.567891, 345.678912, False),
            gain("2023-05-01", 50_000.123456, 1_234.5678, True),
        ]
        assert ra._compute_czech_tax_by_year(gains) == CZECH_TAX_EXPECTED


class TestLifetimeRounding:
    def _txns(self, pid):
        div = make_txn("AAPL", "dividend", 10, 1.0, currency="USD", date=date(2024, 1, 20), portfolio_id=pid)
        div.cash_amount, div.cash_currency = 8.123456, "USD"
        return [
            make_txn("AAPL", "buy", 7, 100.123456, currency="USD", date=date(2024, 1, 2), portfolio_id=pid),
            make_txn("AAPL", "buy", 3.5, 98.7654321, currency="USD", date=date(2024, 1, 10), portfolio_id=pid),
            make_txn("AAPL", "sell", 4, 111.11115, currency="USD", date=date(2024, 1, 25), portfolio_id=pid),
            div,
        ]

    def test_single_portfolio(self, pid):
        with patch("routers.analytics.date", _FrozenToday):
            out = ra._lifetime_money_weighted(self._txns(pid), pd.Series([1234.5678]))
        assert out == LIFETIME_EXPECTED

    def test_several_portfolios_are_summed_and_rounded(self, pid):
        mine = self._txns(pid)
        other = [make_txn("AAPL", "buy", 2, 50.55555, currency="USD", date=date(2024, 1, 3), portfolio_id=pid + 1)]
        with patch("routers.analytics.date", _FrozenToday), \
             patch("routers.analytics._build_value_cashflow_series",
                   side_effect=lambda rows, start: (
                       pd.Series([1234.5678 if rows[0].portfolio_id == pid else 111.11115]), None, None)):
            out = ra._lifetime_money_weighted_scope(mine + other, pd.Series([1.0]), date(2024, 1, 1))
        assert out == LIFETIME_SCOPE_EXPECTED


class TestAllocationRounding:
    def test_weighted_rows(self):
        out = ra._weighted({"A": 30.123456, "B": 10.555555, "Cash": 2.005}, {"A": 5.55555, "B": -1.005})
        assert out == WEIGHTED_EXPECTED

    def test_cash_only_sector_breakdown(self, db_session, default_portfolio):
        from routers.cash import CashCreate, create_cash
        from tenancy import PortfolioScope
        with patch("routers.cash.fetch_fx_to_czk", return_value=23.0):
            create_cash(CashCreate(type="deposit", amount=2000.555, currency="USD", date=date(2024, 1, 1)),
                        db_session, default_portfolio)
        scope = PortfolioScope((default_portfolio,), default_portfolio.workspace_id, False)
        out = ra.sector_breakdown(currency="USD", db=db_session, scope=scope)
        assert out == SECTOR_CASH_EXPECTED

    def test_holdings_sector_breakdown(self, db_session, default_portfolio, pid):
        db_session.add_all([
            make_txn("AAPL", "buy", 7.3, 100.123, date=date(2024, 1, 1), portfolio_id=pid, fx_to_czk=1),
            make_txn("SAP", "buy", 3, 55.5555, date=date(2024, 1, 1), portfolio_id=pid, fx_to_czk=1),
        ])
        db_session.commit()
        tech = {"currency": "USD", "quoteType": "EQUITY"}
        with patch("market_data.get_infos", return_value={
            "AAPL": {**tech, "sector": "Technology", "country": "United States", "currentPrice": 180.123456},
            "SAP": {**tech, "sector": "Software", "country": "Germany", "currentPrice": 61.987654},
        }), patch("routers.portfolio._live_fx_to_czk", return_value=1.0):
            from tenancy import PortfolioScope
            scope = PortfolioScope((default_portfolio,), default_portfolio.workspace_id, False)
            out = ra.sector_breakdown(currency="CZK", db=db_session, scope=scope)
        assert out == SECTOR_HOLDINGS_EXPECTED


# --- routers/market.py ---------------------------------------------------------

import routers.market as rm  # noqa: E402

VALUATION_EXPECTED = {
    "methods": [
        {"method": "P/E 2026 (current multiple)", "fair_value": 117.97, "upside": -4.44,
         "inputs": {"eps": 5.56, "eps_basis": "FY2026E", "multiple": 21.23, "multiple_source": "current"}},
        {"method": "P/E 2027 (current multiple)", "fair_value": 141.56, "upside": 14.67,
         "inputs": {"eps": 6.67, "eps_basis": "FY2027E", "multiple": 21.23, "multiple_source": "current"}},
        {"method": "P/E 2026 (sector median)", "fair_value": 105.49, "upside": -14.56,
         "inputs": {"eps": 5.56, "eps_basis": "FY2026E", "multiple": 18.99,
                    "multiple_source": "sector median"}},
        {"method": "P/E 2027 (sector median)", "fair_value": 126.58, "upside": 2.53,
         "inputs": {"eps": 6.67, "eps_basis": "FY2027E", "multiple": 18.99,
                    "multiple_source": "sector median"}},
        {"method": "EV/EBITDA (current multiple)", "fair_value": 3674.55, "upside": 2876.38,
         "inputs": {"ebitda": 345678901.23, "multiple": 13.37, "multiple_source": "current",
                    "net_debt": 86419753.14}},
        {"method": "EV/EBITDA (sector median)", "fair_value": 3041.12, "upside": 2363.31,
         "inputs": {"ebitda": 345678901.23, "multiple": 11.11, "multiple_source": "sector median",
                    "net_debt": 86419753.14}},
        {"method": "2-stage FCF DCF", "fair_value": 3483.03, "upside": 2721.25,
         "inputs": {"fcf0": 222222222.22, "growth_pct": 7.78, "terminal_growth_pct": 2.5, "wacc_pct": 9.0,
                    "years": 5, "net_debt": 86419753.14, "growth_source": "FCF CAGR"}},
    ],
    "sensitivity": {
        "wacc_pct": [6.0, 7.5, 9.0, 10.5, 12.0],
        "terminal_growth_pct": [1.0, 2.0, 2.5, 3.0, 4.0],
        "grid": [
            [4827.62, 5864.35, 6604.87, 7592.23, 11048.0],
            [3670.25, 4218.54, 4574.93, 5010.51, 6255.04],
            [2948.09, 3279.24, 3483.03, 3720.78, 4338.92],
            [2454.92, 2672.36, 2801.46, 2947.77, 3307.93],
            [2097.01, 2248.25, 2335.8, 2433.09, 2664.14],
        ],
        "growth_pct": 7.78, "years": 5, "base_wacc_pct": 9.0, "base_terminal_pct": 2.5,
    },
    "price": 123.456789,
}
QUOTE_EXPECTED = (123.46, -1.23, 2.35)
HISTORY_EXPECTED = [100.12, 101.88, 100.0]


class TestMarketValuationRounding:
    def test_methods_and_sensitivity(self):
        info = {"currentPrice": 123.456789, "sharesOutstanding": 1_234_567.0, "totalDebt": 98_765_432.1234,
                "totalCash": 12_345_678.9876, "ebitda": 345_678_901.23456, "forwardEps": 4.56789,
                "trailingEps": 3.21098}
        financials = {"fcf": {"values": [111_111_111.111, 222_222_222.2225], "cagr": 7.777777}}
        ratios = {"pe": 21.23456, "ev_ebitda": 13.37337}
        sector_avg = {"pe": 18.98765, "ev_ebitda": 11.11115}
        fwd = [{"avg": 5.55555, "year": 2026}, {"avg": 6.66665, "year": 2027}]
        out = rm._build_valuation(info, financials, ratios, sector_avg, fwd)
        assert out == VALUATION_EXPECTED


class TestMarketQuoteRounding:
    def test_quote_price_and_change(self):
        class FakeTicker:
            info = {"currentPrice": 123.4567, "regularMarketChange": -1.2349,
                    "regularMarketChangePercent": 2.34567, "shortName": "Acme"}

        with patch.object(rm.yf, "Ticker", lambda _t: FakeTicker()):
            out = rm.get_quote.__wrapped__("acme")
        assert (out["price"], out["change"], out["change_percent"]) == QUOTE_EXPECTED

    def test_history_close(self):
        class FakeTicker:
            def history(self, period):
                return pd.DataFrame({"Close": [100.12345, 101.87654, 99.995]},
                                    index=pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03"]))

        with patch.object(rm.yf, "Ticker", lambda _t: FakeTicker()):
            out = rm.get_history.__wrapped__("acme")
        assert [p["close"] for p in out["data"]] == HISTORY_EXPECTED
