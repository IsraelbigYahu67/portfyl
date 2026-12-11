"""An account deleted only in Firebase can sign up again with the same e-mail.

When the owner deletes a Firebase account by hand (Firebase console) the
Portfyl `users` row keeps the old `firebase_uid`. Registering again gives a new
uid for the same verified address, and `/auth/session` used to answer 409
`identity_conflict` forever. Now the exchange asks Firebase Admin whether the
old uid still exists: only a definite "not found" moves the Portfyl user (and
all its data) to the new uid. An existing old identity, a failed lookup or a
verifier that cannot look anything up keeps the 409 (fail closed). Firebase is
faked; the route runs for real against the in-memory SQLite session.
"""
from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from firebase_admin import auth as firebase_auth
from sqlalchemy import select

from auth import create_session
from database import get_db
from edition import Edition
from firebase_identity import (
    FirebaseIdentityVerifier,
    IdentityVerificationError,
    VerifiedIdentity,
)
from models import AuditLog, AuthSession, User
from routers import auth as auth_router

EMAIL = "jana@example.com"
OLD_UID = "uid-old"
NEW_UID = "uid-new"


class Verifier:
    """`/auth/session` fake. `existing` holds the uids Firebase still knows;
    `lookup_error` makes the existence lookup fail."""

    def __init__(self):
        self.uid = OLD_UID
        self.existing = {OLD_UID}
        self.lookup_error: Exception | None = None
        self.lookups: list[str] = []

    def verify_id_token(self, token: str) -> VerifiedIdentity:
        if token != "tok":
            raise IdentityVerificationError("bad token")
        return VerifiedIdentity(
            uid=self.uid, email=EMAIL, email_verified=True,
            display_name=None, sign_in_provider="password",
        )

    def password_updated_at(self, uid: str):
        return None

    def identity_exists(self, uid: str) -> bool:
        self.lookups.append(uid)
        if self.lookup_error is not None:
            raise self.lookup_error
        return uid in self.existing


class VerifierWithoutLookup(Verifier):
    identity_exists = None  # an older/bare verifier: cannot tell


def _client(db_session, monkeypatch, verifier):
    monkeypatch.setattr(auth_router, "set_rls_context", lambda *a, **k: None)
    app = FastAPI()
    app.state.portfyl_edition = Edition.LOCAL
    app.add_exception_handler(auth_router.AuthAPIError, auth_router.auth_api_error_handler)
    app.include_router(auth_router.router, prefix="/api")
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[auth_router.get_identity_verifier] = lambda: verifier
    client = TestClient(app)
    return lambda: client.post("/api/auth/session", json={"id_token": "tok"})


@pytest.fixture
def setup(db_session, monkeypatch):
    verifier = Verifier()
    sign_in = _client(db_session, monkeypatch, verifier)
    assert sign_in().status_code == 201  # the original account, OLD_UID
    original = db_session.scalar(select(User).where(User.email == EMAIL))
    # The owner deletes the account in the Firebase console and registers again.
    verifier.existing = {NEW_UID}
    verifier.uid = NEW_UID
    return db_session, verifier, sign_in, original.id


def _user(db) -> User:
    db.expire_all()
    return db.scalar(select(User).where(User.email == EMAIL))


def _live_sessions(db, user_id) -> int:
    db.expire_all()
    return len(db.scalars(select(AuthSession).where(
        AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None),
    )).all())


def test_a_new_uid_takes_over_when_the_old_firebase_identity_is_gone(setup):
    db, verifier, sign_in, user_id = setup

    response = sign_in()

    assert response.status_code == 201
    assert response.json()["account_created"] is False
    user = _user(db)
    assert user.id == user_id  # same Portfyl user, data kept
    assert user.firebase_uid == NEW_UID
    assert verifier.lookups == [OLD_UID]


def test_the_relink_ends_old_sessions_and_is_audited_without_identifiers(setup):
    db, _verifier, sign_in, user_id = setup
    create_session(db, user_id, user_agent="Old", country=None)
    db.commit()
    assert _live_sessions(db, user_id) == 2  # first sign-in + the extra one

    assert sign_in().status_code == 201

    assert _live_sessions(db, user_id) == 1  # only the new one
    row = db.scalar(
        select(AuditLog).where(AuditLog.action == "auth.identity_relinked")
    )
    assert row is not None
    text = str(row.event_metadata)
    assert OLD_UID not in text and NEW_UID not in text and EMAIL not in text


def test_an_old_identity_that_still_exists_is_a_conflict(setup):
    db, verifier, sign_in, _user_id = setup
    verifier.existing = {OLD_UID, NEW_UID}

    response = sign_in()

    assert response.status_code == 409
    assert response.json()["code"] == "identity_conflict"
    assert _user(db).firebase_uid == OLD_UID


def test_a_failed_lookup_is_a_conflict(setup):
    db, verifier, sign_in, _user_id = setup
    verifier.lookup_error = IdentityVerificationError("firebase down")

    response = sign_in()

    assert response.status_code == 409
    assert _user(db).firebase_uid == OLD_UID


def test_a_verifier_without_the_lookup_is_a_conflict(db_session, monkeypatch):
    verifier = VerifierWithoutLookup()
    sign_in = _client(db_session, monkeypatch, verifier)
    assert sign_in().status_code == 201
    verifier.uid = NEW_UID

    response = sign_in()

    assert response.status_code == 409
    assert _user(db_session).firebase_uid == OLD_UID


def test_a_disabled_user_is_not_relinked(setup):
    db, _verifier, sign_in, _user_id = setup
    user = _user(db)
    user.disabled_at = datetime.now(timezone.utc)
    db.commit()

    response = sign_in()

    assert response.status_code == 401
    assert _user(db).firebase_uid == OLD_UID


def test_a_returning_user_with_the_same_uid_needs_no_lookup(setup):
    _db, verifier, sign_in, _user_id = setup
    assert sign_in().status_code == 201  # relinks once
    verifier.lookups.clear()

    assert sign_in().status_code == 201

    assert verifier.lookups == []


# FirebaseIdentityVerifier.identity_exists


class _LookupAuth:
    def __init__(self, outcome):
        self.outcome = outcome

    def get_user(self, uid: str, *, app: object):
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


def test_identity_exists_is_true_for_a_found_user():
    verifier = FirebaseIdentityVerifier(auth_client=_LookupAuth(object()), app=object())

    assert verifier.identity_exists("uid") is True


def test_identity_exists_is_false_only_for_user_not_found():
    verifier = FirebaseIdentityVerifier(
        auth_client=_LookupAuth(firebase_auth.UserNotFoundError("gone")), app=object()
    )

    assert verifier.identity_exists("uid") is False


def test_identity_exists_raises_when_firebase_cannot_answer():
    verifier = FirebaseIdentityVerifier(
        auth_client=_LookupAuth(RuntimeError("outage")), app=object()
    )

    with pytest.raises(IdentityVerificationError):
        verifier.identity_exists("uid")
