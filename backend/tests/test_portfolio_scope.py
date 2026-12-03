"""The combined-portfolio scope dependency (`portfolio_id=all`).

`require_portfolio_scope` is the read-side dependency: a portfolio id gives
exactly what `require_portfolio` gives, and the literal `all` gives every
active portfolio of the workspace. `require_portfolio` itself must refuse
`all`, so a write fired from the combined view can never land in some default
portfolio.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from fastapi import Depends, FastAPI, Query
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from database import get_db
from models import Portfolio, Workspace
from portfolio_activation import set_pending_portfolio
from tenancy import (
    COMBINED_PORTFOLIO_ID,
    PortfolioScope,
    RequestContextError,
    get_request_context,
    request_context_error_handler,
    require_portfolio,
    require_portfolio_scope,
)


def _add_portfolio(db, workspace, name, *, is_default=False, age_days=0):
    portfolio = Portfolio(
        workspace_id=workspace.id,
        name=name,
        is_default=is_default,
        created_at=datetime(2025, 1, 1, tzinfo=timezone.utc) + timedelta(days=age_days),
    )
    db.add(portfolio)
    db.commit()
    db.refresh(portfolio)
    return portfolio


@pytest.fixture
def three_portfolios(db_session, test_workspace):
    """A (default), B, and C, which is still pending its first import."""
    a = _add_portfolio(db_session, test_workspace, "A", is_default=True, age_days=0)
    b = _add_portfolio(db_session, test_workspace, "B", age_days=1)
    c = _add_portfolio(db_session, test_workspace, "C", age_days=2)
    set_pending_portfolio(db_session, c)
    db_session.commit()
    return a, b, c


def test_sentinel_is_the_literal_all():
    assert COMBINED_PORTFOLIO_ID == "all"


def test_scope_all_returns_active_portfolios(db_session, request_context, three_portfolios):
    a, b, _pending = three_portfolios

    scope = require_portfolio_scope("all", request_context, db_session)

    assert [p.id for p in scope.portfolios] == [a.id, b.id]
    assert scope.ids == (a.id, b.id)
    assert scope.is_combined is True
    assert scope.single is None
    assert scope.workspace_id == request_context.workspace.id


def test_scope_all_orders_default_first(db_session, request_context, test_workspace):
    older = _add_portfolio(db_session, test_workspace, "Older", age_days=0)
    default = _add_portfolio(db_session, test_workspace, "Default", is_default=True, age_days=5)

    scope = require_portfolio_scope("all", request_context, db_session)

    assert [p.id for p in scope.portfolios] == [default.id, older.id]


def test_scope_all_never_includes_another_workspace(
    db_session, request_context, three_portfolios
):
    other = Workspace(name="Someone else")
    db_session.add(other)
    db_session.flush()
    foreign = _add_portfolio(db_session, other, "Foreign", is_default=True)

    scope = require_portfolio_scope("all", request_context, db_session)

    assert foreign.id not in scope.ids
    assert all(p.workspace_id == request_context.workspace.id for p in scope.portfolios)


def test_scope_all_without_portfolios_is_404(db_session, request_context):
    with pytest.raises(RequestContextError) as excinfo:
        require_portfolio_scope("all", request_context, db_session)

    assert excinfo.value.status_code == 404
    assert excinfo.value.code == "resource_not_found"


def test_scope_all_with_only_a_pending_portfolio_is_404(
    db_session, request_context, test_workspace
):
    only = _add_portfolio(db_session, test_workspace, "Only", is_default=True)
    set_pending_portfolio(db_session, only)
    db_session.commit()

    with pytest.raises(RequestContextError) as excinfo:
        require_portfolio_scope("all", request_context, db_session)

    assert excinfo.value.status_code == 404


def test_scope_uuid_matches_require_portfolio(db_session, request_context, three_portfolios):
    _a, b, _c = three_portfolios

    scope = require_portfolio_scope(str(b.public_id), request_context, db_session)
    expected = require_portfolio(b.public_id, request_context, db_session)

    assert scope.single is not None
    assert scope.single.id == expected.id == b.id
    assert scope.is_combined is False
    assert scope.ids == (b.id,)
    assert scope.portfolios == (b,)
    assert scope.workspace_id == request_context.workspace.id


def test_scope_foreign_uuid_is_404(db_session, request_context, three_portfolios):
    other = Workspace(name="Someone else")
    db_session.add(other)
    db_session.flush()
    foreign = _add_portfolio(db_session, other, "Foreign", is_default=True)

    with pytest.raises(RequestContextError) as excinfo:
        require_portfolio_scope(str(foreign.public_id), request_context, db_session)

    assert excinfo.value.status_code == 404
    assert excinfo.value.code == "resource_not_found"


def test_scope_none_falls_back_to_default(db_session, request_context, three_portfolios):
    a, _b, _c = three_portfolios

    scope = require_portfolio_scope(None, request_context, db_session)

    assert scope.single is not None
    assert scope.single.id == a.id
    assert scope.is_combined is False


def test_require_portfolio_rejects_all(db_session, request_context, three_portfolios):
    with pytest.raises(RequestContextError) as excinfo:
        require_portfolio("all", request_context, db_session)

    assert excinfo.value.status_code == 400
    assert excinfo.value.code == "combined_view_unsupported"


def test_require_portfolio_still_accepts_a_uuid_object(
    db_session, request_context, three_portfolios
):
    """Existing callers pass a UUID; the str | None widening must not break them."""
    _a, b, _c = three_portfolios

    assert require_portfolio(b.public_id, request_context, db_session).id == b.id
    assert require_portfolio(str(b.public_id), request_context, db_session).id == b.id


# --- over HTTP ---------------------------------------------------------------


def _http_app(db_session, request_context) -> FastAPI:
    app = FastAPI()
    app.add_exception_handler(RequestContextError, request_context_error_handler)
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_request_context] = lambda: request_context

    @app.get("/single")
    def single(portfolio: Portfolio = Depends(require_portfolio)):
        return {"id": str(portfolio.public_id)}

    @app.get("/scope")
    def scope(scope: PortfolioScope = Depends(require_portfolio_scope)):
        return {
            "ids": [str(p.public_id) for p in scope.portfolios],
            "combined": scope.is_combined,
        }

    # What the dependency looked like before it accepted "all": FastAPI's own
    # UUID validation. The new code must answer garbage exactly like this.
    @app.get("/reference")
    def reference(portfolio_id: UUID | None = Query(None)):
        return {}

    return app


@pytest.mark.parametrize("garbage", ["nope", "1", "ALL", "all ", "12345678-1234"])
@pytest.mark.parametrize("route", ["/single", "/scope"])
def test_garbage_portfolio_id_is_answered_like_today(
    db_session, request_context, three_portfolios, route, garbage
):
    with TestClient(_http_app(db_session, request_context)) as client:
        expected = client.get("/reference", params={"portfolio_id": garbage})
        actual = client.get(route, params={"portfolio_id": garbage})

    assert expected.status_code == 422
    assert actual.status_code == expected.status_code
    assert actual.json() == expected.json()


def test_all_over_http(db_session, request_context, three_portfolios):
    a, b, _c = three_portfolios

    with TestClient(_http_app(db_session, request_context)) as client:
        scope = client.get("/scope", params={"portfolio_id": "all"})
        single = client.get("/single", params={"portfolio_id": "all"})

    assert scope.status_code == 200
    assert scope.json() == {
        "ids": [str(a.public_id), str(b.public_id)],
        "combined": True,
    }
    assert single.status_code == 400
    assert single.json() == {"code": "combined_view_unsupported"}


# --- every write route refuses `all` ----------------------------------------

_WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _all_api_routes(routes):
    for route in routes:
        if isinstance(route, APIRoute):
            yield route
        included = getattr(route, "original_router", None)  # an include_router()
        if included is not None:
            yield from _all_api_routes(included.routes)


def _dependency_calls(dependant):
    for sub in dependant.dependencies:
        yield sub.call
        yield from _dependency_calls(sub)


def _write_routes_using_require_portfolio():
    import main

    found = []
    for route in _all_api_routes(main.app.routes):
        if require_portfolio not in set(_dependency_calls(route.dependant)):
            continue
        # Newer FastAPI keeps an included router's own path (no prefix);
        # main.py mounts every one of them under /api.
        path = route.path if route.path.startswith("/api/") else f"/api{route.path}"
        for method in sorted(route.methods & _WRITE_METHODS):
            found.append((method, path))
    return sorted(set(found))


_WRITE_ROUTES = _write_routes_using_require_portfolio()


def _fill_path(path: str) -> str:
    path = path.replace(":uuid", "")
    out = path
    while "{" in out:
        start = out.index("{")
        end = out.index("}", start)
        out = out[:start] + str(uuid4()) + out[end + 1:]
    return out


def test_the_write_route_discovery_finds_the_known_writes():
    """Guards the parametrised test below against silently testing nothing."""
    routes = set(_WRITE_ROUTES)
    assert ("POST", "/api/portfolio/transactions") in routes
    assert ("DELETE", "/api/portfolio/transactions/{txn_id}") in routes
    assert ("PUT", "/api/notes/transaction/{transaction_id}") in routes
    assert ("POST", "/api/cash") in routes
    assert ("PUT", "/api/cash/interest-rates") in routes
    assert ("POST", "/api/portfolio/import-csv/commit") in routes
    assert len(routes) >= 30


@pytest.mark.parametrize(
    "method,path", _WRITE_ROUTES, ids=[f"{m} {p}" for m, p in _WRITE_ROUTES]
)
def test_write_routes_reject_all(
    method, path, db_session, request_context, three_portfolios
):
    import main

    # No session cookie and no lifespan: only the dependencies run, with the
    # request context and the database stubbed out.
    main.app.dependency_overrides[get_db] = lambda: db_session
    main.app.dependency_overrides[get_request_context] = lambda: request_context
    try:
        client = TestClient(main.app, raise_server_exceptions=False)
        response = client.request(
            method, _fill_path(path), params={"portfolio_id": "all"}
        )
    finally:
        main.app.dependency_overrides.pop(get_db, None)
        main.app.dependency_overrides.pop(get_request_context, None)

    assert response.status_code == 400, response.text
    assert response.json() == {"code": "combined_view_unsupported"}
