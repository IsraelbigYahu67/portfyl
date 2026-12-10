"""GET/PUT /api/settings/email-preferences (roadmap W10, item 182).

The real settings router runs in a mini-app wired like main.py (router-level
`csrf_guard` + `get_request_context`), against the in-memory SQLite session.
`email_preferences` is user-scoped with no RLS, so isolation between two users
rests on the `user_id` predicate in the code, which these tests pin down."""
from __future__ import annotations

from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select

import tenancy
from auth import SESSION_COOKIE_NAME, create_session, derive_csrf_token
from database import get_db
from models import AuditLog, EmailPreference, Membership, User, Workspace
from routers import settings as settings_router
from tenancy import RequestContextError, csrf_guard, get_request_context, request_context_error_handler

URL = "/api/settings/email-preferences"
OFF = {"lifecycle_emails": False, "product_updates": False}


@pytest.fixture(autouse=True)
def _no_rls(monkeypatch):
    monkeypatch.setattr(tenancy, "set_rls_context", lambda *a, **k: None)


@pytest.fixture
def client(db_session):
    app = FastAPI()
    app.add_exception_handler(RequestContextError, request_context_error_handler)
    app.include_router(
        settings_router.router,
        prefix="/api",
        dependencies=[Depends(csrf_guard), Depends(get_request_context)],
    )
    app.dependency_overrides[get_db] = lambda: db_session
    return TestClient(app)


def make_user(db) -> User:
    user = User(id=uuid4(), firebase_uid=f"fb-{uuid4()}", email=f"{uuid4()}@example.com")
    workspace = Workspace(id=uuid4(), name="WS")
    db.add_all([user, workspace])
    db.flush()
    db.add(Membership(user_id=user.id, workspace_id=workspace.id, role="owner", status="active"))
    db.flush()
    return user


def act_as(client: TestClient, db, user: User) -> dict:
    """Send this user's session cookie from now on; returns the CSRF header."""
    token = create_session(db, user.id).raw_token
    client.cookies.clear()
    client.cookies.set(SESSION_COOKIE_NAME, token)
    return {"X-CSRF-Token": derive_csrf_token(token)}


def rows(db, user):
    return db.scalars(select(EmailPreference).where(EmailPreference.user_id == user.id)).all()


def audits(db, user):
    return db.scalars(
        select(AuditLog)
        .where(
            AuditLog.actor_user_id == user.id,
            AuditLog.action == "settings.email_preferences.updated",
        )
    ).all()


@pytest.fixture
def me(db_session, test_user, test_workspace, test_membership, client):
    """The conftest user, signed in; yields (user, csrf headers)."""
    return test_user, act_as(client, db_session, test_user)


def test_authentication_is_required(client):
    assert client.get(URL).status_code == 401
    assert client.put(URL, json=OFF).status_code == 401


def test_get_defaults_to_both_off_and_writes_nothing(db_session, me, client):
    user, _csrf = me
    response = client.get(URL)
    assert response.status_code == 200
    assert response.json() == OFF
    assert rows(db_session, user) == []


def test_put_without_csrf_token_is_403_and_changes_nothing(db_session, me, client):
    user, _csrf = me
    body = {"lifecycle_emails": True, "product_updates": True}
    assert client.put(URL, json=body).status_code == 403
    assert client.put(URL, json=body, headers={"X-CSRF-Token": "wrong"}).status_code == 403
    assert rows(db_session, user) == []
    assert client.get(URL).json() == OFF


def test_put_creates_the_row_then_updates_the_same_row(db_session, me, client):
    user, csrf = me

    first = client.put(URL, json={"lifecycle_emails": True, "product_updates": False}, headers=csrf)
    assert first.status_code == 200
    assert first.json() == {"lifecycle_emails": True, "product_updates": False}
    assert len(rows(db_session, user)) == 1

    second = client.put(URL, json={"lifecycle_emails": True, "product_updates": True}, headers=csrf)
    assert second.json() == {"lifecycle_emails": True, "product_updates": True}
    (row,) = rows(db_session, user)
    assert (row.lifecycle_emails, row.product_updates) == (True, True)
    assert client.get(URL).json() == {"lifecycle_emails": True, "product_updates": True}

    assert client.put(URL, json=OFF, headers=csrf).json() == OFF
    assert len(rows(db_session, user)) == 1


def test_put_is_idempotent_and_audits_only_real_changes(db_session, me, client):
    user, csrf = me
    body = {"lifecycle_emails": True, "product_updates": False}
    assert client.put(URL, json=body, headers=csrf).status_code == 200
    assert client.put(URL, json=body, headers=csrf).json() == body
    assert len(rows(db_session, user)) == 1
    assert len(audits(db_session, user)) == 1


def test_audit_row_has_old_and_new_booleans_and_no_email(db_session, me, client):
    user, csrf = me
    client.put(URL, json={"lifecycle_emails": True, "product_updates": False}, headers=csrf)
    client.put(URL, json={"lifecycle_emails": True, "product_updates": True}, headers=csrf)

    # Created within the same instant, so order them by their content.
    created, changed = sorted(audits(db_session, user), key=lambda row: row.event_metadata["new"]["product_updates"])
    assert created.event_metadata == {
        "old": OFF,
        "new": {"lifecycle_emails": True, "product_updates": False},
    }
    assert changed.event_metadata == {
        "old": {"lifecycle_emails": True, "product_updates": False},
        "new": {"lifecycle_emails": True, "product_updates": True},
    }
    for row in (created, changed):
        assert row.workspace_id is None  # a personal event, like the other account events
        assert row.target_type == "user" and row.target_id == str(user.id)
        assert user.email not in str(row.event_metadata)
        assert "@" not in str(row.event_metadata)


def test_two_users_never_see_or_change_each_others_preferences(db_session, client):
    alice, bob = make_user(db_session), make_user(db_session)
    alice_csrf = act_as(client, db_session, alice)
    client.put(URL, json={"lifecycle_emails": True, "product_updates": True}, headers=alice_csrf)

    bob_csrf = act_as(client, db_session, bob)
    assert client.get(URL).json() == OFF
    client.put(URL, json={"lifecycle_emails": False, "product_updates": True}, headers=bob_csrf)

    act_as(client, db_session, alice)
    assert client.get(URL).json() == {"lifecycle_emails": True, "product_updates": True}
    act_as(client, db_session, bob)
    assert client.get(URL).json() == {"lifecycle_emails": False, "product_updates": True}
    assert db_session.scalar(select(func.count()).select_from(EmailPreference)) == 2
    assert len(audits(db_session, alice)) == 1 and len(audits(db_session, bob)) == 1


@pytest.mark.parametrize(
    "body",
    [
        {"lifecycle_emails": True, "product_updates": True, "email": "x@example.com"},
        {"lifecycle_emails": True, "product_updates": True, "user_id": "someone-else"},
        {"lifecycle_emails": True},
        {"product_updates": True},
        {},
        {"lifecycle_emails": "yes", "product_updates": False},
        {"lifecycle_emails": 1, "product_updates": 0},
        {"lifecycle_emails": None, "product_updates": False},
        [True, True],
    ],
)
def test_invalid_bodies_are_rejected_and_change_nothing(db_session, me, client, body):
    user, csrf = me
    assert client.put(URL, json=body, headers=csrf).status_code == 422
    assert rows(db_session, user) == []
    assert audits(db_session, user) == []
