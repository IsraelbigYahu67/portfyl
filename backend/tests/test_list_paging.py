"""Pagination of the remaining list endpoints and the total-count header (roadmap W4 item 58).

Plain arrays stay plain arrays; each gets a hard cap, `limit`/`offset`, and the
size of the whole list in `X-Total-Count` so a client never mistakes a first
page for everything.
"""
from __future__ import annotations

from datetime import date

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from database import get_db
from list_paging import TOTAL_COUNT_HEADER
from models import Benchmark, Portfolio, PriceAlert, Watchlist
from routers import alerts as alerts_router
from routers import benchmarks as benchmarks_router
from routers import cash as cash_router
from routers import notes as notes_router
from routers import portfolio as portfolio_router
from routers import portfolios as portfolios_router
from routers import watchlists as watchlists_router
from tenancy import PortfolioScope, get_request_context, require_portfolio, require_portfolio_scope
from tests.helpers import make_txn


def _scope(portfolio):
    return PortfolioScope((portfolio,), portfolio.workspace_id, False)


@pytest.fixture
def client_for(db_session, default_portfolio, request_context):
    def build(router):
        app = FastAPI()
        app.include_router(router, prefix="/api")
        app.dependency_overrides[get_db] = lambda: db_session
        app.dependency_overrides[require_portfolio] = lambda: default_portfolio
        app.dependency_overrides[require_portfolio_scope] = lambda: _scope(default_portfolio)
        app.dependency_overrides[get_request_context] = lambda: request_context
        return TestClient(app)
    return build


def _alerts(db, portfolio, n):
    db.add_all([
        PriceAlert(workspace_id=portfolio.workspace_id, portfolio_id=portfolio.id,
                   ticker=f"T{i}", direction="above", target_price=10.0 + i,
                   enabled=True, status="active")
        for i in range(n)
    ])
    db.commit()


def test_every_list_cap_is_a_documented_constant():
    assert alerts_router.ALERTS_LIST_MAX >= 100          # above the Pro plan's 100 alerts
    assert portfolios_router.PORTFOLIOS_LIST_MAX >= 15   # above the Pro plan's 15 portfolios
    assert watchlists_router.WATCHLISTS_LIST_MAX >= 50   # above the Pro plan's 50 lists
    assert benchmarks_router.BENCHMARKS_LIST_MAX >= 50


# --- alerts ---------------------------------------------------------------------

def test_alerts_stay_a_list_and_report_the_total(db_session, default_portfolio, client_for, monkeypatch):
    _alerts(db_session, default_portfolio, 5)
    monkeypatch.setattr(alerts_router.market_data, "get_infos", lambda tickers: {})
    client = client_for(alerts_router.router)

    full = client.get("/api/alerts")
    assert full.status_code == 200
    assert isinstance(full.json(), list) and len(full.json()) == 5
    assert full.headers[TOTAL_COUNT_HEADER] == "5"

    first = client.get("/api/alerts?limit=2")
    rest = client.get("/api/alerts?limit=2&offset=2")
    assert len(first.json()) == 2 and len(rest.json()) == 2
    assert first.headers[TOTAL_COUNT_HEADER] == rest.headers[TOTAL_COUNT_HEADER] == "5"
    assert {a["id"] for a in first.json()}.isdisjoint({a["id"] for a in rest.json()})


def test_alerts_reject_a_limit_above_the_cap(client_for):
    client = client_for(alerts_router.router)
    assert client.get(f"/api/alerts?limit={alerts_router.ALERTS_LIST_MAX + 1}").status_code == 422
    assert client.get("/api/alerts?limit=0").status_code == 422
    assert client.get("/api/alerts?offset=-1").status_code == 422


def test_alerts_fetch_quotes_only_for_the_returned_page(db_session, default_portfolio, client_for, monkeypatch):
    _alerts(db_session, default_portfolio, 5)
    asked = []
    monkeypatch.setattr(alerts_router.market_data, "get_infos",
                        lambda tickers: asked.append(list(tickers)) or {})

    client_for(alerts_router.router).get("/api/alerts?limit=2")

    assert len(asked[0]) == 2


