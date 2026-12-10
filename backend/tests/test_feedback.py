"""In-app feedback, POST /api/feedback (roadmap W10, item 185).

Write-only for tenants: the endpoint stores one `feedback_messages` row for the
caller's own workspace and user and answers only {ok, public_id}. The message is
untrusted plain text and never reaches the audit log. Tenant isolation under real
PostgreSQL (forced RLS, Alice/Bob) is covered by tests/postgres/test_feedback_rls.py.
"""

from __future__ import annotations

import json
import uuid
from types import SimpleNamespace
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

import rate_limit
from auth import create_session, resolve_session
from database import get_db
from edition import Edition
from models import AuditLog, FeedbackMessage, Membership, User, Workspace
from rate_limit import (
    RateLimitExceeded,
    RateLimitRule,
    RateLimitUnavailable,
    rate_limit_exceeded_handler,
    rate_limit_unavailable_handler,
)
from routers import feedback as feedback_router
from routers.feedback import FeedbackPayload, create_feedback
from tenancy import (
    RequestContext,
    RequestContextError,
    get_request_context,
    request_context_error_handler,
)


def body(**overrides):
    data = {"category": "idea", "message": "Please add dark mode to the charts."}
    data.update(overrides)
    return data


def post(db, context, **overrides):
    response = create_feedback(FeedbackPayload(**body(**overrides)), db=db, context=context)
    return response


# --- the stored row ---------------------------------------------------------


def test_creates_a_row_for_the_callers_workspace_and_user(db_session, request_context):
    result = post(db_session, request_context, page_path="/dashboard")

    row = db_session.query(FeedbackMessage).one()
    assert row.workspace_id == request_context.workspace.id
    assert row.user_id == request_context.user.id
    assert row.category == "idea"
    assert row.message == "Please add dark mode to the charts."
    assert row.page_path == "/dashboard"
    assert row.status == "new"
    assert row.created_at is not None
    assert result == {"ok": True, "public_id": str(row.public_id)}


def test_answers_only_ok_and_public_id(db_session, request_context):
    result = post(db_session, request_context)
    assert set(result) == {"ok", "public_id"}
    assert result["ok"] is True
    UUID(result["public_id"])


def test_page_path_is_optional(db_session, request_context):
    post(db_session, request_context)
    assert db_session.query(FeedbackMessage).one().page_path is None


def test_message_is_trimmed_and_markup_is_stored_as_plain_text(db_session, request_context):
    post(db_session, request_context, message="  <script>alert(1)</script> & <b>bold</b>\n")
    assert db_session.query(FeedbackMessage).one().message == "<script>alert(1)</script> & <b>bold</b>"


def test_newlines_and_tabs_are_kept(db_session, request_context):
    post(db_session, request_context, message="line one\r\nline two\tindented")
    assert db_session.query(FeedbackMessage).one().message == "line one\nline two\tindented"


def test_two_submissions_make_two_rows(db_session, request_context):
    a = post(db_session, request_context)
    b = post(db_session, request_context)
    assert a["public_id"] != b["public_id"]
    assert db_session.query(FeedbackMessage).count() == 2


def test_every_category_is_accepted(db_session, request_context):
    for category in ("bug", "idea", "question", "other"):
        post(db_session, request_context, category=category)
    assert sorted(r.category for r in db_session.query(FeedbackMessage)) == [
        "bug", "idea", "other", "question",
    ]


def test_a_second_workspace_cannot_be_written_to(db_session, request_context):
    """The caller's workspace comes from the request context, never the body."""
    other_user = User(firebase_uid="bob", email="bob@example.com")
    other_workspace = Workspace(name="Bob")
    db_session.add_all([other_user, other_workspace])
    db_session.flush()

    with pytest.raises(ValidationError):
        FeedbackPayload(**body(workspace_id=str(other_workspace.id)))
    with pytest.raises(ValidationError):
        FeedbackPayload(**body(user_id=str(other_user.id)))

    post(db_session, request_context)
    row = db_session.query(FeedbackMessage).one()
    assert row.workspace_id == request_context.workspace.id != other_workspace.id
    assert row.user_id == request_context.user.id != other_user.id


# --- validation -------------------------------------------------------------


