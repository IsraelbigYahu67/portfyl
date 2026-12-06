"""A verified e-mail change in Firebase carries over to the Portfyl user.

Settings -> Security lets a password account change its sign-in e-mail
(`verifyBeforeUpdateEmail`). Firebase then reports the new, verified address
for the same UID, and `/auth/session` must accept it instead of answering 401,
end the other sessions, and leave an audit row. Firebase is faked; the route
runs for real against the in-memory SQLite session.
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from auth import create_session
from database import get_db
from edition import Edition
from firebase_identity import IdentityVerificationError, VerifiedIdentity
from models import AuditLog, AuthSession, User
from routers import auth as auth_router

OLD = "jana@example.com"
NEW = "jana.new@example.com"


class Verifier:
    def __init__(self, email=OLD, uid="uid-1", verified=True):
        self.email = email
        self.uid = uid
        self.verified = verified

    def verify_id_token(self, token: str) -> VerifiedIdentity:
        if token != "tok":
            raise IdentityVerificationError("bad token")
        return VerifiedIdentity(
            uid=self.uid, email=self.email, email_verified=self.verified,
            display_name=None, sign_in_provider="password",
        )

    def password_updated_at(self, uid: str):
        return None


@pytest.fixture
def setup(db_session, monkeypatch):
    monkeypatch.setattr(auth_router, "set_rls_context", lambda *a, **k: None)
    verifier = Verifier()
    app = FastAPI()
    app.state.portfyl_edition = Edition.LOCAL
    app.add_exception_handler(auth_router.AuthAPIError, auth_router.auth_api_error_handler)
    app.include_router(auth_router.router, prefix="/api")
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[auth_router.get_identity_verifier] = lambda: verifier
    client = TestClient(app)

    def sign_in():
        return client.post("/api/auth/session", json={"id_token": "tok"})

    assert sign_in().status_code == 201  # creates the user with OLD
    return db_session, verifier, sign_in


def _user(db) -> User:
    db.expire_all()
    return db.scalar(select(User).where(User.firebase_uid == "uid-1"))


def test_a_verified_new_email_for_the_same_uid_is_accepted(setup):
    db, verifier, sign_in = setup
    verifier.email = NEW

    response = sign_in()

    assert response.status_code == 201
    assert response.json()["user"]["email"] == NEW
    assert _user(db).email == NEW


def test_the_email_change_ends_the_other_sessions_and_is_audited(setup):
    db, verifier, sign_in = setup
    user = _user(db)
    other = create_session(db, user.id, user_agent="Other", country=None)
    db.commit()
    verifier.email = NEW

    assert sign_in().status_code == 201

    db.expire_all()
    revoked = db.scalars(select(AuthSession).where(AuthSession.revoked_at.is_not(None))).all()
    assert len(revoked) >= 2  # the first sign-in's session and the extra one
    assert other.raw_token  # session existed
    actions = [row.action for row in db.scalars(select(AuditLog))]
    assert "auth.email_changed" in actions
    # The audit trail never carries either address.
    row = db.scalar(select(AuditLog).where(AuditLog.action == "auth.email_changed"))
    assert OLD not in str(row.event_metadata) and NEW not in str(row.event_metadata)


def test_an_unchanged_email_records_no_change(setup):
    db, _verifier, sign_in = setup

    assert sign_in().status_code == 201

    assert "auth.email_changed" not in [row.action for row in db.scalars(select(AuditLog))]


def test_an_address_that_belongs_to_another_user_is_a_conflict(setup):
    db, verifier, sign_in = setup
    db.add(User(firebase_uid="uid-2", email=NEW))
    db.commit()
    verifier.email = NEW

    response = sign_in()

    assert response.status_code == 409
    assert response.json()["code"] == "identity_conflict"
    assert _user(db).email == OLD


def test_a_disabled_user_still_cannot_sign_in_after_an_email_change(setup):
    from datetime import datetime, timezone

    db, verifier, sign_in = setup
    user = _user(db)
    user.disabled_at = datetime.now(timezone.utc)
    db.commit()
    verifier.email = NEW

    assert sign_in().status_code == 401
    assert _user(db).email == OLD
