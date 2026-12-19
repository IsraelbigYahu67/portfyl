"""Retention passes: stripe_events, audit-log User-Agent and beta_invites purges."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from audit import record_audit_event
from models import AuditLog, BetaInvite, StripeEvent, User
from retention import purge_audit_user_agents, purge_beta_invites, purge_stripe_events

NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)
DAYS = lambda n: timedelta(days=n)  # noqa: E731


def _event(db, name, status, *, received_days=0, processed_days=None):
    row = StripeEvent(
        stripe_event_id=name,
        event_type="customer.subscription.updated",
        status=status,
        received_at=NOW - DAYS(received_days),
        processed_at=None if processed_days is None else NOW - DAYS(processed_days),
    )
    db.add(row)
    db.flush()
    return row


def _remaining(db):
    return {r.stripe_event_id for r in db.query(StripeEvent).all()}


# --- purge_stripe_events -----------------------------------------------------


def test_every_status_older_than_the_cutoff_is_deleted(db_session):
    # Stripe stops redelivering after 30 days, so an open or failed row older
    # than 90 days can never be retried and goes too.
    for status in ("processed", "ignored", "received", "failed", "quarantined"):
        _event(db_session, f"old-{status}", status, received_days=300, processed_days=200)

    assert purge_stripe_events(db_session, now=NOW) == 5
    assert _remaining(db_session) == set()


def test_open_statuses_younger_than_the_cutoff_are_kept(db_session):
    """A row that Stripe may still redeliver and the webhook may still retry stays."""
    for status in ("received", "failed", "quarantined"):
        _event(db_session, f"young-{status}", status, received_days=60, processed_days=None)
    _event(db_session, "old-failed", "failed", received_days=100, processed_days=None)

    assert purge_stripe_events(db_session, now=NOW) == 1
    assert _remaining(db_session) == {"young-received", "young-failed", "young-quarantined"}


def test_cutoff_boundary_is_exclusive(db_session):
    _event(db_session, "exactly", "processed", received_days=400, processed_days=90)
    _event(db_session, "just-over", "processed", received_days=400, processed_days=91)
    _event(db_session, "just-under", "processed", received_days=400, processed_days=89)

    assert purge_stripe_events(db_session, now=NOW) == 1
    assert _remaining(db_session) == {"exactly", "just-under"}


def test_age_falls_back_to_received_at_without_processed_at(db_session):
    _event(db_session, "old-ignored", "ignored", received_days=100, processed_days=None)
    _event(db_session, "new-ignored", "ignored", received_days=10, processed_days=None)

    assert purge_stripe_events(db_session, now=NOW) == 1
    assert _remaining(db_session) == {"new-ignored"}


def test_age_uses_processed_at_not_received_at(db_session):
    # Received long ago but finished recently: still inside the window.
    _event(db_session, "late", "processed", received_days=400, processed_days=5)

    assert purge_stripe_events(db_session, now=NOW) == 0
    assert _remaining(db_session) == {"late"}


def test_custom_older_than(db_session):
    _event(db_session, "a", "processed", received_days=40, processed_days=40)
    _event(db_session, "b", "processed", received_days=10, processed_days=10)

    assert purge_stripe_events(db_session, now=NOW, older_than=DAYS(30)) == 1
    assert _remaining(db_session) == {"b"}


def test_max_rows_deletes_the_oldest_first_and_resumes(db_session):
    for index, age in enumerate((400, 300, 150, 100)):
        _event(db_session, f"e{index}", "processed", received_days=age, processed_days=age)

    assert purge_stripe_events(db_session, now=NOW, max_rows=2) == 2
    assert _remaining(db_session) == {"e2", "e3"}
    assert purge_stripe_events(db_session, now=NOW, max_rows=2) == 2
    assert _remaining(db_session) == set()


def test_stripe_purge_does_not_commit(db_session):
    _event(db_session, "old", "processed", received_days=300, processed_days=300)
    db_session.commit()

    assert purge_stripe_events(db_session, now=NOW) == 1
    db_session.rollback()
    assert _remaining(db_session) == {"old"}


def test_stripe_purge_empty_table_and_bad_max_rows(db_session):
    assert purge_stripe_events(db_session, now=NOW) == 0
    with pytest.raises(ValueError):
        purge_stripe_events(db_session, now=NOW, max_rows=0)


# --- purge_audit_user_agents -------------------------------------------------

RAW_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


@pytest.fixture
def actor(db_session):
    user = User(firebase_uid="audit-actor", email="audit-actor@example.com")
    db_session.add(user)
    db_session.flush()
    return user


def _audit(db, actor, *, days, action="auth.session.created", metadata=None, workspace_id=None):
    row = record_audit_event(
        db,
        actor_user_id=actor.id,
        workspace_id=workspace_id,
        action=action,
        metadata={"user_agent": RAW_UA, "provider": "password"} if metadata is None else metadata,
    )
    row.created_at = NOW - DAYS(days)
    db.flush()
    return row.id


def _metadata(db, row_id):
    db.expire_all()
    return db.get(AuditLog, row_id).event_metadata


def test_old_rows_lose_the_user_agent_and_keep_everything_else(db_session, actor):
    old = _audit(db_session, actor, days=120)

    assert purge_audit_user_agents(db_session, now=NOW) == 1
    assert _metadata(db_session, old) == {"provider": "password"}
    row = db_session.get(AuditLog, old)
    assert row.action == "auth.session.created"
    assert row.actor_user_id == actor.id


def test_recent_rows_and_the_boundary_are_kept(db_session, actor):
    recent = _audit(db_session, actor, days=10)
    edge = _audit(db_session, actor, days=90)
    over = _audit(db_session, actor, days=91)

    assert purge_audit_user_agents(db_session, now=NOW) == 1
    assert "user_agent" in _metadata(db_session, recent)
    assert "user_agent" in _metadata(db_session, edge)
    assert "user_agent" not in _metadata(db_session, over)


def test_a_coarse_stored_value_is_removed_too(db_session, actor):
    old = _audit(
        db_session, actor, days=200, metadata={"user_agent": "Chrome 131 / Windows"}
    )

    assert purge_audit_user_agents(db_session, now=NOW) == 1
    assert _metadata(db_session, old) == {}


def test_rows_without_a_user_agent_and_other_actions_are_untouched(db_session, actor):
    no_ua = _audit(db_session, actor, days=200, metadata={"provider": "password"})
    other = _audit(db_session, actor, days=200, action="credential.changed")

    assert purge_audit_user_agents(db_session, now=NOW) == 0
    assert _metadata(db_session, no_ua) == {"provider": "password"}
    assert _metadata(db_session, other)["user_agent"] == RAW_UA


def test_second_run_is_a_no_op(db_session, actor):
    _audit(db_session, actor, days=200)

    assert purge_audit_user_agents(db_session, now=NOW) == 1
    assert purge_audit_user_agents(db_session, now=NOW) == 0


def test_audit_max_rows_and_resume(db_session, actor):
    ids = [_audit(db_session, actor, days=100 + i) for i in range(3)]

    assert purge_audit_user_agents(db_session, now=NOW, max_rows=2) == 2
    # The two oldest were done first.
    assert "user_agent" in _metadata(db_session, ids[0])
    assert "user_agent" not in _metadata(db_session, ids[1])
    assert "user_agent" not in _metadata(db_session, ids[2])
    assert purge_audit_user_agents(db_session, now=NOW, max_rows=2) == 1


def test_custom_older_than_and_bad_max_rows(db_session, actor):
    row = _audit(db_session, actor, days=20)

    assert purge_audit_user_agents(db_session, now=NOW, older_than=DAYS(30)) == 0
    assert purge_audit_user_agents(db_session, now=NOW, older_than=DAYS(7)) == 1
    assert "user_agent" not in _metadata(db_session, row)
    with pytest.raises(ValueError):
        purge_audit_user_agents(db_session, now=NOW, max_rows=-1)


def test_audit_purge_does_not_commit(db_session, actor):
    row = _audit(db_session, actor, days=200)
    db_session.commit()

    assert purge_audit_user_agents(db_session, now=NOW) == 1
    db_session.rollback()
    assert "user_agent" in _metadata(db_session, row)


# --- purge_beta_invites ------------------------------------------------------


def _invite(db, email, status, *, accepted=None, revoked=None, expires=None, updated=None):
    row = BetaInvite(
        email=email,
        status=status,
        accepted_at=None if accepted is None else NOW - DAYS(accepted),
        revoked_at=None if revoked is None else NOW - DAYS(revoked),
        expires_at=None if expires is None else NOW - DAYS(expires),
    )
    if updated is not None:
        row.updated_at = NOW - DAYS(updated)
    db.add(row)
    db.flush()
    return row


def _emails(db):
    return {r.email for r in db.query(BetaInvite).all()}


def _user(db, email):
    db.add(User(email=email, firebase_uid=f"uid-{email}"))
    db.flush()


def test_revoked_invite_is_deleted_after_30_days_only(db_session):
    _invite(db_session, "old@x.test", "revoked", revoked=31)
    _invite(db_session, "edge@x.test", "revoked", revoked=30)
    _invite(db_session, "new@x.test", "revoked", revoked=29)

    assert purge_beta_invites(db_session, now=NOW) == 1
    assert _emails(db_session) == {"edge@x.test", "new@x.test"}


def test_expired_unused_invite_is_deleted_30_days_after_expiry(db_session):
    _invite(db_session, "old@x.test", "invited", expires=31)
    _invite(db_session, "recent@x.test", "invited", expires=10)

    assert purge_beta_invites(db_session, now=NOW) == 1
    assert _emails(db_session) == {"recent@x.test"}


def test_an_active_invite_is_never_deleted(db_session):
    _invite(db_session, "forever@x.test", "invited", expires=None, updated=500)
    row = _invite(db_session, "future@x.test", "invited")
    row.expires_at = NOW + DAYS(5)
    row.updated_at = NOW - DAYS(500)
    db_session.flush()

    assert purge_beta_invites(db_session, now=NOW) == 0
    assert _emails(db_session) == {"forever@x.test", "future@x.test"}


def test_accepted_invite_without_an_account_is_deleted_after_30_days(db_session):
    _invite(db_session, "gone@x.test", "accepted", accepted=40)
    _invite(db_session, "fresh@x.test", "accepted", accepted=10)

    assert purge_beta_invites(db_session, now=NOW) == 1
    assert _emails(db_session) == {"fresh@x.test"}


def test_accepted_invite_of_a_person_with_an_account_is_kept(db_session):
    """The cloud login needs it on every sign-in; deleting it would lock them out."""
    _invite(db_session, "member@x.test", "accepted", accepted=400)
    _user(db_session, "member@x.test")

    assert purge_beta_invites(db_session, now=NOW) == 0
    assert _emails(db_session) == {"member@x.test"}


def test_revoked_invite_is_deleted_even_when_the_account_exists(db_session):
    _invite(db_session, "banned@x.test", "revoked", accepted=300, revoked=100)
    _user(db_session, "banned@x.test")

    assert purge_beta_invites(db_session, now=NOW) == 1


def test_revoked_at_wins_over_a_stale_accepted_status(db_session):
    _invite(db_session, "odd@x.test", "accepted", accepted=300, revoked=10)

    assert purge_beta_invites(db_session, now=NOW) == 0


def test_missing_timestamp_falls_back_to_updated_at(db_session):
    _invite(db_session, "r@x.test", "revoked", updated=40)
    _invite(db_session, "a@x.test", "accepted", updated=40)
    _invite(db_session, "fresh@x.test", "revoked", updated=5)

    assert purge_beta_invites(db_session, now=NOW) == 2
    assert _emails(db_session) == {"fresh@x.test"}


def test_beta_invite_purge_honours_max_rows_oldest_first(db_session):
    for i, days in enumerate((200, 150, 100)):
        _invite(db_session, f"r{i}@x.test", "revoked", revoked=days)

    assert purge_beta_invites(db_session, now=NOW, max_rows=2) == 2
    assert _emails(db_session) == {"r2@x.test"}
    assert purge_beta_invites(db_session, now=NOW, max_rows=2) == 1
    assert _emails(db_session) == set()


def test_beta_invite_purge_custom_window_and_bad_max_rows(db_session):
    _invite(db_session, "r@x.test", "revoked", revoked=20)

    assert purge_beta_invites(db_session, now=NOW) == 0
    assert purge_beta_invites(db_session, now=NOW, older_than=DAYS(10)) == 1
    with pytest.raises(ValueError):
        purge_beta_invites(db_session, now=NOW, max_rows=0)
