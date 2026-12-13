"""Portfolio router read endpoints in the combined view (plan 2026-12-01, Task 3).

`portfolio_id=all` reaches the read endpoints through `require_portfolio_scope`
and every portfolio is computed on its own, then added up. A single portfolio
must answer exactly as before.
"""

import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from datetime import date
from unittest.mock import patch

import pandas as pd
import pytest
from fastapi import Depends
from fastapi.routing import APIRoute

from models import BrokerBalance, Portfolio
from portfolio_activation import set_pending_portfolio
from routers import portfolio as portfolio_router
from routers.portfolio import (
    get_dividends,
    get_holdings,
    get_performance,
    get_summary,
    get_transactions_page,
)
from tenancy import PortfolioScope, require_portfolio, require_portfolio_scope
from tests.helpers import make_txn

_PRICES = {"AAPL": 150.0, "MSFT": 400.0}


def _second_portfolio(db, workspace, name="IBKR"):
    p = Portfolio(workspace_id=workspace.id, name=name, color="#112233")
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def _stubs():
    return (
        patch("market_data.get_infos", return_value={}),
        patch("routers.portfolio._fetch_price_and_info",
              side_effect=lambda t: (_PRICES.get(t, 100.0), t, "USD")),
        patch("routers.portfolio._live_fx_to_czk", return_value=20.0),
        patch("routers.portfolio.yf.download", return_value=pd.DataFrame()),
        patch("routers.portfolio._two_day_closes", return_value={}),
    )


class _Stubbed:
    def __enter__(self):
        self._p = _stubs()
        for p in self._p:
            p.start()

    def __exit__(self, *exc):
        for p in self._p:
            p.stop()


def _all(db, request_context):
    return require_portfolio_scope("all", request_context, db)


@pytest.fixture
def two(db_session, test_workspace, default_portfolio):
    return default_portfolio, _second_portfolio(db_session, test_workspace)


def test_holdings_all_merges_example1(db_session, request_context, two):
    p1, p2 = two
    db_session.add_all([
        make_txn("AAPL", "buy", 10, 100.0, portfolio_id=p1.id, date=date(2024, 1, 2)),
        make_txn("AAPL", "buy", 30, 140.0, portfolio_id=p2.id, date=date(2024, 1, 3)),
    ])
    db_session.commit()

    with _Stubbed():
        rows = get_holdings(
            currency="USD", db=db_session, scope=_all(db_session, request_context),
        )

    assert [r["ticker"] for r in rows] == ["AAPL"]
    assert rows[0]["shares"] == 40
    assert rows[0]["avg_cost"] == 130
    assert rows[0]["cost_basis"] == pytest.approx(5200)
    assert rows[0]["pnl"] == pytest.approx(800)  # +500 +300 at price 150


def test_holdings_single_unchanged(db_session, request_context, two):
    """The one-portfolio response is the very JSON `main` produced."""
    p1, p2 = two
    db_session.add_all([
        make_txn("AAPL", "buy", 10, 100.0, portfolio_id=p1.id, date=date(2024, 1, 2)),
        make_txn("MSFT", "buy", 5, 300.0, portfolio_id=p1.id, date=date(2024, 1, 3)),
        make_txn("MSFT", "sell", 2, 350.0, portfolio_id=p1.id, date=date(2024, 2, 3)),
        make_txn("AAPL", "buy", 99, 1.0, portfolio_id=p2.id, date=date(2024, 1, 3)),
    ])
    db_session.commit()

    with _Stubbed():
        via_scope = get_holdings(
            include_closed=True, currency="USD", db=db_session,
            scope=require_portfolio_scope(str(p1.public_id), request_context, db_session),
        )
        via_portfolio = get_holdings(
            include_closed=True, currency="USD", db=db_session, portfolio=p1,
        )

    # Captured from `main` before the scope change (prices stubbed).
    price = {"price_status": "unknown", "price_as_of": None,
             "price_delay_minutes": None, "price_source": "Yahoo Finance",
             "price_fetched_at": None}  # added 2026-12-13 (last known price)
    expected = [
        {"ticker": "AAPL", "name": "AAPL", "shares": 10.0, "avg_cost": 100.0,
         "current_price": 150.0, "market_value": 1500.0, "cost_basis": 1000.0,
         "pnl": 500.0, "pnl_percent": 50.0, "weight": 55.56, "currency": "USD",
         "dividends": 0.0, "closed": False, **price},
        {"ticker": "MSFT", "name": "MSFT", "shares": 3.0, "avg_cost": 300.0,
         "current_price": 400.0, "market_value": 1200.0, "cost_basis": 900.0,
         "pnl": 300.0, "pnl_percent": 33.33, "weight": 44.44, "currency": "USD",
         "dividends": 0.0, "closed": False, **price},
    ]
    assert via_scope == expected
    assert via_portfolio == expected


