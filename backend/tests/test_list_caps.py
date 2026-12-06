"""Hard caps on the plain-array list endpoints (roadmap W4 item 58).

`GET /portfolio/transactions` (used by the tenancy isolation matrix) keeps its
response shape, a bare list; it just stops at a maximum. Same for the cash,
notes and options-trades lists.
"""

from __future__ import annotations

from datetime import date

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from database import get_db
from models import OptionsTrade, TradeNote
from routers import cash as cash_router
from routers import notes as notes_router
from routers import options as options_router
from routers import portfolio as portfolio_router
from routers.cash import list_cash
from routers.notes import get_all_notes
from routers.options import get_trades
from routers.portfolio import get_transactions
from tenancy import PortfolioScope, require_portfolio, require_portfolio_scope
from tests.helpers import make_txn


def _scope(portfolio):
    return PortfolioScope((portfolio,), portfolio.workspace_id, False)


def _trades(db, pid, n):
    rows = [
        make_txn(f"T{i}", "buy", 1, 10.0, date=date(2024, 1, 1 + i % 28), portfolio_id=pid)
        for i in range(n)
    ]
    db.add_all(rows)
    db.commit()
    return rows


def test_transactions_limit_is_applied(db_session, pid, default_portfolio):
    _trades(db_session, pid, 5)
    rows = get_transactions(db=db_session, portfolio=default_portfolio, limit=3)
    assert len(rows) == 3


def test_transactions_unfiltered_returns_everything_under_the_cap(
    db_session, pid, default_portfolio
):
    _trades(db_session, pid, 7)
    rows = get_transactions(db=db_session, portfolio=default_portfolio)
    assert len(rows) == 7
    # Newest first, as before.
    assert [r.date for r in rows] == sorted((r.date for r in rows), reverse=True)


def test_transactions_offset_pages_on(db_session, pid, default_portfolio):
    _trades(db_session, pid, 6)
    first = get_transactions(db=db_session, portfolio=default_portfolio, limit=4)
    rest = get_transactions(db=db_session, portfolio=default_portfolio, limit=4, offset=4)
    assert len(first) == 4 and len(rest) == 2
    assert {r.id for r in first}.isdisjoint({r.id for r in rest})


def _client(db_session, default_portfolio, router, *overrides):
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[require_portfolio] = lambda: default_portfolio
    app.dependency_overrides[require_portfolio_scope] = lambda: _scope(default_portfolio)
    return TestClient(app)


def test_transactions_http_keeps_list_shape_and_rejects_oversized_limit(
    db_session, pid, default_portfolio
):
    _trades(db_session, pid, 3)
    client = _client(db_session, default_portfolio, portfolio_router.router)

    ok = client.get("/api/portfolio/transactions")
    assert ok.status_code == 200
    assert isinstance(ok.json(), list) and len(ok.json()) == 3

    assert client.get(
        f"/api/portfolio/transactions?limit={portfolio_router.TRANSACTIONS_LIST_MAX + 1}"
    ).status_code == 422
    assert client.get("/api/portfolio/transactions?limit=0").status_code == 422
    assert client.get("/api/portfolio/transactions?offset=-1").status_code == 422
    assert len(client.get("/api/portfolio/transactions?limit=2").json()) == 2


def test_cash_list_limit(db_session, pid, default_portfolio):
    db_session.add_all([
        make_txn(ticker=None, type="deposit", shares=0, price=0, amount=10 + i,
                 currency="USD", date=date(2024, 1, 1 + i), portfolio_id=pid)
        for i in range(5)
    ])
    db_session.commit()
    assert len(list_cash(db_session, _scope(default_portfolio))) == 5
    assert len(list_cash(db_session, _scope(default_portfolio), limit=2)) == 2
    client = _client(db_session, default_portfolio, cash_router.router)
    assert client.get(f"/api/cash?limit={cash_router.CASH_LIST_MAX + 1}").status_code == 422


def test_notes_all_limit(db_session, pid, default_portfolio):
    rows = _trades(db_session, pid, 4)
    db_session.add_all([
        TradeNote(workspace_id=default_portfolio.workspace_id, transaction_id=t.id, content=f"n{t.id}")
        for t in rows
    ])
    db_session.commit()
    everything = get_all_notes(db=db_session, scope=_scope(default_portfolio))
    assert len(everything) == 4
    assert {n["transaction_id"] for n in everything} == {str(t.public_id) for t in rows}
    assert len(get_all_notes(db=db_session, scope=_scope(default_portfolio), limit=3)) == 3
    client = _client(db_session, default_portfolio, notes_router.router)
    assert client.get(f"/api/notes/all?limit={notes_router.NOTES_LIST_MAX + 1}").status_code == 422


def test_options_trades_limit(db_session, pid, default_portfolio):
    db_session.add_all([
        OptionsTrade(workspace_id=default_portfolio.workspace_id, portfolio_id=pid,
                     underlying=f"U{i}", strike=10.0, expiry=date(2025, 1, 17),
                     put_call="C", quantity=1, open_price=1.0, open_date=date(2024, 1, 2),
                     status="open", multiplier=100, currency="USD")
        for i in range(4)
    ])
    db_session.commit()
    assert len(get_trades(db=db_session, portfolio=default_portfolio)) == 4
    assert len(get_trades(db=db_session, portfolio=default_portfolio, limit=3)) == 3
    client = _client(db_session, default_portfolio, options_router.router)
    assert client.get(f"/api/options/trades?limit={options_router.TRADES_LIST_MAX + 1}").status_code == 422
