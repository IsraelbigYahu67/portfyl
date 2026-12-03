"""`portfolio_id=all` (the combined view) never crosses a tenant boundary.

Alice has two portfolios, Bob has one. "All" means all of *Alice's*: it is
resolved from her workspace, so Bob's tickers must never appear in her
combined response, with or without a forged `X-Workspace-ID`.

The test drives `/api/portfolio/holdings`, which only understands `all` once
Task 3 of `docs/superpowers/plans/2026-12-01-portfyl-combined-portfolio-view.md`
moves it to `require_portfolio_scope`; until then it is `xfail(strict=True)`
(the endpoint still answers 400 `combined_view_unsupported`). Task 3 removes
the mark. The tests below it already pass: they pin the 400 for writes, the
foreign-workspace status and the dependency itself, none of which depend on Task 3.
"""

from __future__ import annotations

from datetime import date
from unittest.mock import patch

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from models import Portfolio, Transaction
from tests.postgres.conftest import MatrixTenants, _matrix_app
from tests.postgres.matrix_cases import FOREIGN_STATUS


@pytest.fixture
def combined_tenants(postgres_engine: Engine, matrix_tenants: MatrixTenants):
    """Alice gets a second portfolio; every tenant gets a ticker of its own.

    Both seeded tenants already hold 10 AAPL, so a leak of Bob's rows into
    Alice's combined view would show up as 20 AAPL, not only as `BOBX`.
    """
    with Session(postgres_engine, expire_on_commit=False) as db:
        alice_second = Portfolio(
            workspace_id=matrix_tenants.alice.workspace_id, name="Alice second",
        )
        db.add(alice_second)
        db.flush()

        def buy(tenant, portfolio_id, ticker):
            db.add(Transaction(
                workspace_id=tenant.workspace_id, portfolio_id=portfolio_id,
                ticker=ticker, name=ticker, type="buy", shares=5.0, price=10.0,
                currency="USD", date=date(2024, 2, 1), source="manual",
            ))

        buy(matrix_tenants.alice, matrix_tenants.alice.portfolio_id, "ALCA")
        buy(matrix_tenants.alice, alice_second.id, "ALCB")
        buy(matrix_tenants.bob, matrix_tenants.bob.portfolio_id, "BOBX")
        db.commit()
    return matrix_tenants


def _stub_market_data():
    return (
        patch("market_data.get_infos", return_value={}),
        patch(
            "routers.portfolio._fetch_price_and_info",
            side_effect=lambda ticker: (10.0, ticker, "USD"),
        ),
        patch("routers.portfolio._live_fx_to_czk", return_value=20.0),
        patch("routers.portfolio.yf.download", return_value=pd.DataFrame()),
    )


@pytest.mark.xfail(strict=True, reason="enabled by Task 3 (holdings moves to the scope)")
def test_alice_all_never_includes_bob(
    matrix_client: TestClient, combined_tenants: MatrixTenants,
):
    stubs = _stub_market_data()
    with stubs[0], stubs[1], stubs[2], stubs[3]:
        response = matrix_client.get(
            "/api/portfolio/holdings", params={"portfolio_id": "all"},
        )

    assert response.status_code == 200, response.text
    holdings = {row["ticker"]: row for row in response.json()}
    # Both of Alice's portfolios, nothing of Bob's.
    assert {"AAPL", "ALCA", "ALCB"} <= set(holdings)
    assert "BOBX" not in holdings
    assert "BOBX" not in response.text
    # Bob also holds 10 AAPL; it must not be merged into Alice's 10.
    assert holdings["AAPL"]["shares"] == pytest.approx(10.0)


def test_scope_dependency_resolves_only_alices_portfolios(
    postgres_engine: Engine, combined_tenants: MatrixTenants,
):
    """The dependency itself, which does not need Task 3: `all` is Alice's two
    portfolios, never Bob's, and Bob's workspace header is refused."""
    from fastapi import Depends
    from tenancy import PortfolioScope, require_portfolio_scope

    app = _matrix_app(postgres_engine)

    @app.get("/api/_scope-probe")
    def probe(scope: PortfolioScope = Depends(require_portfolio_scope)):
        return {
            "combined": scope.is_combined,
            "names": [p.name for p in scope.portfolios],
            "portfolios": [str(p.public_id) for p in scope.portfolios],
        }

    with TestClient(
        app,
        headers={"X-Workspace-ID": str(combined_tenants.alice.workspace_public_id)},
    ) as client:
        client.cookies.set("portfyl_session", combined_tenants.session_token)
        combined = client.get("/api/_scope-probe", params={"portfolio_id": "all"})
        bobs_portfolio = client.get(
            "/api/_scope-probe",
            params={"portfolio_id": str(combined_tenants.bob.portfolio_public_id)},
        )
        forged = client.get(
            "/api/_scope-probe",
            params={"portfolio_id": "all"},
            headers={"X-Workspace-ID": str(combined_tenants.bob.workspace_public_id)},
        )

    assert combined.status_code == 200, combined.text
    body = combined.json()
    assert body["combined"] is True
    assert body["names"] == ["Alice portfolio", "Alice second"]
    assert str(combined_tenants.bob.portfolio_public_id) not in body["portfolios"]
    assert bobs_portfolio.status_code == FOREIGN_STATUS
    assert bobs_portfolio.json() == {"code": "resource_not_found"}
    assert forged.status_code == FOREIGN_STATUS
    assert forged.json() == {"code": "resource_not_found"}


def test_all_with_bobs_workspace_header_is_the_foreign_status(
    matrix_client: TestClient, combined_tenants: MatrixTenants,
):
    """A forged X-Workspace-ID is stopped by the membership check before `all`
    is ever resolved, so it cannot name Bob's portfolios."""
    forged = {"X-Workspace-ID": str(combined_tenants.bob.workspace_public_id)}

    foreign = matrix_client.get(
        "/api/portfolio/holdings", params={"portfolio_id": "all"}, headers=forged,
    )
    random_foreign = matrix_client.get(
        "/api/portfolio/holdings",
        params={"portfolio_id": str(combined_tenants.ids["random"])},
        headers=forged,
    )

    assert foreign.status_code == FOREIGN_STATUS
    assert foreign.json() == {"code": "resource_not_found"}
    assert foreign.status_code == random_foreign.status_code
    assert foreign.json() == random_foreign.json()
    assert "BOBX" not in foreign.text


def test_all_on_a_write_is_400_and_writes_nothing(
    postgres_engine: Engine, matrix_client: TestClient, combined_tenants: MatrixTenants,
):
    def count() -> int:
        with Session(postgres_engine) as db:
            return len(db.scalars(select(Transaction)).all())

    before = count()

    response = matrix_client.post(
        "/api/portfolio/transactions",
        params={"portfolio_id": "all"},
        json={
            "ticker": "ZZZZ", "type": "buy", "shares": 1, "price": 1,
            "currency": "USD", "date": "2024-03-01",
        },
    )

    assert response.status_code == 400, response.text
    assert response.json() == {"code": "combined_view_unsupported"}
    assert count() == before