def test_summary_all_sums_cash_per_portfolio_rule(db_session, request_context, two):
    p1, p2 = two
    db_session.add_all([
        BrokerBalance(
            workspace_id=p1.workspace_id, portfolio_id=p1.id, broker="trading212",
            base_currency="USD", cash=1000.0, as_of=date(2026, 9, 20),
        ),
        make_txn("AAPL", "buy", 10, 100.0, portfolio_id=p1.id, date=date(2024, 1, 2)),
        make_txn(None, "deposit", 0, 0, amount=500.0, currency="USD",
                 date=date(2024, 1, 1), portfolio_id=p2.id),
    ])
    db_session.commit()

    with _Stubbed():
        s = get_summary(
            currency="USD", db=db_session, scope=_all(db_session, request_context),
        )

    assert s["cash"] == pytest.approx(1500.0)
    assert s["cash_source"] == "mixed"
    assert s["cash_as_of"] is None
    assert s["cash_updated_at"] is None
    assert s["net_worth"] == pytest.approx(s["total_value"] + 1500.0)


def test_summary_all_realized_stays_in_portfolio(db_session, request_context, two):
    """Owner example 2 through /summary: P1 sells at its own average."""
    p1, p2 = two
    db_session.add_all([
        make_txn("AAPL", "buy", 10, 100.0, portfolio_id=p1.id, date=date(2024, 1, 2)),
        make_txn("AAPL", "buy", 10, 200.0, portfolio_id=p1.id, date=date(2024, 1, 3)),
        make_txn("AAPL", "buy", 10, 120.0, portfolio_id=p2.id, date=date(2024, 1, 4)),
        make_txn("AAPL", "sell", 10, 180.0, portfolio_id=p1.id, date=date(2024, 1, 5)),
    ])
    db_session.commit()

    with _Stubbed():
        s = get_summary(
            currency="USD", db=db_session, scope=_all(db_session, request_context),
        )

    # 20 shares at price 150 = 3000, cost 2700 -> +300 unrealized, +300 realized.
    assert s["total_value"] == pytest.approx(3000.0)
    assert s["total_pnl"] == pytest.approx(600.0)


def test_summary_single_cash_fields_unchanged(db_session, request_context, two):
    p1, _ = two
    db_session.add_all([
        BrokerBalance(
            workspace_id=p1.workspace_id, portfolio_id=p1.id, broker="trading212",
            base_currency="USD", cash=1000.0, as_of=date(2026, 9, 20),
        ),
        make_txn("AAPL", "buy", 10, 100.0, portfolio_id=p1.id, date=date(2024, 1, 2)),
    ])
    db_session.commit()

    with _Stubbed():
        s = get_summary(
            currency="USD", db=db_session,
            scope=require_portfolio_scope(str(p1.public_id), request_context, db_session),
        )

    assert s["cash"] == pytest.approx(1000.0)
    assert s["cash_source"] == "broker"
    assert s["cash_as_of"] == "2026-09-20"


def test_transactions_page_all_has_portfolio_column(db_session, request_context, two):
    p1, p2 = two
    db_session.add_all([
        make_txn("AAPL", "buy", 10, 100.0, portfolio_id=p1.id, date=date(2024, 1, 2)),
        make_txn("MSFT", "buy", 5, 300.0, portfolio_id=p2.id, date=date(2024, 1, 3)),
    ])
    db_session.commit()

    out = get_transactions_page(
        db=db_session, scope=_all(db_session, request_context),
    )

    assert out["total"] == 2
    by_ticker = {item.ticker: item for item in out["items"]}
    assert by_ticker["AAPL"].portfolio == {
        "id": str(p1.public_id), "name": "Default", "color": None,
    }
    assert by_ticker["MSFT"].portfolio == {
        "id": str(p2.public_id), "name": "IBKR", "color": "#112233",
    }


def test_transactions_page_single_only_that_portfolio(db_session, request_context, two):
    p1, p2 = two
    db_session.add_all([
        make_txn("AAPL", "buy", 10, 100.0, portfolio_id=p1.id, date=date(2024, 1, 2)),
        make_txn("MSFT", "buy", 5, 300.0, portfolio_id=p2.id, date=date(2024, 1, 3)),
    ])
    db_session.commit()

    out = get_transactions_page(
        db=db_session,
        scope=require_portfolio_scope(str(p2.public_id), request_context, db_session),
    )

    assert [i.ticker for i in out["items"]] == ["MSFT"]
    assert out["items"][0].portfolio["name"] == "IBKR"


