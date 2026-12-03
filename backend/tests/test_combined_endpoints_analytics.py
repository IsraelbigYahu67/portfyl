"""Combined portfolio view ("all portfolios") on the analytics read endpoints.

Covers `/analytics/sector-breakdown` (via `_allocation_totals`),
`/analytics/risk-metrics`, `/analytics/benchmarks` (+ `/comparison`) and
`/notes/all`. Each portfolio is computed on its own and the results are added;
writes (benchmark create/update/delete) keep refusing `portfolio_id=all`.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import routers.analytics as analytics
import routers.benchmarks as benchmarks
import routers.notes as notes
from database import get_db
from models import Benchmark, BrokerBalance, Portfolio, TradeNote
from tenancy import PortfolioScope, get_request_context
from tests.helpers import make_txn

# Fake "ccy -> CZK" rates; AAPL quotes at 100 USD, so 1 share = 2000 CZK.
CZK_RATES = {"CZK": 1.0, "USD": 20.0, "EUR": 25.0}
INFO = {"AAPL": {"currentPrice": 100.0, "currency": "USD", "sector": "Technology",
                 "quoteType": "EQUITY", "country": "United States"}}


def _scope(*portfolios) -> PortfolioScope:
    return PortfolioScope(tuple(portfolios), portfolios[0].workspace_id, len(portfolios) > 1)


@pytest.fixture
def two_portfolios(db_session, test_workspace):
    """P1 (default) and P2 in one workspace."""
    first = Portfolio(workspace_id=test_workspace.id, name="Trading 212", is_default=True,
                      created_at=datetime(2025, 1, 1, tzinfo=timezone.utc))
    second = Portfolio(workspace_id=test_workspace.id, name="IBKR", is_default=False,
                       created_at=datetime(2025, 1, 2, tzinfo=timezone.utc))
    db_session.add_all([first, second])
    db_session.commit()
    db_session.refresh(first)
    db_session.refresh(second)
    return first, second


def _buy(portfolio, shares, price=100.0, ticker="AAPL", on=date(2024, 1, 2), **kw):
    return make_txn(ticker, "buy", shares, price, currency="USD", date=on,
                    fx_to_czk=20.0, portfolio_id=portfolio.id, **kw)


def _fx_patches():
    return (
        patch("market_data.get_infos", return_value=INFO),
        patch("routers.portfolio._live_fx_to_czk", side_effect=lambda c, cache: CZK_RATES[c.upper()]),
        patch("routers.portfolio._live_to_usd", side_effect=lambda c: CZK_RATES[c.upper()] / 20.0),
        patch("routers.portfolio.bulk_fetch_fx",
              side_effect=lambda pairs: {(c, d): CZK_RATES[c] for c, d in pairs}),
    )


def _sector_breakdown(db, scope, currency="CZK"):
    a, b, c, d = _fx_patches()
    with a, b, c, d:
        return analytics.sector_breakdown(currency=currency, db=db, scope=scope)


# --- /sector-breakdown -------------------------------------------------------


def test_sector_breakdown_all_sums_values(db_session, two_portfolios):
    p1, p2 = two_portfolios
    db_session.add_all([_buy(p1, 10), _buy(p2, 30)])
    db_session.commit()

    single_1 = _sector_breakdown(db_session, _scope(p1))
    single_2 = _sector_breakdown(db_session, _scope(p2))
    combined = _sector_breakdown(db_session, _scope(p1, p2))

    assert single_1["total_value"] == pytest.approx(20_000)
    assert single_2["total_value"] == pytest.approx(60_000)
    assert combined["total_value"] == pytest.approx(single_1["total_value"] + single_2["total_value"])
    assert combined["sectors"][0]["name"] == "Technology"
    assert combined["sectors"][0]["value"] == pytest.approx(80_000)
    assert combined["sectors"][0]["weight"] == pytest.approx(100.0)


def test_sector_breakdown_all_sells_stay_in_their_portfolio(db_session, two_portfolios):
    """Owner example 2: realized profit comes from the selling portfolio's own
    average cost (150), never a blended one."""
    p1, p2 = two_portfolios
    db_session.add_all([
        _buy(p1, 10, 100.0, on=date(2024, 1, 2)),
        _buy(p1, 10, 200.0, on=date(2024, 2, 1)),
        _buy(p2, 10, 120.0, on=date(2024, 2, 1)),
        make_txn("AAPL", "sell", 10, 180.0, currency="USD", date=date(2024, 3, 1),
                 fx_to_czk=20.0, portfolio_id=p1.id),
    ])
    db_session.commit()

    combined = _sector_breakdown(db_session, _scope(p1, p2), currency="USD")

    # 20 shares left * 100 = 2000 value. Cost 10*150 + 10*120 = 2700 -> -700
    # unrealized, +300 realized (10 * (180 - 150)) -> -400 profit.
    assert combined["total_value"] == pytest.approx(2000)
    assert combined["sectors"][0]["profit"] == pytest.approx(-400)


def test_sector_breakdown_all_adds_each_portfolios_own_cash_rule(db_session, two_portfolios):
    """Ledger portfolio (deposit rows) + T212 snapshot portfolio + the cash
    folded into the currency dimension; a trades-only portfolio adds none."""
    p1, p2 = two_portfolios
    db_session.add_all([
        _buy(p1, 10),
        make_txn(None, "deposit", 0, 0, currency="CZK", date=date(2024, 1, 1),
                 fx_to_czk=1.0, portfolio_id=p1.id, amount=100_000.0),
        _buy(p2, 30),
        BrokerBalance(workspace_id=p2.workspace_id, portfolio_id=p2.id, broker="trading212",
                      base_currency="CZK", cash=500.0),
    ])
    db_session.commit()

    single_1 = _sector_breakdown(db_session, _scope(p1))
    single_2 = _sector_breakdown(db_session, _scope(p2))
    combined = _sector_breakdown(db_session, _scope(p1, p2))
    cash = next(r["value"] for r in combined["sectors"] if r["name"] == "Cash")
    ledger_cash = next(r["value"] for r in single_1["sectors"] if r["name"] == "Cash")
    broker_cash = next(r["value"] for r in single_2["sectors"] if r["name"] == "Cash")
    ccy = {r["name"]: r["value"] for r in combined["currencies"]}

    assert broker_cash == pytest.approx(500.0)       # the T212 snapshot, not the ledger
    assert ledger_cash > 0                           # deposit less the buy's cash
    assert cash == pytest.approx(ledger_cash + broker_cash)
    # Cash is folded into its own native currency, per portfolio, then added.
    assert ccy["CZK"] == pytest.approx(100_000.0 + 500.0)
    for name in ccy:
        parts = sum(r["value"] for single in (single_1, single_2)
                    for r in single["currencies"] if r["name"] == name)
        assert ccy[name] == pytest.approx(parts), name
    # Cash has no country, and the countries pie stays holdings-only.
    assert all(r["name"] != "Cash" for r in combined["countries"])


def test_sector_breakdown_single_scope_equals_bare_portfolio(db_session, two_portfolios):
    p1, p2 = two_portfolios
    db_session.add_all([
        _buy(p1, 10),
        make_txn(None, "deposit", 0, 0, currency="CZK", date=date(2024, 1, 1),
                 fx_to_czk=1.0, portfolio_id=p1.id, amount=1000.0),
        _buy(p2, 30),
    ])
    db_session.commit()
    a, b, c, d = _fx_patches()
    with a, b, c, d:
        via_scope = analytics._allocation_totals(db_session, _scope(p1), "CZK")
        via_bare = analytics._allocation_totals(db_session, p1, "CZK")

    assert via_scope == via_bare
    assert via_scope["total_value"] == pytest.approx(20_000)  # P2's shares are not in it


# --- /risk-metrics -----------------------------------------------------------


def _series(start_value=100_000.0, days=40):
    index = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days)
    values = [start_value + 100.0 * i + (50.0 if i % 2 else -50.0) for i in range(days)]
    return pd.Series(values, index=index), pd.Series(0.0, index=index), index


def test_risk_metrics_all_uses_combined_series(db_session, two_portfolios):
    p1, p2 = two_portfolios
    db_session.add_all([_buy(p1, 10), _buy(p2, 30)])
    db_session.commit()
    V, C, index = _series()
    seen = {}

    def fake_series(transactions, start_date, display_currency="USD"):
        seen["rows"] = list(transactions)
        return V, C, index

    with patch.object(analytics, "_build_scope_value_cashflow_series", side_effect=fake_series), \
         patch.object(analytics, "_benchmark_daily_returns", return_value=pd.Series(dtype=float)), \
         patch.object(analytics, "_lifetime_money_weighted_scope", return_value={"xirr": None}):
        result = analytics.risk_metrics(period="1y", benchmark_id=None, currency="USD",
                                        db=db_session, scope=_scope(p1, p2))

    assert {t.portfolio_id for t in seen["rows"]} == {p1.id, p2.id}
    assert result["trading_days"] > 1
    assert result["lifetime"] == {"xirr": None}


def test_risk_metrics_single_scope_only_loads_that_portfolio(db_session, two_portfolios):
    p1, p2 = two_portfolios
    db_session.add_all([_buy(p1, 10), _buy(p2, 30)])
    db_session.commit()
    V, C, index = _series()
    seen = {}

    def fake_series(transactions, start_date, display_currency="USD"):
        seen["rows"] = list(transactions)
        return V, C, index

    with patch.object(analytics, "_build_scope_value_cashflow_series", side_effect=fake_series), \
         patch.object(analytics, "_benchmark_daily_returns", return_value=pd.Series(dtype=float)), \
         patch.object(analytics, "_lifetime_money_weighted_scope", return_value={}):
        analytics.risk_metrics(period="1y", benchmark_id=None, currency="USD",
                               db=db_session, scope=_scope(p2))

    assert {t.portfolio_id for t in seen["rows"]} == {p2.id}


def _lifetime_rows(p1, p2):
    return [
        _buy(p1, 10, 100.0, on=date(2024, 1, 2)),
        _buy(p1, 10, 200.0, on=date(2024, 2, 1)),
        make_txn("AAPL", "sell", 10, 180.0, currency="USD", date=date(2024, 3, 1),
                 portfolio_id=p1.id),
        _buy(p2, 10, 120.0, on=date(2024, 2, 1)),
    ]


def test_lifetime_scope_keeps_sells_inside_their_portfolio(two_portfolios):
    """Owner example 2 for the lifetime numbers: realized +300 (T212's own
    average 150), 20 shares left, money added up across portfolios."""
    p1, p2 = two_portfolios
    rows = _lifetime_rows(p1, p2)
    nets = {p1.id: 2000.0, p2.id: 1500.0}

    def fake_series(transactions, start_date, display_currency="USD"):
        index = pd.bdate_range("2024-01-02", periods=3)
        net = nets[transactions[0].portfolio_id]
        return pd.Series([net] * 3, index=index), pd.Series(0.0, index=index), index

    with patch.object(analytics, "_build_value_cashflow_series", side_effect=fake_series), \
         patch.object(analytics, "_live_to_usd", return_value=1.0):
        out = analytics._lifetime_money_weighted_scope(rows, pd.Series([3500.0]), date(2024, 1, 1))

    assert out["realized_pnl"] == pytest.approx(300)
    assert out["total_invested"] == pytest.approx(2700)   # 10 * 150 + 10 * 120
    assert out["current_value"] == pytest.approx(3500)
    assert out["unrealized_pnl"] == pytest.approx(800)
    assert out["cum_buys_cost"] == pytest.approx(4200)
    assert out["net_profit"] == pytest.approx(1100)
    assert out["simple_roi"] == pytest.approx(1100 / 4200 * 100, abs=0.01)
    assert out["xirr"] is not None


def test_lifetime_scope_money_equals_the_sum_of_the_parts(two_portfolios):
    """A trades-only portfolio next to a cash-aware one: each keeps its own
    mode, so the combined money fields are exactly the parts added up."""
    p1, p2 = two_portfolios
    cash_aware = [
        make_txn(None, "deposit", 0, 0, currency="USD", date=date(2024, 1, 1),
                 portfolio_id=p1.id, amount=5000.0),
        _buy(p1, 10, 100.0, on=date(2024, 1, 2)),
    ]
    trades_only = [_buy(p2, 10, 120.0, on=date(2024, 2, 1))]
    nets = {p1.id: 5200.0, p2.id: 1500.0}

    def fake_series(transactions, start_date, display_currency="USD"):
        index = pd.bdate_range("2024-01-02", periods=3)
        net = nets[transactions[0].portfolio_id]
        return pd.Series([net] * 3, index=index), pd.Series(0.0, index=index), index

    with patch.object(analytics, "_build_value_cashflow_series", side_effect=fake_series), \
         patch.object(analytics, "_live_to_usd", return_value=1.0):
        parts = [
            analytics._lifetime_money_weighted(cash_aware, fake_series(cash_aware, None)[0]),
            analytics._lifetime_money_weighted(trades_only, fake_series(trades_only, None)[0]),
        ]
        combined = analytics._lifetime_money_weighted_scope(
            cash_aware + trades_only, pd.Series([6700.0]), date(2024, 1, 1)
        )

    for key in ("current_value", "total_invested", "cum_buys_cost", "realized_pnl",
                "dividends", "unrealized_pnl", "net_profit"):
        assert combined[key] == pytest.approx(sum(p[key] for p in parts), abs=0.01), key


def test_lifetime_scope_with_one_portfolio_is_the_plain_function(two_portfolios):
    p1, _p2 = two_portfolios
    rows = [_buy(p1, 10, 100.0)]
    V = pd.Series([1200.0])
    with patch.object(analytics, "_live_to_usd", return_value=1.0):
        assert (analytics._lifetime_money_weighted_scope(rows, V, date(2024, 1, 1))
                == analytics._lifetime_money_weighted(rows, V))


# --- /benchmarks -------------------------------------------------------------


def _user_benchmark(portfolio, name, default=False):
    return Benchmark(workspace_id=portfolio.workspace_id, portfolio_id=portfolio.id,
                     name=name, kind="ticker", ticker="QQQ", is_default=default, is_preset=False)


def test_benchmarks_all_uses_default_portfolio_catalog(db_session, two_portfolios):
    p1, p2 = two_portfolios
    db_session.add_all([
        Benchmark(name="S&P 500", kind="ticker", ticker="^GSPC", is_preset=True),
        _user_benchmark(p1, "Mine on default", default=True),
        _user_benchmark(p2, "Mine on the other"),
    ])
    db_session.commit()

    combined = benchmarks.list_benchmarks(db=db_session, scope=_scope(p1, p2))
    default_only = benchmarks.list_benchmarks(db=db_session, scope=_scope(p1))
    other_only = benchmarks.list_benchmarks(db=db_session, scope=_scope(p2))

    assert combined == default_only
    assert [b["name"] for b in combined] == ["S&P 500", "Mine on default"]
    assert [b["name"] for b in other_only] == ["S&P 500", "Mine on the other"]


def test_benchmark_comparison_all_uses_combined_series(db_session, two_portfolios):
    p1, p2 = two_portfolios
    db_session.add_all([_buy(p1, 10), _buy(p2, 30)])
    db_session.commit()
    V, C, index = _series()
    seen = {}

    def fake_series(transactions, start_date, display_currency="USD"):
        seen["rows"] = list(transactions)
        return V, C, index

    bench_returns = pd.Series([0.001 if i % 2 else -0.0005 for i in range(len(index))], index=index)
    with patch.object(benchmarks, "_build_scope_value_cashflow_series", side_effect=fake_series), \
         patch.object(benchmarks, "_benchmark_daily_returns", return_value=bench_returns):
        out = benchmarks.benchmark_comparison(period="1y", benchmark_id=None, currency="USD",
                                              db=db_session, scope=_scope(p1, p2))

    assert {t.portfolio_id for t in seen["rows"]} == {p1.id, p2.id}
    assert out["series"]
    assert out["metrics"]["portfolio_return"] is not None


# --- HTTP: GET accepts `all`, writes refuse it ------------------------------


@pytest.fixture
def http(db_session, request_context, two_portfolios):
    import main

    main.app.dependency_overrides[get_db] = lambda: db_session
    main.app.dependency_overrides[get_request_context] = lambda: request_context
    try:
        yield TestClient(main.app, raise_server_exceptions=False)
    finally:
        main.app.dependency_overrides.pop(get_db, None)
        main.app.dependency_overrides.pop(get_request_context, None)


def test_benchmark_create_rejects_all(http):
    response = http.post("/api/analytics/benchmarks", params={"portfolio_id": "all"},
                         json={"name": "X", "kind": "ticker", "ticker": "QQQ"})

    assert response.status_code == 400
    assert response.json() == {"code": "combined_view_unsupported"}


@pytest.mark.parametrize("method", ["PATCH", "DELETE"])
def test_benchmark_update_and_delete_reject_all(http, method):
    response = http.request(method, "/api/analytics/benchmarks/" + "0" * 8 + "-0000-4000-8000-" + "0" * 12,
                            params={"portfolio_id": "all"}, json={"name": "X"})

    assert response.status_code == 400
    assert response.json() == {"code": "combined_view_unsupported"}


def test_read_endpoints_accept_all_over_http(http, db_session, two_portfolios):
    db_session.add(Benchmark(name="S&P 500", kind="ticker", ticker="^GSPC", is_preset=True))
    db_session.commit()

    catalog = http.get("/api/analytics/benchmarks", params={"portfolio_id": "all"})
    all_notes = http.get("/api/notes/all", params={"portfolio_id": "all"})
    breakdown = http.get("/api/analytics/sector-breakdown", params={"portfolio_id": "all"})

    assert catalog.status_code == 200, catalog.text
    assert all_notes.status_code == 200, all_notes.text
    assert all_notes.json() == []
    assert breakdown.status_code == 200, breakdown.text


# --- /notes/all --------------------------------------------------------------


def test_notes_all_scope(db_session, two_portfolios):
    p1, p2 = two_portfolios
    t1 = _buy(p1, 10)
    t2 = _buy(p2, 30)
    db_session.add_all([t1, t2])
    db_session.commit()
    db_session.add_all([
        TradeNote(workspace_id=p1.workspace_id, transaction_id=t1.id, content="first"),
        TradeNote(workspace_id=p2.workspace_id, transaction_id=t2.id, content="second"),
    ])
    db_session.commit()

    combined = notes.get_all_notes(db=db_session, scope=_scope(p1, p2))
    only_p1 = notes.get_all_notes(db=db_session, scope=_scope(p1))

    assert {n["content"] for n in combined} == {"first", "second"}
    assert {n["transaction_id"] for n in combined} == {str(t1.public_id), str(t2.public_id)}
    assert [n["content"] for n in only_p1] == ["first"]
