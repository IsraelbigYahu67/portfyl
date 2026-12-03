"""Cash router in the combined view (`portfolio_id=all`).

Each portfolio's cash is computed on its own, as today, and then listed
per portfolio and added up. A single portfolio must answer exactly as it did
before the combined view existed: the expected JSON below was captured from
the router before it learned the scope.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from database import get_db
from edition import Edition
from models import BrokerBalance, Portfolio, Workspace
from portfolio_activation import set_pending_portfolio
from routers import cash as cash_router
from tenancy import (
    RequestContextError,
    get_request_context,
    request_context_error_handler,
)
from tests.helpers import make_txn


@pytest.fixture
def second_portfolio(db_session, test_workspace, default_portfolio) -> Portfolio:
    p = Portfolio(
        workspace_id=test_workspace.id,
        name="Second",
        color="#112233",
        is_default=False,
        created_at=datetime(2030, 1, 1, tzinfo=timezone.utc),
    )
    db_session.add(p)
    db_session.commit()
    db_session.refresh(p)
    return p


@pytest.fixture
def client(db_session, request_context):
    app = FastAPI()
    app.add_exception_handler(RequestContextError, request_context_error_handler)
    app.state.portfyl_edition = Edition.LOCAL
    app.include_router(cash_router.router, prefix="/api")
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_request_context] = lambda: request_context
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


def _cash(db, portfolio, type_, amount, on, ccy="USD"):
    row = make_txn(
        ticker=None, type=type_, shares=0, price=0, amount=amount,
        currency=ccy, date=on, portfolio_id=portfolio.id,
        workspace_id=portfolio.workspace_id,
    )
    db.add(row)
    db.commit()
    return row


def _t212_snapshot(db, portfolio, cash, ccy="USD"):
    db.add(BrokerBalance(
        workspace_id=portfolio.workspace_id, portfolio_id=portfolio.id,
        broker="trading212", base_currency=ccy, cash=cash, as_of=date(2026, 9, 20),
    ))
    db.commit()


def _ref(p: Portfolio) -> dict:
    return {"id": str(p.public_id), "name": p.name, "color": p.color}


ALL = {"portfolio_id": "all", "currency": "USD"}


# --- /balance ---------------------------------------------------------------


def test_balance_all_lists_each_portfolio(
    client, db_session, default_portfolio, second_portfolio
):
    _cash(db_session, default_portfolio, "deposit", 1000, date(2024, 1, 1))
    _cash(db_session, second_portfolio, "deposit", 500, date(2024, 1, 2))

    body = client.get("/api/cash/balance", params=ALL).json()

    assert body["total"] == 1500.0
    assert body["total_accrued"] == 0.0
    assert body["currency"] == "USD"
    assert body["by_currency"] == {"USD": {"balance": 1500.0, "accrued": 0.0}}
    assert len(body["portfolios"]) == 2
    first, second = body["portfolios"]
    assert first["portfolio"] == _ref(default_portfolio)
    assert first["total"] == 1000.0
    assert first["by_currency"] == {"USD": {"balance": 1000.0, "accrued": 0.0}}
    assert second["portfolio"] == _ref(second_portfolio)
    assert second["total"] == 500.0


def test_balance_all_labels_the_cash_source_of_each_portfolio(
    client, db_session, default_portfolio, second_portfolio
):
    """T212 shows the broker snapshot ("from broker"); others the ledger
    ("calculated from movements"). The overall total sums those main figures."""
    _cash(db_session, default_portfolio, "deposit", 1000, date(2024, 1, 1))
    _cash(db_session, second_portfolio, "deposit", 500, date(2024, 1, 2))
    _t212_snapshot(db_session, second_portfolio, 700.0)

    body = client.get("/api/cash/balance", params=ALL).json()

    first, second = body["portfolios"]
    assert (first["source"], first["main_amount"]) == ("ledger", 1000.0)
    assert (second["source"], second["main_amount"]) == ("broker", 700.0)
    assert second["total"] == 500.0  # the ledger balance stays visible
    assert body["total"] == 1500.0  # sum of the ledger balances, as for one portfolio
    assert body["main_total"] == 1700.0


def test_balance_all_adds_per_currency_across_portfolios(
    client, db_session, default_portfolio, second_portfolio
):
    _cash(db_session, default_portfolio, "deposit", 1000, date(2024, 1, 1), "USD")
    _cash(db_session, second_portfolio, "deposit", 200, date(2024, 1, 1), "USD")
    _cash(db_session, second_portfolio, "withdrawal", 50, date(2024, 1, 2), "USD")

    body = client.get("/api/cash/balance", params=ALL).json()

    assert body["by_currency"]["USD"]["balance"] == 1150.0
    assert body["total"] == 1150.0


def test_balance_all_skips_a_pending_portfolio_and_other_workspaces(
    client, db_session, default_portfolio, second_portfolio
):
    _cash(db_session, default_portfolio, "deposit", 1000, date(2024, 1, 1))
    set_pending_portfolio(db_session, second_portfolio)  # empty, awaiting its first import
    other = Workspace(name="Someone else")
    db_session.add(other)
    db_session.flush()
    foreign = Portfolio(workspace_id=other.id, name="Foreign", is_default=True)
    db_session.add(foreign)
    db_session.commit()
    _cash(db_session, foreign, "deposit", 9999, date(2024, 1, 3))

    body = client.get("/api/cash/balance", params=ALL).json()

    assert body["total"] == 1000.0
    assert [p["portfolio"]["name"] for p in body["portfolios"]] == ["Default"]


def test_balance_single_unchanged(client, db_session, default_portfolio, second_portfolio):
    p = default_portfolio
    _cash(db_session, p, "deposit", 1000, date(2024, 1, 1))
    db_session.add(make_txn(
        ticker="AAPL", type="buy", shares=2, price=100, date=date(2024, 1, 3),
        portfolio_id=p.id, workspace_id=p.workspace_id,
    ))
    _cash(db_session, p, "fee", 5, date(2024, 1, 3))
    _cash(db_session, p, "deposit", 300, date(2024, 2, 1))
    _cash(db_session, second_portfolio, "deposit", 777, date(2024, 1, 1))
    db_session.commit()

    response = client.get(
        "/api/cash/balance",
        params={"portfolio_id": str(p.public_id), "currency": "USD"},
    )

    assert response.json() == {
        "by_currency": {"USD": {"balance": 1095.0, "accrued": 0.0}},
        "total": 1095.0,
        "total_accrued": 0.0,
        "currency": "USD",
    }
    # Same keys, same order, as before the combined view.
    assert list(response.json()) == ["by_currency", "total", "total_accrued", "currency"]


# --- /history ---------------------------------------------------------------


def test_history_all_sums_by_date(client, db_session, default_portfolio, second_portfolio):
    """P2 starts later: before that its balance is 0; afterwards it is carried
    forward over the dates only P1 has events on."""
    _cash(db_session, default_portfolio, "deposit", 1000, date(2024, 1, 1))
    _cash(db_session, second_portfolio, "deposit", 500, date(2024, 2, 1))
    _cash(db_session, default_portfolio, "withdrawal", 100, date(2024, 3, 1))

    body = client.get("/api/cash/history", params=ALL).json()

    assert body == {
        "currency": "USD",
        "series": [
            {"date": "2024-01-01", "balance": 1000.0},
            {"date": "2024-02-01", "balance": 1500.0},
            {"date": "2024-03-01", "balance": 1400.0},
        ],
    }


def test_history_single_unchanged(client, db_session, default_portfolio, second_portfolio):
    p = default_portfolio
    _cash(db_session, p, "deposit", 1000, date(2024, 1, 1))
    db_session.add(make_txn(
        ticker="AAPL", type="buy", shares=2, price=100, date=date(2024, 1, 3),
        portfolio_id=p.id, workspace_id=p.workspace_id,
    ))
    _cash(db_session, p, "fee", 5, date(2024, 1, 3))
    _cash(db_session, p, "deposit", 300, date(2024, 2, 1))
    _cash(db_session, second_portfolio, "deposit", 777, date(2024, 1, 1))
    db_session.commit()

    body = client.get(
        "/api/cash/history", params={"portfolio_id": str(p.public_id), "currency": "USD"}
    ).json()

    assert body == {
        "currency": "USD",
        "series": [
            {"date": "2024-01-01", "balance": 1000.0},
            {"date": "2024-01-03", "balance": 795.0},
            {"date": "2024-02-01", "balance": 1095.0},
        ],
    }


# --- GET /cash --------------------------------------------------------------


def test_list_all_rows_carry_their_portfolio(
    client, db_session, default_portfolio, second_portfolio
):
    _cash(db_session, default_portfolio, "deposit", 1000, date(2024, 1, 1))
    _cash(db_session, second_portfolio, "fee", 5, date(2024, 1, 2))

    rows = client.get("/api/cash", params={"portfolio_id": "all"}).json()

    assert [(r["type"], r["portfolio"]) for r in rows] == [
        ("fee", _ref(second_portfolio)),
        ("deposit", _ref(default_portfolio)),
    ]


def test_list_single_has_exactly_the_old_fields(
    client, db_session, default_portfolio, second_portfolio
):
    _cash(db_session, default_portfolio, "deposit", 1000, date(2024, 1, 1))
    _cash(db_session, second_portfolio, "deposit", 50, date(2024, 1, 1))

    rows = client.get(
        "/api/cash", params={"portfolio_id": str(default_portfolio.public_id)}
    ).json()

    assert len(rows) == 1
    assert list(rows[0]) == ["id", "type", "amount", "currency", "date", "note", "fx_to_czk"]
    assert rows[0]["amount"] == 1000.0


# --- /reconciliation --------------------------------------------------------


def test_reconciliation_all_only_t212(client, db_session, default_portfolio, second_portfolio):
    _cash(db_session, default_portfolio, "deposit", 1000, date(2024, 1, 1))  # no snapshot
    _cash(db_session, second_portfolio, "deposit", 500, date(2024, 1, 2))
    _t212_snapshot(db_session, second_portfolio, 499.5)

    body = client.get("/api/cash/reconciliation", params=ALL).json()

    assert [p["portfolio"] for p in body["portfolios"]] == [_ref(second_portfolio)]
    entry = body["portfolios"][0]
    assert entry["broker_amount"] == 499.5
    assert entry["ledger_amount"] == 500.0
    assert entry["broker_as_of"] == "2026-09-20"
    assert entry["broker_updated_at"] is not None
    assert entry["status"] == "matched"
    assert entry["difference"] == -0.5
    # The summed fields cover the T212 portfolios only.
    assert body["broker_amount"] == 499.5
    assert body["ledger_amount"] == 500.0
    assert body["currency"] == "USD"
    assert body["status"] == "matched"


def test_reconciliation_all_without_any_t212_is_unavailable(
    client, db_session, default_portfolio, second_portfolio
):
    _cash(db_session, default_portfolio, "deposit", 1000, date(2024, 1, 1))

    body = client.get("/api/cash/reconciliation", params=ALL).json()

    assert body["status"] == "unavailable"
    assert body["broker_amount"] is None
    assert body["portfolios"] == []


def test_reconciliation_all_sums_over_t212_portfolios_and_reports_a_difference(
    client, db_session, default_portfolio, second_portfolio
):
    _cash(db_session, default_portfolio, "deposit", 1000, date(2024, 1, 1))
    _cash(db_session, second_portfolio, "deposit", 500, date(2024, 1, 2))
    _t212_snapshot(db_session, default_portfolio, 1000.0)
    _t212_snapshot(db_session, second_portfolio, 300.0)

    body = client.get("/api/cash/reconciliation", params=ALL).json()

    assert len(body["portfolios"]) == 2
    assert body["broker_amount"] == 1300.0
    assert body["ledger_amount"] == 1500.0
    assert body["difference"] == -200.0
    assert body["status"] == "different"


def test_reconciliation_single_unchanged(
    client, db_session, default_portfolio, second_portfolio
):
    p = default_portfolio
    _cash(db_session, p, "deposit", 1000, date(2024, 1, 1))
    _cash(db_session, p, "fee", 5, date(2024, 1, 3))
    _cash(db_session, p, "deposit", 300, date(2024, 2, 1))
    params = {"portfolio_id": str(p.public_id), "currency": "USD"}

    unavailable = client.get("/api/cash/reconciliation", params=params).json()

    assert unavailable == {
        "currency": "USD", "broker_amount": None, "broker_currency": None,
        "broker_as_of": None, "broker_updated_at": None, "ledger_amount": 1295.0,
        "difference": None, "tolerance": 1.0, "status": "unavailable",
    }

    _t212_snapshot(db_session, p, 1290.0)
    recon = client.get("/api/cash/reconciliation", params=params).json()

    assert recon.pop("broker_updated_at") is not None
    assert recon == {
        "currency": "USD", "broker_amount": 1290.0, "broker_currency": "USD",
        "broker_as_of": "2026-09-20", "ledger_amount": 1295.0,
        "difference": -5.0, "tolerance": 1.0, "status": "different",
    }
    assert "portfolios" not in recon


# --- writes keep refusing `all` ---------------------------------------------


def test_cash_post_rejects_all(client, default_portfolio, second_portfolio):
    body = {"type": "deposit", "amount": 10, "currency": "USD", "date": "2024-01-01"}

    response = client.post("/api/cash", params={"portfolio_id": "all"}, json=body)

    assert response.status_code == 400
    assert response.json() == {"code": "combined_view_unsupported"}


_ROW_ID = "11111111-1111-4111-8111-111111111111"
_ROW_BODY = {"type": "deposit", "amount": 10, "currency": "USD", "date": "2024-01-01"}


@pytest.mark.parametrize("method,path,body", [
    ("PUT", f"/api/cash/{_ROW_ID}", _ROW_BODY),
    ("DELETE", f"/api/cash/{_ROW_ID}", None),
    ("GET", "/api/cash/interest-rates", None),
    ("PUT", "/api/cash/interest-rates", {"rates": []}),
])
def test_other_cash_routes_still_reject_all(client, default_portfolio, method, path, body):
    response = client.request(method, path, params={"portfolio_id": "all"}, json=body)

    assert response.status_code == 400
    assert response.json() == {"code": "combined_view_unsupported"}