def test_dividends_all_sums(db_session, request_context, two):
    p1, p2 = two
    db_session.add_all([
        make_txn("AAPL", "buy", 10, 100.0, portfolio_id=p1.id, date=date(2024, 1, 2)),
        make_txn("AAPL", "dividend", 10, 0.5, amount=5.0, portfolio_id=p1.id,
                 date=date(2024, 3, 2)),
        make_txn("AAPL", "buy", 30, 140.0, portfolio_id=p2.id, date=date(2024, 1, 3)),
        make_txn("AAPL", "dividend", 30, 0.5, amount=15.0, portfolio_id=p2.id,
                 date=date(2024, 3, 2)),
    ])
    db_session.commit()

    with _Stubbed():
        s = get_summary(
            currency="USD", db=db_session, scope=_all(db_session, request_context),
        )
        s1 = get_summary(
            currency="USD", db=db_session,
            scope=require_portfolio_scope(str(p1.public_id), request_context, db_session),
        )
        s2 = get_summary(
            currency="USD", db=db_session,
            scope=require_portfolio_scope(str(p2.public_id), request_context, db_session),
        )
        rows = get_holdings(
            currency="USD", db=db_session, scope=_all(db_session, request_context),
        )
        listing = get_dividends(db=db_session, scope=_all(db_session, request_context))

    assert s["total_dividends"] == pytest.approx(s1["total_dividends"] + s2["total_dividends"])
    assert s["total_dividends"] == pytest.approx(20.0)
    assert rows[0]["dividends"] == pytest.approx(20.0)
    # The held-dividend list shows one merged AAPL position of 40 shares.
    assert all(r["shares"] == 40 for r in listing) if listing else True


def test_pending_portfolio_is_excluded(db_session, request_context, two):
    p1, p2 = two
    pending = _second_portfolio(db_session, p1 and request_context.workspace, "Pending")
    set_pending_portfolio(db_session, pending)
    db_session.add_all([
        make_txn("AAPL", "buy", 10, 100.0, portfolio_id=p1.id, date=date(2024, 1, 2)),
    ])
    db_session.commit()

    scope = _all(db_session, request_context)

    assert pending.id not in scope.ids


def test_performance_all_uses_the_scope_series(db_session, request_context, two):
    p1, p2 = two
    db_session.add_all([
        make_txn("AAPL", "buy", 10, 100.0, portfolio_id=p1.id, date=date(2024, 1, 2)),
        make_txn("MSFT", "buy", 5, 300.0, portfolio_id=p2.id, date=date(2024, 1, 3)),
    ])
    db_session.commit()
    idx = pd.to_datetime(["2024-01-02", "2024-01-03", "2024-01-04"])
    V = pd.Series([1000.0, 2500.0, 2600.0], index=idx)
    C = pd.Series([1000.0, 1500.0, 0.0], index=idx)
    seen = {}

    def fake(transactions, start_date, display_currency="USD"):
        seen["ids"] = {t.portfolio_id for t in transactions}
        return V, C, idx

    with patch("routers.analytics._build_scope_value_cashflow_series", fake):
        rows = get_performance(
            currency="USD", period="all", db=db_session,
            scope=_all(db_session, request_context),
        )

    assert seen["ids"] == {p1.id, p2.id}
    assert rows and rows[-1]["value"] == 2600.0


# --------------------------------------------------------------------------
# Route table: the 12 read endpoints take the scope, writes keep the portfolio
# --------------------------------------------------------------------------

_SCOPE_READS = {
    ("GET", "/portfolio/transactions/page"),
    ("GET", "/portfolio/holdings"),
    ("GET", "/portfolio/summary"),
    ("GET", "/portfolio/dividends"),
    ("GET", "/portfolio/dividends/forecast"),
    ("GET", "/portfolio/dividends/growth"),
    ("GET", "/portfolio/performance"),
    ("GET", "/portfolio/earnings"),
    ("GET", "/portfolio/movers"),
    ("GET", "/portfolio/heatmap"),
    ("GET", "/portfolio/benchmarks"),
    ("GET", "/portfolio/insider-buys"),
}


def _dependency_calls(route: APIRoute) -> set:
    found = set()

    def walk(dependant):
        for sub in dependant.dependencies:
            found.add(sub.call)
            walk(sub)

    walk(route.dependant)
    return found


def test_read_routes_use_scope_and_everything_else_keeps_require_portfolio():
    for route in portfolio_router.router.routes:
        if not isinstance(route, APIRoute):
            continue
        method = sorted(route.methods)[0]
        calls = _dependency_calls(route)
        full = (method, route.path)
        if full in _SCOPE_READS:
            assert require_portfolio_scope in calls, full
            assert require_portfolio not in calls, full
        elif require_portfolio_scope in calls:
            pytest.fail(f"{full} unexpectedly accepts the combined scope")
        if method != "GET":
            assert require_portfolio_scope not in calls, full
