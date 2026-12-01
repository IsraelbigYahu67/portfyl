"""Session idle timeout, per-session country and targeted revoke helpers."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from sqlalchemy import select

from auth import (
    SESSION_IDLE_TIMEOUT,
    create_session,
    resolve_session,
    revoke_other_sessions,
    revoke_session_by_id,
)
from models import AuthSession, User


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _other_user(db) -> User:
    user = User(
        id=uuid4(),
        firebase_uid=f"firebase-{uuid4()}",
        email=f"{uuid4()}@example.com",
    )
    db.add(user)
    db.flush()
    return user


def _session_row(db, user_id: UUID) -> AuthSession:
    """The user's newest session (call it right after create_session)."""
    return db.scalars(
        select(AuthSession)
        .where(AuthSession.user_id == user_id)
        .order_by(AuthSession.expires_at.desc())
    ).first()


def test_idle_timeout_is_14_days():
    assert SESSION_IDLE_TIMEOUT == timedelta(days=14)


def test_session_idle_longer_than_timeout_is_rejected(db_session, test_user):
    token = create_session(db_session, test_user.id).raw_token
    row = _session_row(db_session, test_user.id)
    row.last_seen_at = _now() - SESSION_IDLE_TIMEOUT - timedelta(minutes=1)
    db_session.flush()

    assert resolve_session(db_session, token) is None


def test_recently_seen_session_is_accepted_and_refreshed(db_session, test_user):
    token = create_session(db_session, test_user.id).raw_token
    row = _session_row(db_session, test_user.id)
    row.last_seen_at = _now() - SESSION_IDLE_TIMEOUT + timedelta(hours=1)
    db_session.flush()

    resolved = resolve_session(db_session, token)

    assert resolved is not None
    assert _now() - resolved.last_seen_at < timedelta(minutes=1)


def test_null_last_seen_falls_back_to_created_at(db_session, test_user):
    token = create_session(db_session, test_user.id).raw_token
    row = _session_row(db_session, test_user.id)
    row.last_seen_at = None
    row.created_at = _now() - SESSION_IDLE_TIMEOUT - timedelta(days=1)
    db_session.flush()

    assert resolve_session(db_session, token) is None

    row.created_at = _now() - timedelta(days=1)
    db_session.flush()

    assert resolve_session(db_session, token) is not None


def test_idle_check_accepts_naive_datetimes(db_session, test_user):
    """SQLite hands timezone-aware columns back naive; treat them as UTC."""
    token = create_session(db_session, test_user.id).raw_token
    row = _session_row(db_session, test_user.id)
    row.last_seen_at = (_now() - timedelta(days=1)).replace(tzinfo=None)
    db_session.flush()

    assert resolve_session(db_session, token) is not None


def test_session_without_any_timestamps_is_not_treated_as_idle(db_session, test_user):
    token = create_session(db_session, test_user.id).raw_token
    row = _session_row(db_session, test_user.id)
    row.last_seen_at = None
    row.created_at = None

    assert resolve_session(db_session, token) is not None


def test_country_is_stored_and_defaults_to_none(db_session, test_user):
    create_session(db_session, test_user.id, user_agent="ua", country="CZ")
    create_session(db_session, test_user.id)
    db_session.flush()

    countries = sorted(
        (c or "")
        for c in db_session.scalars(
            select(AuthSession.country).where(AuthSession.user_id == test_user.id)
        )
    )
    assert countries == ["", "CZ"]


def test_revoke_session_by_id_revokes_only_own_active_session(db_session, test_user):
    create_session(db_session, test_user.id)
    row = _session_row(db_session, test_user.id)

    assert revoke_session_by_id(db_session, test_user.id, row.id) is True
    db_session.refresh(row)
    assert row.revoked_at is not None

    # Already revoked: refuse, and leave the timestamp alone.
    first = row.revoked_at
    assert revoke_session_by_id(db_session, test_user.id, row.id) is False
    db_session.refresh(row)
    assert row.revoked_at == first


def test_revoke_session_by_id_refuses_another_users_session(db_session, test_user):
    other = _other_user(db_session)
    create_session(db_session, other.id)
    victim = _session_row(db_session, other.id)

    assert revoke_session_by_id(db_session, test_user.id, victim.id) is False
    db_session.refresh(victim)
    assert victim.revoked_at is None


def test_revoke_session_by_id_unknown_id(db_session, test_user):
    assert revoke_session_by_id(db_session, test_user.id, uuid4()) is False


def test_revoke_other_sessions_keeps_the_current_one(db_session, test_user):
    other = _other_user(db_session)
    create_session(db_session, other.id)
    bystander = _session_row(db_session, other.id)

    keep_token = create_session(db_session, test_user.id).raw_token
    keep = _session_row(db_session, test_user.id)
    create_session(db_session, test_user.id)
    create_session(db_session, test_user.id)
    db_session.flush()

    assert revoke_other_sessions(db_session, test_user.id, keep.id) == 2

    db_session.refresh(keep)
    db_session.refresh(bystander)
    assert keep.revoked_at is None
    assert bystander.revoked_at is None
    assert resolve_session(db_session, keep_token) is not None
    active = db_session.scalars(
        select(AuthSession).where(
            AuthSession.user_id == test_user.id, AuthSession.revoked_at.is_(None)
        )
    ).all()
    assert [r.id for r in active] == [keep.id]

    # Nothing left to revoke the second time.
    assert revoke_other_sessions(db_session, test_user.id, keep.id) == 0
