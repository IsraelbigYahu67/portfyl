"""Rate limit on the workspace data export, GET /api/settings/account/export.

Ten exports per workspace and hour (cloud edition only), JSON and CSV sharing
one budget. A refused call is answered 429 before the payload is built and
before the `account.data.exported` audit row is written.
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import rate_limit
from database import get_db
from edition import Edition
from models import AuditLog, Membership, User, Workspace
from rate_limit import (
    RateLimitExceeded,
    RateLimitRule,
    RateLimitUnavailable,
    rate_limit_exceeded_handler,
    rate_limit_unavailable_handler,
)
from routers import account as account_router
from tenancy import (
    RequestContext,
    RequestContextError,
    get_request_context,
    request_context_error_handler,
)

EXPORT_PATH = "/api/settings/account/export"
EXPORT_ACTION = "account.data.exported"


def _app(db_session, request_ctx, *, cloud: bool) -> FastAPI:
    app = FastAPI()
    app.state.portfyl_edition = Edition.CLOUD if cloud else Edition.LOCAL
    app.add_exception_handler(RequestContextError, request_context_error_handler)
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
    app.add_exception_handler(RateLimitUnavailable, rate_limit_unavailable_handler)
    app.include_router(account_router.router, prefix="/api/settings")
    app.dependency_overrides[get_db] = lambda: db_session
    # The real resolver sets PostgreSQL's RLS context, which SQLite lacks.
    app.dependency_overrides[get_request_context] = lambda: request_ctx
    return app


def _client(db_session, request_ctx, *, cloud: bool = True) -> TestClient:
    return TestClient(_app(db_session, request_ctx, cloud=cloud))


@pytest.fixture
def limiter(monkeypatch, db_session):
    """consume_rate_limit owns a session and closes it; share the test's one
    (without closing) the way tests/test_feedback.py does."""

    class _Shared:
        def __getattr__(self, name):
            return getattr(db_session, name)

        def close(self) -> None:
            pass

    monkeypatch.setattr(rate_limit, "KEY_SECRET", b"test-key-secret")
    monkeypatch.setattr(rate_limit, "SessionLocal", lambda: _Shared())


@pytest.fixture
def build_calls(monkeypatch):
    """Counts how often the (expensive) payload is really built."""
    calls: list[int] = []
    real = account_router.build_workspace_export

    def counting(*args, **kwargs):
        calls.append(1)
        return real(*args, **kwargs)

    monkeypatch.setattr(account_router, "build_workspace_export", counting)
    return calls


def _exports_audited(db_session) -> int:
    return db_session.query(AuditLog).filter(AuditLog.action == EXPORT_ACTION).count()


def test_default_limit_is_ten_per_hour():
    rule = account_router.EXPORT_RATE_LIMIT
    assert (rule.name, rule.limit, rule.window_seconds) == ("account_export", 10, 3600)


def test_the_eleventh_export_in_the_window_is_refused(
    db_session, request_context, limiter, build_calls,
):
    with _client(db_session, request_context) as client:
        for _ in range(10):
            assert client.get(EXPORT_PATH).status_code == 200
        eleventh = client.get(EXPORT_PATH)

    assert eleventh.status_code == 429
    assert eleventh.json() == {"code": "rate_limit_exceeded", "rule": "account_export"}
    assert int(eleventh.headers["Retry-After"]) > 0
    # Refused before the payload was built and before the audit row was written.
    assert len(build_calls) == 10
    assert _exports_audited(db_session) == 10


def test_json_and_csv_share_one_budget(db_session, request_context, limiter, build_calls):
    with _client(db_session, request_context) as client:
        for _ in range(5):
            assert client.get(EXPORT_PATH).status_code == 200
            assert client.get(EXPORT_PATH, params={"format": "csv"}).status_code == 200
        json_refused = client.get(EXPORT_PATH)
        csv_refused = client.get(EXPORT_PATH, params={"format": "csv"})

    assert json_refused.status_code == 429
    assert csv_refused.status_code == 429
    assert len(build_calls) == 10
    assert _exports_audited(db_session) == 10


def test_a_refused_export_writes_no_audit_row(db_session, request_context, limiter, monkeypatch):
    monkeypatch.setattr(
        account_router, "EXPORT_RATE_LIMIT",
        RateLimitRule(name="account_export", limit=1, window_seconds=3600),
    )
    with _client(db_session, request_context) as client:
        assert client.get(EXPORT_PATH).status_code == 200
        assert _exports_audited(db_session) == 1
        for params in ({}, {"format": "csv"}):
            assert client.get(EXPORT_PATH, params=params).status_code == 429
    assert _exports_audited(db_session) == 1


def test_another_workspace_is_unaffected(db_session, request_context, limiter, monkeypatch):
    monkeypatch.setattr(
        account_router, "EXPORT_RATE_LIMIT",
        RateLimitRule(name="account_export", limit=1, window_seconds=3600),
    )
    bob = User(firebase_uid="bob", email="bob@example.com")
    bob_workspace = Workspace(name="Bob")
    db_session.add_all([bob, bob_workspace])
    db_session.flush()
    bob_membership = Membership(
        user_id=bob.id, workspace_id=bob_workspace.id, role="owner", status="active",
    )
    db_session.add(bob_membership)
    db_session.flush()
    bob_ctx = RequestContext(
        user=bob, workspace=bob_workspace, membership=bob_membership,
        session=request_context.session,
    )

    with _client(db_session, request_context) as alice, _client(db_session, bob_ctx) as bob_client:
        assert alice.get(EXPORT_PATH).status_code == 200
        assert alice.get(EXPORT_PATH).status_code == 429
        assert bob_client.get(EXPORT_PATH).status_code == 200
        assert bob_client.get(EXPORT_PATH, params={"format": "csv"}).status_code == 429


def test_the_budget_belongs_to_the_workspace_not_the_member(
    db_session, request_context, limiter, monkeypatch,
):
    """A second member of the same workspace draws on the same allowance."""
    monkeypatch.setattr(
        account_router, "EXPORT_RATE_LIMIT",
        RateLimitRule(name="account_export", limit=1, window_seconds=3600),
    )
    colleague = User(firebase_uid="carol", email="carol@example.com")
    db_session.add(colleague)
    db_session.flush()
    membership = Membership(
        user_id=colleague.id, workspace_id=request_context.workspace.id,
        role="member", status="active",
    )
    db_session.add(membership)
    db_session.flush()
    colleague_ctx = RequestContext(
        user=colleague, workspace=request_context.workspace, membership=membership,
        session=request_context.session,
    )

    with _client(db_session, request_context) as owner, _client(db_session, colleague_ctx) as member:
        assert owner.get(EXPORT_PATH).status_code == 200
        assert member.get(EXPORT_PATH).status_code == 429


def test_an_invalid_format_does_not_get_around_the_limit(
    db_session, request_context, limiter, monkeypatch,
):
    monkeypatch.setattr(
        account_router, "EXPORT_RATE_LIMIT",
        RateLimitRule(name="account_export", limit=1, window_seconds=3600),
    )
    with _client(db_session, request_context) as client:
        assert client.get(EXPORT_PATH, params={"format": "xml"}).status_code == 422
        assert client.get(EXPORT_PATH).status_code == 429


def test_rate_limit_does_not_apply_in_the_local_edition(
    db_session, request_context, limiter, monkeypatch,
):
    monkeypatch.setattr(
        account_router, "EXPORT_RATE_LIMIT",
        RateLimitRule(name="account_export", limit=1, window_seconds=3600),
    )
    with _client(db_session, request_context, cloud=False) as client:
        for _ in range(3):
            assert client.get(EXPORT_PATH).status_code == 200


def test_no_new_environment_variable_is_required():
    """The rule is a code default; rate_limit's mandatory env table is unchanged."""
    assert "account_export" not in rate_limit._RULE_ENV_VARS