@pytest.mark.parametrize("payload", [
    {"category": "complaint", "message": "x"},
    {"category": "", "message": "x"},
    {"category": "idea", "message": ""},
    {"category": "idea", "message": "   \n\t "},
    {"category": "idea", "message": "x" * 2001},
    {"category": "idea", "message": "a\x00b"},
    {"category": "idea", "message": "a\x1bb"},
    {"category": "idea", "message": "a\x7fb"},
    {"category": "idea", "message": "x", "page_path": "dashboard"},
    {"category": "idea", "message": "x", "page_path": "https://evil.example/"},
    {"category": "idea", "message": "x", "page_path": "//evil.example"},
    {"category": "idea", "message": "x", "page_path": "/" + "a" * 200},
    {"category": "idea", "message": "x", "page_path": "/a\nb"},
    {"category": "idea", "message": "x", "page_path": "/a\x00b"},
    {"category": "idea", "message": "x", "status": "done"},
    {"category": "idea", "message": "x", "created_at": "2020-01-01T00:00:00Z"},
    {"category": "idea", "message": "x", "public_id": str(uuid.uuid4())},
    {"category": "idea", "message": "x", "id": 1},
    {"category": "idea", "message": 5},
    {"message": "x"},
    {"category": "idea"},
])
def test_invalid_payloads_are_rejected(payload):
    with pytest.raises(ValidationError):
        FeedbackPayload(**payload)


def test_limits_are_inclusive(db_session, request_context):
    post(db_session, request_context, message="x")
    post(db_session, request_context, message="x" * 2000, page_path="/" + "a" * 199)
    assert db_session.query(FeedbackMessage).count() == 2


def test_the_limit_counts_characters_not_bytes(db_session, request_context):
    post(db_session, request_context, message="ž" * 2000)
    assert len(db_session.query(FeedbackMessage).one().message) == 2000


# --- audit ------------------------------------------------------------------


def test_audit_entry_has_no_message_text(db_session, request_context):
    secret = "my-very-private-sentence-42"
    result = post(db_session, request_context, message=secret, page_path="/settings")

    entry = db_session.query(AuditLog).filter(AuditLog.action == "feedback.created").one()
    assert entry.actor_user_id == request_context.user.id
    assert entry.workspace_id == request_context.workspace.id
    assert entry.target_type == "feedback"
    assert entry.target_id == result["public_id"]
    assert entry.event_metadata == {"category": "idea"}
    dumped = json.dumps(
        [entry.action, entry.target_type, entry.target_id, entry.event_metadata], default=str,
    )
    assert secret not in dumped


# --- HTTP surface: auth, CSRF, rate limit -----------------------------------


def _app(db_session, *, cloud: bool, request_ctx=None) -> FastAPI:
    app = FastAPI()
    app.state.portfyl_edition = Edition.CLOUD if cloud else Edition.LOCAL
    app.add_exception_handler(RequestContextError, request_context_error_handler)
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
    app.add_exception_handler(RateLimitUnavailable, rate_limit_unavailable_handler)
    app.include_router(feedback_router.router, prefix="/api")
    app.dependency_overrides[get_db] = lambda: db_session
    if request_ctx is not None:
        # The real resolver sets PostgreSQL's RLS context (set_config), which
        # SQLite does not have; the real require_csrf still runs on top of it.
        app.dependency_overrides[get_request_context] = lambda: request_ctx
    return app


def _sign_in(db_session, user, workspace, membership) -> SimpleNamespace:
    """A fresh session for `user` plus the RequestContext the resolver would
    build from it (its own session, so the CSRF token really is checked)."""
    issued = create_session(db_session, user.id)
    db_session.commit()
    auth_session = resolve_session(db_session, issued.raw_token)
    return SimpleNamespace(
        raw_token=issued.raw_token,
        csrf_token=issued.csrf_token,
        ctx=RequestContext(user=user, workspace=workspace, membership=membership, session=auth_session),
    )


@pytest.fixture
def signed_in(db_session, request_context):
    return _sign_in(db_session, request_context.user, request_context.workspace, request_context.membership)


def _client(db_session, issued, *, cloud=False, csrf=True) -> TestClient:
    headers = {"X-CSRF-Token": issued.csrf_token} if csrf else {}
    client = TestClient(_app(db_session, cloud=cloud, request_ctx=issued.ctx), headers=headers)
    client.cookies.set("portfyl_session", issued.raw_token)
    return client


def test_http_post_creates_the_row_and_returns_201(db_session, request_context, signed_in):
    with _client(db_session, signed_in) as client:
        response = client.post("/api/feedback", json=body(page_path="/help"))

    assert response.status_code == 201
    row = db_session.query(FeedbackMessage).one()
    assert response.json() == {"ok": True, "public_id": str(row.public_id)}
    assert row.workspace_id == request_context.workspace.id


def test_http_rejects_unknown_and_privileged_fields(db_session, request_context, signed_in):
    with _client(db_session, signed_in) as client:
        for extra in ({"workspace_id": str(uuid.uuid4())}, {"user_id": str(uuid.uuid4())}, {"status": "done"}):
            response = client.post("/api/feedback", json=body(**extra))
            assert response.status_code == 422
    assert db_session.query(FeedbackMessage).count() == 0


