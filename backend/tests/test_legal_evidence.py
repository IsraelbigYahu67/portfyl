"""Legal evidence that survives account deletion (table `legal_evidence`)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select

import os

import legal_acceptance
import legal_evidence
from account_deletion import delete_workspace_now
from firebase_identity import VerifiedIdentity
from models import LegalEvidence, Subscription, TermsAcceptance, User, Workspace
from tests.test_account_deletion import (
    IN_WINDOW,
    NOW,
    RecordingIdentityAdmin,
    RecordingStripe,
    RefundStripe,
    _add_subscription,
    _delete_with_stripe,
)

ENV = {"PORTFYL_TRIAL_FINGERPRINT_KEY": "test-only-trial-fingerprint-key-0000000001"}
YEAR = timedelta(days=365)
THREE_YEARS = timedelta(days=3 * 365)


def _utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _rows(db, kind=None):
    query = select(LegalEvidence).order_by(LegalEvidence.kind)
    if kind:
        query = query.where(LegalEvidence.kind == kind)
    return list(db.scalars(query))


def _accept(db, context, *, now=NOW - timedelta(days=40)):
    legal_acceptance.attach_to_new_user(
        db,
        user_id=context.user.id,
        firebase_uid=context.user.firebase_uid or "uid-evidence",
        accepted_now=True,
        source=legal_acceptance.SOURCE_EMAIL,
        now=now,
    )
    db.commit()


def _delete_plain(db, context):
    return delete_workspace_now(
        db,
        context,
        identity=VerifiedIdentity(
            uid=context.user.firebase_uid,
            email=context.user.email,
            email_verified=True,
            display_name=None,
            authenticated_at=NOW - timedelta(minutes=1),
        ),
        confirmation=context.workspace.name,
        identity_admin=RecordingIdentityAdmin(),
        now=NOW,
    )


# ---------------------------------------------------------------- recording


def test_record_evidence_hashes_the_user_and_keeps_no_identifiers(db_session):
    user_id = uuid4()
    evidence_id = legal_evidence.record_evidence(
        db_session, kind="withdrawal", user_id=user_id, paid=True,
        payload={"amount_cents": 599, "currency": "eur"}, stripe_ref="sub_1",
        now=NOW, env=ENV,
    )
    row = db_session.get(LegalEvidence, evidence_id)
    assert row.subject_ref == legal_evidence.subject_ref(user_id, ENV)
    assert str(user_id) not in row.subject_ref
    assert row.stripe_ref == "sub_1"
    assert _utc(row.expires_at) - _utc(row.created_at) == THREE_YEARS


def test_terms_evidence_starts_without_expiry(db_session):
    legal_evidence.record_evidence(
        db_session, kind="terms_accepted", user_id=uuid4(), paid=False,
        payload={}, stripe_ref=None, now=NOW, env=ENV,
    )
    assert _rows(db_session)[0].expires_at is None


def test_record_evidence_rejects_an_unknown_kind(db_session):
    import pytest

    with pytest.raises(ValueError):
        legal_evidence.record_evidence(
            db_session, kind="other", user_id=uuid4(), paid=False,
            payload={}, stripe_ref=None, now=NOW, env=ENV,
        )


def test_best_effort_never_raises_without_the_fingerprint_key(db_session):
    result = legal_evidence.record_evidence_best_effort(
        db_session, kind="withdrawal", user_id=uuid4(), paid=True,
        payload={}, stripe_ref=None, now=NOW, env={},
    )
    assert result is None
    assert _rows(db_session) == []


# ------------------------------------------------------------- terms accepted


def test_terms_acceptance_survives_account_deletion(db_session, request_context):
    user_id = request_context.user.id
    _accept(db_session, request_context)
    assert [r.kind for r in _rows(db_session)] == ["terms_accepted"]
    assert _rows(db_session)[0].expires_at is None  # the account still exists

    result = _delete_plain(db_session, request_context)
    db_session.commit()

    assert result.account_deleted is True
    assert db_session.get(User, user_id) is None
    assert db_session.scalar(select(TermsAcceptance)) is None
    rows = _rows(db_session)
    assert len(rows) == 1
    row = rows[0]
    assert row.kind == "terms_accepted"
    assert row.payload["terms_version"] == legal_acceptance.LEGAL_TERMS_VERSION
    assert row.payload["privacy_notice_version"] == legal_acceptance.LEGAL_PRIVACY_VERSION
    assert row.payload["age_confirmed"] is True
    assert row.payload["source"] == legal_acceptance.SOURCE_EMAIL
    assert row.paid is False
    assert _utc(row.expires_at) == NOW + YEAR


def test_paid_user_evidence_kept_three_years_after_deletion(db_session, request_context):
    _accept(db_session, request_context)
    _add_subscription(db_session, request_context)  # ordered 30 days ago: no refund

    _delete_with_stripe(db_session, request_context, RecordingStripe(), cancel=True)
    db_session.commit()

    row = _rows(db_session, "terms_accepted")[0]
    assert row.paid is True
    assert _utc(row.expires_at) == NOW + THREE_YEARS


def test_keeping_the_account_does_not_start_the_clock(db_session, request_context):
    """Deleting one of two workspaces leaves the user, so nothing expires."""
    from models import Membership

    _accept(db_session, request_context)
    other = Workspace(name="Second")
    db_session.add(other)
    db_session.flush()
    db_session.add(Membership(
        user_id=request_context.user.id, workspace_id=other.id, role="owner", status="active",
    ))
    db_session.commit()

    result = _delete_plain(db_session, request_context)
    db_session.commit()

    assert result.account_deleted is False
    assert _rows(db_session, "terms_accepted")[0].expires_at is None


# ---------------------------------------------------------------- withdrawal


def test_withdrawal_evidence_written_before_erasure(db_session, request_context):
    user_id = request_context.user.id
    _accept(db_session, request_context)
    _add_subscription(
        db_session, request_context, stripe_subscription_id="sub_w", created_at=IN_WINDOW,
    )

    result = _delete_with_stripe(db_session, request_context, RefundStripe(), cancel=True)
    db_session.commit()

    assert result.refund.refunded is True
    assert db_session.get(User, user_id) is None
    by_kind = {r.kind: r for r in _rows(db_session)}
    assert set(by_kind) == {"terms_accepted", "withdrawal", "refund"}
    withdrawal, refund = by_kind["withdrawal"], by_kind["refund"]
    assert withdrawal.stripe_ref == "sub_w" and refund.stripe_ref == "sub_w"
    assert refund.payload["amount_cents"] == 599
    assert refund.payload["currency"] == "eur"
    assert withdrawal.payload["via"] == "workspace_deletion"
    assert withdrawal.paid is True and refund.paid is True
    assert _utc(withdrawal.expires_at) == NOW + THREE_YEARS
    assert _utc(refund.expires_at) == NOW + THREE_YEARS
    # A person who got money back paid: the acceptance is kept 3 years too.
    assert by_kind["terms_accepted"].paid is True
    assert _utc(by_kind["terms_accepted"].expires_at) == NOW + THREE_YEARS


def test_no_evidence_without_a_withdrawal(db_session, request_context):
    _add_subscription(db_session, request_context)  # after the window
    _delete_with_stripe(db_session, request_context, RecordingStripe(), cancel=True)
    db_session.commit()
    assert _rows(db_session, "withdrawal") == []
    assert _rows(db_session, "refund") == []


# ------------------------------------------------------------ no identifiers


def test_evidence_has_no_personal_identifiers(db_session, request_context):
    email = request_context.user.email
    name = request_context.workspace.name
    _accept(db_session, request_context)
    _add_subscription(
        db_session, request_context, stripe_subscription_id="sub_w", created_at=IN_WINDOW,
    )
    _delete_with_stripe(db_session, request_context, RefundStripe(), cancel=True)
    db_session.commit()

    rows = _rows(db_session)
    assert len(rows) == 3
    for row in rows:
        dump = repr((row.subject_ref, row.stripe_ref, row.payload)).lower()
        assert email.lower() not in dump
        assert "@" not in dump
        assert name.lower() not in dump
        assert str(request_context.user.id) not in dump


# -------------------------------------------------------------------- purge


def test_purge_expired_evidence_keeps_null_and_future(db_session):
    def add(**values):
        db_session.add(LegalEvidence(
            kind="terms_accepted", subject_ref=uuid4().hex, payload={}, paid=False,
            created_at=NOW - timedelta(days=900), **values,
        ))

    add(expires_at=NOW - timedelta(days=1))   # expired: goes
    add(expires_at=None)                      # account still exists: stays
    add(expires_at=NOW + timedelta(days=1))   # not yet: stays
    db_session.commit()

    assert legal_evidence.purge_expired_evidence(db_session, NOW) == 1
    db_session.commit()
    expiries = sorted(
        (r.expires_at is not None, ) for r in _rows(db_session)
    )
    assert len(_rows(db_session)) == 2
    assert expiries == [(False,), (True,)]
    assert legal_evidence.purge_expired_evidence(db_session, NOW) == 0


def test_the_daily_cleanup_job_purges_expired_evidence(db_session, monkeypatch):
    import asyncio
    from unittest.mock import Mock

    from jobs import account_deletion_cleanup_pass

    monkeypatch.setattr(
        "account_deletion.purge_due_workspace_deletions",
        Mock(return_value={
            "scanned": 0, "purged": 0, "not_due": 0, "shared": 0, "invalid": 0, "errors": 0,
        }),
    )
    for expires_at in (NOW - timedelta(days=1), None):
        db_session.add(LegalEvidence(
            kind="terms_accepted", subject_ref=uuid4().hex, payload={}, paid=False,
            created_at=NOW - timedelta(days=900), expires_at=expires_at,
        ))
    db_session.commit()

    asyncio.run(account_deletion_cleanup_pass(db_session, now=NOW, identity_admin=object()))

    assert [r.expires_at for r in _rows(db_session)] == [None]


# ------------------------------------------------------- fix round 1 cases


def test_account_without_evidence_gets_it_from_its_acceptance_row_at_erasure(
    db_session, request_context,
):
    """An account created before the evidence table has only a TermsAcceptance
    row (deleted with the user): the erasure copies it first."""
    db_session.add(TermsAcceptance(
        user_id=request_context.user.id,
        firebase_uid="uid-old",
        terms_version="2026-01-01",
        privacy_notice_version="2026-01-02",
        age_confirmed=True,
        accepted_at=NOW - timedelta(days=400),
        source="email_signup",
    ))
    db_session.commit()
    assert _rows(db_session) == []

    _delete_plain(db_session, request_context)
    db_session.commit()

    rows = _rows(db_session)
    assert len(rows) == 1
    assert rows[0].payload["terms_version"] == "2026-01-01"
    assert rows[0].payload["privacy_notice_version"] == "2026-01-02"
    assert _utc(rows[0].expires_at) == NOW + YEAR
    assert db_session.scalar(select(TermsAcceptance)) is None


def test_erasure_does_not_duplicate_existing_evidence(db_session, request_context):
    _accept(db_session, request_context)
    _delete_plain(db_session, request_context)
    db_session.commit()
    assert len(_rows(db_session, "terms_accepted")) == 1


def test_pending_acceptance_is_copied_to_evidence_when_the_user_is_created(db_session):
    user = User(firebase_uid="uid-pending", email="p@example.com")
    db_session.add(user)
    db_session.flush()
    accepted = NOW - timedelta(hours=2)
    legal_acceptance.record_pending(
        db_session, firebase_uid="uid-pending", now=accepted,
        source=legal_acceptance.SOURCE_EMAIL,
    )

    legal_acceptance.attach_to_new_user(
        db_session, user_id=user.id, firebase_uid="uid-pending",
        accepted_now=False, source=legal_acceptance.SOURCE_EMAIL, now=NOW,
    )

    rows = _rows(db_session, "terms_accepted")
    assert len(rows) == 1
    assert rows[0].subject_ref == legal_evidence.subject_ref(user.id, os.environ)
    assert rows[0].payload["terms_version"] == legal_acceptance.LEGAL_TERMS_VERSION
    assert rows[0].payload["accepted_at"] == accepted.isoformat()
    assert rows[0].expires_at is None


def test_audit_failure_does_not_drop_the_withdrawal_evidence(
    db_session, request_context, monkeypatch,
):
    import account_deletion

    def boom(*args, **kwargs):
        raise RuntimeError("audit down")

    monkeypatch.setattr(account_deletion, "record_audit_event", boom)
    _add_subscription(
        db_session, request_context, stripe_subscription_id="sub_w", created_at=IN_WINDOW,
    )

    _delete_with_stripe(db_session, request_context, RefundStripe(), cancel=True)
    db_session.commit()

    assert {r.kind for r in _rows(db_session)} >= {"withdrawal", "refund"}


def test_skipped_write_logs_a_stable_alertable_event(db_session, caplog):
    with caplog.at_level("ERROR", logger="portfyl.legal_evidence"):
        legal_evidence.record_evidence_best_effort(
            db_session, kind="withdrawal", user_id=uuid4(), paid=True,
            payload={}, stripe_ref=None, now=NOW, env={},
        )
    assert any(
        record.getMessage().startswith("legal_evidence_write_skipped")
        for record in caplog.records
    )
    assert legal_evidence.EVENT_WRITE_SKIPPED == "legal_evidence_write_skipped"


def test_cloud_with_billing_on_refuses_to_start_without_the_key():
    import pytest

    billing_on = {"PORTFYL_BILLING_ENABLED": "1"}
    with pytest.raises(RuntimeError, match="PORTFYL_TRIAL_FINGERPRINT_KEY"):
        legal_evidence.require_fingerprint_key(billing_on, cloud=True)
    with pytest.raises(RuntimeError):
        legal_evidence.require_fingerprint_key(
            {**billing_on, "PORTFYL_TRIAL_FINGERPRINT_KEY": "short"}, cloud=True,
        )
    # Fine: key present, billing off, or the local edition.
    legal_evidence.require_fingerprint_key({**billing_on, **ENV}, cloud=True)
    legal_evidence.require_fingerprint_key({}, cloud=True)
    legal_evidence.require_fingerprint_key(billing_on, cloud=False)


def test_the_app_wires_the_startup_check():
    import inspect

    import main

    assert "require_fingerprint_key" in inspect.getsource(main)
