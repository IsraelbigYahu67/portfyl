"""The daily cleanup pass runs the four time-limit clean-ups.

Stripe receipts (180 days), audit-log User-Agents (90 days), finished beta
invites (90 days) and stale unverified Firebase accounts (30 days). Each runs on its own: one failing never
stops the others, and none of them fails the pass.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest

import jobs
from jobs import account_deletion_cleanup_pass
from models import BetaInvite, StripeEvent

NOW = datetime(2026, 12, 6, 3, 17, tzinfo=timezone.utc)
_QUIET_SUMMARY = {
    "scanned": 0, "purged": 0, "not_due": 0, "shared": 0, "invalid": 0, "errors": 0,
}
_EMPTY_FIREBASE = {"listed": 0, "eligible": 0, "deleted": 0, "errors": 0}


def _run(coro):
    return asyncio.run(coro)


@pytest.fixture
def steps(monkeypatch):
    """Stub the unrelated parts of the pass and record the four new calls."""
    monkeypatch.setattr(
        "account_deletion.purge_due_workspace_deletions",
        Mock(return_value=dict(_QUIET_SUMMARY)),
    )
    purge_events = Mock(return_value=0)
    purge_audit = Mock(return_value=0)
    purge_invites = Mock(return_value=0)
    firebase = Mock(return_value=dict(_EMPTY_FIREBASE))
    monkeypatch.setattr("retention.purge_stripe_events", purge_events)
    monkeypatch.setattr("retention.purge_audit_user_agents", purge_audit)
    monkeypatch.setattr("retention.purge_beta_invites", purge_invites)
    monkeypatch.setattr(
        "firebase_unverified_cleanup.cleanup_unverified_firebase_users", firebase
    )
    monkeypatch.setenv("PORTFYL_EDITION", "cloud")
    monkeypatch.delenv(jobs.FIREBASE_UNVERIFIED_CLEANUP_ENV, raising=False)
    return {
        "events": purge_events,
        "audit": purge_audit,
        "invites": purge_invites,
        "firebase": firebase,
    }


def _pass(db_session, **kwargs):
    return _run(
        account_deletion_cleanup_pass(
            db_session, now=NOW, identity_admin=object(), **kwargs
        )
    )


def test_pass_calls_all_four_and_reports_the_counts(db_session, steps):
    steps["events"].return_value = 4
    steps["audit"].return_value = 7
    steps["invites"].return_value = 2
    steps["firebase"].return_value = {"listed": 9, "eligible": 3, "deleted": 0, "errors": 0}
    admin = object()

    result = _pass(db_session, firebase_user_admin=admin)

    steps["events"].assert_called_once_with(db_session, now=NOW)
    steps["audit"].assert_called_once_with(db_session, now=NOW)
    steps["invites"].assert_called_once_with(db_session, now=NOW)
    steps["firebase"].assert_called_once_with(
        db_session, now=NOW, admin=admin, dry_run=True
    )
    assert result == [{
        "stripe_events_purged": 4,
        "audit_user_agents_stripped": 7,
        "beta_invites_purged": 2,
        "firebase_unverified_eligible": 3,
    }]


def test_pass_without_any_work_keeps_the_empty_result(db_session, steps):
    assert _pass(db_session) == []


@pytest.mark.parametrize("failing", ["events", "audit", "invites", "firebase"])
def test_one_failing_step_does_not_stop_the_others(db_session, steps, failing):
    steps[failing].side_effect = RuntimeError("boom with secret@example.com")

    result = _pass(db_session)  # must not raise

    for name, mock in steps.items():
        assert mock.call_count == 1, name
    assert result == []


def test_a_failure_is_logged_by_class_only(db_session, steps, caplog):
    steps["audit"].side_effect = RuntimeError("secret@example.com")

    with caplog.at_level("WARNING", logger="portfyl.jobs"):
        _pass(db_session)

    text = caplog.text
    assert "RuntimeError" in text
    assert "secret@example.com" not in text


def test_each_purge_commits_before_the_next_step(db_session, steps):
    order = []
    real_commit = db_session.commit

    def spy_commit():
        order.append("commit")
        real_commit()

    db_session.commit = spy_commit
    steps["events"].side_effect = lambda *a, **k: order.append("events") or 0
    steps["audit"].side_effect = lambda *a, **k: order.append("audit") or 0
    steps["invites"].side_effect = lambda *a, **k: order.append("invites") or 0
    steps["firebase"].side_effect = (
        lambda *a, **k: order.append("firebase") or dict(_EMPTY_FIREBASE)
    )

    _pass(db_session)

    tail = order[order.index("events"):]
    assert tail == [
        "events", "commit", "audit", "commit", "invites", "commit", "firebase",
    ]


def test_default_mode_is_a_dry_run(db_session, steps):
    _pass(db_session)

    assert steps["firebase"].call_args.kwargs["dry_run"] is True


def test_mode_on_really_deletes(db_session, steps, monkeypatch):
    monkeypatch.setenv(jobs.FIREBASE_UNVERIFIED_CLEANUP_ENV, "on")
    steps["firebase"].return_value = {"listed": 5, "eligible": 2, "deleted": 2, "errors": 0}

    result = _pass(db_session)

    assert steps["firebase"].call_args.kwargs["dry_run"] is False
    assert result == [{"firebase_unverified_eligible": 2, "firebase_unverified_deleted": 2}]


def test_mode_off_skips_firebase_but_not_the_database_purges(db_session, steps, monkeypatch):
    monkeypatch.setenv(jobs.FIREBASE_UNVERIFIED_CLEANUP_ENV, "off")

    _pass(db_session)

    steps["firebase"].assert_not_called()
    assert steps["events"].call_count == 1
    assert steps["audit"].call_count == 1
    assert steps["invites"].call_count == 1


def test_an_unknown_mode_falls_back_to_a_dry_run(db_session, steps, monkeypatch):
    monkeypatch.setenv(jobs.FIREBASE_UNVERIFIED_CLEANUP_ENV, "ON!")

    _pass(db_session)

    assert steps["firebase"].call_args.kwargs["dry_run"] is True


def test_mode_values_are_case_and_space_tolerant(monkeypatch):
    monkeypatch.setenv(jobs.FIREBASE_UNVERIFIED_CLEANUP_ENV, "  On ")
    assert jobs._firebase_unverified_cleanup_mode() == "on"
    monkeypatch.setenv(jobs.FIREBASE_UNVERIFIED_CLEANUP_ENV, "")
    assert jobs._firebase_unverified_cleanup_mode() == "dry_run"


def test_local_edition_never_touches_firebase(db_session, steps, monkeypatch):
    monkeypatch.setenv("PORTFYL_EDITION", "local")
    monkeypatch.setenv(jobs.FIREBASE_UNVERIFIED_CLEANUP_ENV, "on")

    _pass(db_session)

    steps["firebase"].assert_not_called()
    assert steps["events"].call_count == 1


def test_an_unset_edition_counts_as_not_cloud(db_session, steps, monkeypatch):
    monkeypatch.delenv("PORTFYL_EDITION", raising=False)

    _pass(db_session)

    steps["firebase"].assert_not_called()


def test_erasure_errors_still_raise_after_the_clean_ups_ran(db_session, steps, monkeypatch):
    monkeypatch.setattr(
        "account_deletion.purge_due_workspace_deletions",
        Mock(return_value={**_QUIET_SUMMARY, "errors": 1}),
    )

    with pytest.raises(RuntimeError, match="1 error"):
        _pass(db_session)

    assert steps["events"].call_count == 1
    assert steps["audit"].call_count == 1
    assert steps["invites"].call_count == 1


def test_real_stripe_event_purge_runs_through_the_pass(db_session, monkeypatch):
    """No stubs for the Stripe step: an old finished receipt really goes."""
    monkeypatch.setattr(
        "account_deletion.purge_due_workspace_deletions",
        Mock(return_value=dict(_QUIET_SUMMARY)),
    )
    monkeypatch.setenv("PORTFYL_EDITION", "local")
    old = NOW - timedelta(days=200)
    db_session.add_all([
        StripeEvent(
            stripe_event_id="evt_old", event_type="invoice.paid",
            status="processed", received_at=old, processed_at=old,
        ),
        StripeEvent(
            stripe_event_id="evt_new", event_type="invoice.paid",
            status="processed", received_at=NOW, processed_at=NOW,
        ),
    ])
    db_session.commit()

    result = _pass(db_session)

    left = {row.stripe_event_id for row in db_session.query(StripeEvent)}
    assert left == {"evt_new"}
    assert result == [{"stripe_events_purged": 1}]


def test_a_failing_invite_purge_is_logged_by_class_only(db_session, steps, caplog):
    steps["invites"].side_effect = RuntimeError("secret@example.com")

    with caplog.at_level("WARNING", logger="portfyl.jobs"):
        result = _pass(db_session)

    assert "beta invites purge failed error=RuntimeError" in caplog.text
    assert "secret@example.com" not in caplog.text
    assert result == []


def test_real_beta_invite_purge_runs_through_the_pass(db_session, monkeypatch):
    """No stubs for the invite step: an old revoked invite really goes."""
    monkeypatch.setattr(
        "account_deletion.purge_due_workspace_deletions",
        Mock(return_value=dict(_QUIET_SUMMARY)),
    )
    monkeypatch.setenv("PORTFYL_EDITION", "local")
    db_session.add_all([
        BetaInvite(
            email="old@example.com", status="revoked",
            revoked_at=NOW - timedelta(days=120),
        ),
        BetaInvite(email="open@example.com", status="invited", expires_at=None),
    ])
    db_session.commit()

    result = _pass(db_session)

    assert {r.email for r in db_session.query(BetaInvite)} == {"open@example.com"}
    assert result == [{"beta_invites_purged": 1}]