def test_http_validation_error_is_422_and_stores_nothing(db_session, request_context, signed_in):
    with _client(db_session, signed_in) as client:
        assert client.post("/api/feedback", json=body(message="")).status_code == 422
        assert client.post("/api/feedback", json=body(message="a\x00b")).status_code == 422
        assert client.post("/api/feedback", json=body(category="nope")).status_code == 422
    assert db_session.query(FeedbackMessage).count() == 0


def test_http_requires_a_session(db_session, request_context):
    with TestClient(_app(db_session, cloud=False)) as client:
        response = client.post("/api/feedback", json=body())
    assert response.status_code == 401
    assert db_session.query(FeedbackMessage).count() == 0


def test_http_requires_the_csrf_token(db_session, request_context, signed_in):
    with _client(db_session, signed_in, csrf=False) as client:
        response = client.post("/api/feedback", json=body())
    assert response.status_code == 403
    assert response.json() == {"code": "csrf_failed"}
    assert db_session.query(FeedbackMessage).count() == 0


def test_there_is_no_way_to_read_feedback_back(db_session, request_context, signed_in):
    methods = {m for route in feedback_router.router.routes for m in route.methods}
    assert methods == {"POST"}
    with _client(db_session, signed_in) as client:
        assert client.get("/api/feedback").status_code == 405


@pytest.fixture
def limiter(monkeypatch, db_session):
    """consume_rate_limit owns a session and closes it; share the test's one
    (without closing) the way tests/test_rate_limit_routes.py does."""

    class _Shared:
        def __getattr__(self, name):
            return getattr(db_session, name)

        def close(self) -> None:
            pass

    monkeypatch.setattr(rate_limit, "KEY_SECRET", b"test-key-secret")
    monkeypatch.setattr(rate_limit, "SessionLocal", lambda: _Shared())


def test_default_limit_is_five_per_hour_per_user():
    rule = feedback_router.FEEDBACK_RATE_LIMIT
    assert (rule.limit, rule.window_seconds) == (5, 3600)


def test_rate_limit_blocks_the_next_submission_in_cloud(
    db_session, request_context, signed_in, limiter, monkeypatch,
):
    monkeypatch.setattr(
        feedback_router, "FEEDBACK_RATE_LIMIT",
        RateLimitRule(name="feedback", limit=2, window_seconds=3600),
    )
    with _client(db_session, signed_in, cloud=True) as client:
        assert client.post("/api/feedback", json=body()).status_code == 201
        assert client.post("/api/feedback", json=body()).status_code == 201
        third = client.post("/api/feedback", json=body())

    assert third.status_code == 429
    assert third.json() == {"code": "rate_limit_exceeded", "rule": "feedback"}
    assert int(third.headers["Retry-After"]) > 0
    assert db_session.query(FeedbackMessage).count() == 2


def test_rate_limit_is_per_user(db_session, request_context, signed_in, limiter, monkeypatch):
    monkeypatch.setattr(
        feedback_router, "FEEDBACK_RATE_LIMIT",
        RateLimitRule(name="feedback", limit=1, window_seconds=3600),
    )
    other = User(firebase_uid="bob", email="bob@example.com")
    workspace = Workspace(name="Bob")
    db_session.add_all([other, workspace])
    db_session.flush()
    membership = Membership(user_id=other.id, workspace_id=workspace.id, role="owner", status="active")
    db_session.add(membership)
    db_session.flush()
    other_issued = _sign_in(db_session, other, workspace, membership)

    with _client(db_session, signed_in, cloud=True) as alice, _client(db_session, other_issued, cloud=True) as bob:
        assert alice.post("/api/feedback", json=body()).status_code == 201
        assert alice.post("/api/feedback", json=body()).status_code == 429
        assert bob.post("/api/feedback", json=body()).status_code == 201


def test_rate_limit_does_not_apply_in_the_local_edition(
    db_session, request_context, signed_in, limiter, monkeypatch,
):
    monkeypatch.setattr(
        feedback_router, "FEEDBACK_RATE_LIMIT",
        RateLimitRule(name="feedback", limit=1, window_seconds=3600),
    )
    with _client(db_session, signed_in, cloud=False) as client:
        for _ in range(3):
            assert client.post("/api/feedback", json=body()).status_code == 201


def test_a_csrf_failure_does_not_use_up_the_limit(
    db_session, request_context, signed_in, limiter, monkeypatch,
):
    monkeypatch.setattr(
        feedback_router, "FEEDBACK_RATE_LIMIT",
        RateLimitRule(name="feedback", limit=1, window_seconds=3600),
    )
    with _client(db_session, signed_in, cloud=True, csrf=False) as bad:
        assert bad.post("/api/feedback", json=body()).status_code == 403
    with _client(db_session, signed_in, cloud=True) as good:
        assert good.post("/api/feedback", json=body()).status_code == 201


def test_no_new_environment_variable_is_required():
    """The rule is a code default; rate_limit's mandatory env table is unchanged."""
    assert "feedback" not in rate_limit._RULE_ENV_VARS