# --- portfolios -----------------------------------------------------------------

def test_portfolios_stay_a_list_and_report_the_total(db_session, test_workspace, default_portfolio, client_for):
    db_session.add_all([Portfolio(workspace_id=test_workspace.id, name=f"P{i}") for i in range(3)])
    db_session.commit()
    client = client_for(portfolios_router.router)

    full = client.get("/api/portfolios")
    assert full.status_code == 200 and len(full.json()) == 4
    assert full.headers[TOTAL_COUNT_HEADER] == "4"
    # the default portfolio keeps coming first, pages follow the same order
    first = client.get("/api/portfolios?limit=2").json()
    rest = client.get("/api/portfolios?limit=2&offset=2").json()
    assert first[0]["is_default"] is True
    assert {p["id"] for p in first}.isdisjoint({p["id"] for p in rest})
    assert len(first) + len(rest) == 4
    assert client.get(f"/api/portfolios?limit={portfolios_router.PORTFOLIOS_LIST_MAX + 1}").status_code == 422


# --- watchlists -------------------------------------------------------------------

def test_watchlists_stay_a_list_and_report_the_total(db_session, test_workspace, client_for):
    db_session.add_all([Watchlist(workspace_id=test_workspace.id, name=f"W{i}") for i in range(4)])
    db_session.commit()
    client = client_for(watchlists_router.router)

    full = client.get("/api/watchlists")
    assert full.status_code == 200 and len(full.json()) == 4
    assert full.headers[TOTAL_COUNT_HEADER] == "4"
    page = client.get("/api/watchlists?limit=3&offset=3")
    assert len(page.json()) == 1
    assert client.get(f"/api/watchlists?limit={watchlists_router.WATCHLISTS_LIST_MAX + 1}").status_code == 422


# --- benchmarks -------------------------------------------------------------------

def test_benchmarks_report_the_total_and_page(db_session, default_portfolio, client_for):
    db_session.add_all([
        Benchmark(workspace_id=default_portfolio.workspace_id, portfolio_id=default_portfolio.id,
                  name=f"B{i}", kind="ticker", ticker="SPY", is_preset=False)
        for i in range(3)
    ])
    db_session.commit()
    client = client_for(benchmarks_router.router)

    full = client.get("/api/analytics/benchmarks")
    assert full.status_code == 200
    total = int(full.headers[TOTAL_COUNT_HEADER])
    assert total == len(full.json()) >= 3
    assert len(client.get("/api/analytics/benchmarks?limit=2").json()) == 2
    assert client.get(f"/api/analytics/benchmarks?limit={benchmarks_router.BENCHMARKS_LIST_MAX + 1}").status_code == 422


# --- the lists that already had a cap now say how big they are -----------------------

def test_transactions_cash_and_notes_report_their_total(db_session, pid, default_portfolio, client_for):
    db_session.add_all([
        make_txn(f"T{i}", "buy", 1, 10.0, date=date(2024, 1, 1 + i), portfolio_id=pid)
        for i in range(4)
    ] + [
        make_txn(ticker=None, type="deposit", shares=0, price=0, amount=10, currency="USD",
                 date=date(2024, 2, 1 + i), portfolio_id=pid)
        for i in range(3)
    ])
    db_session.commit()

    tx = client_for(portfolio_router.router).get("/api/portfolio/transactions?limit=2")
    assert len(tx.json()) == 2 and tx.headers[TOTAL_COUNT_HEADER] == "4"   # trade rows only
    cash = client_for(cash_router.router).get("/api/cash?limit=2")
    assert len(cash.json()) == 2 and cash.headers[TOTAL_COUNT_HEADER] == "3"
    notes = client_for(notes_router.router).get("/api/notes/all")
    assert notes.json() == [] and notes.headers[TOTAL_COUNT_HEADER] == "0"


def test_the_total_header_is_exposed_to_cross_origin_clients():
    import main

    cors = next(m for m in main.app.user_middleware if m.cls.__name__ == "CORSMiddleware")
    assert TOTAL_COUNT_HEADER in cors.kwargs["expose_headers"]
