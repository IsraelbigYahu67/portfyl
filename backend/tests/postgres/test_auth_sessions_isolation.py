"""Alice can never list, revoke or mass-revoke Bob's sessions.

`auth_sessions` has no row-level security (the session is resolved before any
tenant context exists), so isolation is the `user_id` predicate in
`routers/auth.py` plus `auth.revoke_session_by_id` / `revoke_other_sessions`.
These tests run the real routes against PostgreSQL as the restricted
`portfyl_runtime` role, so a missing grant would fail here too.
Matrix rows: docs/security/tenant-isolation-matrix.md (`auth-sessions`).
"""
from __future__ import annotations

from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from auth import _digest, SESSION_COOKIE_NAME, create_session, derive_csrf_token
from database import get_db, set_rls_context
from edition import Edition
from models import AuditLog, AuthSession, User
from routers import auth as auth_router

CHROME_WIN = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
SAFARI_IPHONE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
)


class Person:
    def __init__(self, user_id, tokens, session_ids):
        self.user_id = user_id
        self.tokens = tokens          # raw cookie value per session, in order
        self.session_ids = session_ids  # public ids, same order


@pytest.fixture
def people(postgres_engine):
    created: list = []
    out = {}
    with Session(postgres_engine) as db:
        for name, agents in (("alice", (CHROME_WIN, SAFARI_IPHONE)), ("bob", (CHROME_WIN, SAFARI_IPHONE))):
            suffix = uuid4().hex
            user = User(firebase_uid=f"fb-{name}-{suffix}", email=f"{name}-{suffix}@example.com")
            db.add(user)
            db.flush()
            created.append(user.id)
            tokens, ids = [], []
            for agent in agents:
                issued = create_session(db, user.id, user_agent=agent, country="CZ")
                tokens.append(issued.raw_token)
            db.flush()
            rows = {
                r.token_digest: r.id
                for r in db.scalars(select(AuthSession).where(AuthSession.user_id == user.id))
            }
            ids = [str(rows[_digest(t)]) for t in tokens]
            out[name] = Person(user.id, tokens, ids)
        db.commit()
    yield out
    with Session(postgres_engine) as db:
        db.execute(delete(User).where(User.id.in_(created)))
        db.commit()


def _client(postgres_engine, person: Person, session_index: int = 0) -> tuple[TestClient, dict]:
    app = FastAPI()
    app.state.portfyl_edition = Edition.LOCAL
    app.add_exception_handler(auth_router.AuthAPIError, auth_router.auth_api_error_handler)
    app.include_router(auth_router.router, prefix="/api")

    def override_get_db():
        with Session(postgres_engine) as db:
            # The same restricted role the Cloud Run service connects as.
            db.execute(text("SET ROLE portfyl_runtime"))
            try:
                yield db
            finally:
                db.rollback()
                # SET ROLE survives a commit but not a rollback of its own
                # transaction, so RESET ROLE must be committed or the pooled
                # connection keeps the runtime role for the next test.
                db.execute(text("RESET ROLE"))
                db.commit()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)
    token = person.tokens[session_index]
    client.cookies.set(SESSION_COOKIE_NAME, token)
    return client, {"X-CSRF-Token": derive_csrf_token(token)}


def _revoked_at(postgres_engine, session_id: str):
    with Session(postgres_engine) as db:
        return db.scalar(select(AuthSession.revoked_at).where(AuthSession.id == session_id))


def test_alice_lists_only_her_own_sessions(postgres_engine, people):
    alice, bob = people["alice"], people["bob"]
    client, _csrf = _client(postgres_engine, alice)

    response = client.get("/api/auth/sessions")

    assert response.status_code == 200
    ids = [s["id"] for s in response.json()["sessions"]]
    assert sorted(ids) == sorted(alice.session_ids)
    assert not set(ids) & set(bob.session_ids)
    assert response.json()["sessions"][0]["id"] == alice.session_ids[0]
    assert response.json()["sessions"][0]["current"] is True


def test_alice_cannot_revoke_bobs_session_and_it_looks_like_an_unknown_id(postgres_engine, people):
    alice, bob = people["alice"], people["bob"]
    client, csrf = _client(postgres_engine, alice)

    foreign = client.delete(f"/api/auth/sessions/{bob.session_ids[0]}", headers=csrf)
    unknown = client.delete(f"/api/auth/sessions/{uuid4()}", headers=csrf)

    assert foreign.status_code == unknown.status_code == 404
    assert foreign.text == unknown.text == '{"code":"session_not_found"}'
    assert _revoked_at(postgres_engine, bob.session_ids[0]) is None
    # Bob can still use it.
    bob_client, _ = _client(postgres_engine, bob)
    assert bob_client.get("/api/auth/sessions").status_code == 200


def test_alice_revoke_others_never_touches_bob(postgres_engine, people):
    alice, bob = people["alice"], people["bob"]
    client, csrf = _client(postgres_engine, alice)

    response = client.post("/api/auth/sessions/revoke-others", headers=csrf)

    assert response.status_code == 200
    assert response.json() == {"revoked": 1}
    assert _revoked_at(postgres_engine, alice.session_ids[0]) is None
    assert _revoked_at(postgres_engine, alice.session_ids[1]) is not None
    assert all(_revoked_at(postgres_engine, sid) is None for sid in bob.session_ids)


def test_alice_can_revoke_her_own_other_session_under_the_runtime_role(postgres_engine, people):
    alice = people["alice"]
    client, csrf = _client(postgres_engine, alice)

    response = client.delete(f"/api/auth/sessions/{alice.session_ids[1]}", headers=csrf)

    assert response.status_code == 204
    assert _revoked_at(postgres_engine, alice.session_ids[1]) is not None
    with Session(postgres_engine) as db:
        # audit_logs is under forced RLS: read it in Alice's own context.
        set_rls_context(db, user_id=alice.user_id, workspace_id=None)
        audit = db.scalars(
            select(AuditLog).where(
                AuditLog.actor_user_id == alice.user_id,
                AuditLog.action == "auth.session.revoked",
            )
        ).one()
        assert audit.event_metadata == {"current": False}


def test_revoking_the_current_session_ends_it_for_real(postgres_engine, people):
    alice = people["alice"]
    client, csrf = _client(postgres_engine, alice)

    assert client.delete(f"/api/auth/sessions/{alice.session_ids[0]}", headers=csrf).status_code == 204
    client.cookies.set(SESSION_COOKIE_NAME, alice.tokens[0])
    assert client.get("/api/auth/sessions").status_code == 401


def test_the_session_routes_need_a_session_and_a_csrf_token(postgres_engine, people):
    alice, bob = people["alice"], people["bob"]
    client, _csrf = _client(postgres_engine, alice)

    assert client.delete(f"/api/auth/sessions/{alice.session_ids[1]}").status_code == 403
    assert client.post("/api/auth/sessions/revoke-others").status_code == 403
    assert _revoked_at(postgres_engine, alice.session_ids[1]) is None

    client.cookies.clear()
    assert client.get("/api/auth/sessions").status_code == 401
    assert client.delete(f"/api/auth/sessions/{bob.session_ids[0]}").status_code == 401
    assert client.post("/api/auth/sessions/revoke-others").status_code == 401
