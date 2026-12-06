"""Deleting the Stripe customer after an erasure, and the daily retry."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest
from fastapi import Response

from erasure_records import record_erasure
from firebase_identity import VerifiedIdentity
from models import BillingCustomer, ErasureRecord
from routers.account import DeletionRequestPayload, delete_workspace
from stripe_client import StripeError
from stripe_erasure import (
    MAX_QUIET_ATTEMPTS,
    delete_stripe_customer,
    retry_pending_stripe_customer_deletions,
)
from uuid import uuid4


NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


class FakeStripe:
    def __init__(self, error=None):
        self.error = error
        self.calls = []
        self.closed = 0

    def delete_customer(self, customer_id):
        self.calls.append(("delete_customer", customer_id))
        if self.error:
            raise self.error
        return {"id": customer_id, "deleted": True}

    def close(self):
        self.closed += 1


def _record(db, customer_id="cus_x", **values):
    row = record_erasure(
        db,
        workspace_id=uuid4(),
        user_id=uuid4(),
        stripe_customer_id=customer_id,
        now=NOW - timedelta(days=1),
    )
    for key, value in values.items():
        setattr(row, key, value)
    db.commit()
    return row


def test_delete_marks_record_done(db_session):
    record = _record(db_session)
    client = FakeStripe()

    assert delete_stripe_customer(db_session, record, client, now=NOW) is True

    assert record.stripe_customer_deleted_at == NOW
    assert client.calls == [("delete_customer", "cus_x")]


def test_missing_customer_counts_as_deleted(db_session):
    record = _record(db_session)
    client = FakeStripe(StripeError("gone", status=404, code="resource_missing"))

    assert delete_stripe_customer(db_session, record, client, now=NOW) is True

    assert record.stripe_customer_deleted_at == NOW


def test_other_error_increments_attempts(db_session):
    record = _record(db_session)
    client = FakeStripe(StripeError("boom", status=500, transient=True))

    assert delete_stripe_customer(db_session, record, client, now=NOW) is False

    assert record.stripe_attempts == 1
    assert record.stripe_customer_deleted_at is None


def test_retry_skips_done_and_null_records(db_session):
    pending = _record(db_session, "cus_pending")
    _record(db_session, "cus_done", stripe_customer_deleted_at=NOW - timedelta(hours=1))
    _record(db_session, None)
    client = FakeStripe()

    summary = retry_pending_stripe_customer_deletions(db_session, lambda: client, now=NOW)

    assert client.calls == [("delete_customer", "cus_pending")]
    assert summary == {"pending": 1, "deleted": 1, "failed": 0, "skipped_billing_off": 0}
    db_session.refresh(pending)
    assert pending.stripe_customer_deleted_at is not None
    assert client.closed == 1


def test_billing_off_leaves_record_pending(db_session):
    record = _record(db_session)

    def factory():
        raise RuntimeError("Stripe billing is not configured")

    summary = retry_pending_stripe_customer_deletions(db_session, factory, now=NOW)

    assert summary == {"pending": 1, "deleted": 0, "failed": 0, "skipped_billing_off": 1}
    db_session.refresh(record)
    assert record.stripe_customer_deleted_at is None
    assert record.stripe_attempts == 0


def test_retry_logs_error_after_five_attempts(db_session, caplog):
    record = _record(db_session, stripe_attempts=MAX_QUIET_ATTEMPTS)
    client = FakeStripe(StripeError("boom", status=500, transient=True))

    with caplog.at_level(logging.WARNING):
        summary = retry_pending_stripe_customer_deletions(db_session, lambda: client, now=NOW)

    assert summary["failed"] == 1
    db_session.refresh(record)
    assert record.stripe_attempts == MAX_QUIET_ATTEMPTS + 1
    errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert errors
    assert "cus_" not in caplog.text
    assert str(record.id) in " ".join(r.getMessage() for r in errors)


def _delete_via_endpoint(db_session, request_context, factory):
    identity = VerifiedIdentity(
        uid=request_context.user.firebase_uid,
        email=request_context.user.email,
        email_verified=True,
        display_name=None,
        authenticated_at=datetime.now(timezone.utc),
    )

    class Verifier:
        def verify_id_token(self, token):
            return identity

        def delete_user(self, uid):
            pass

    return delete_workspace(
        DeletionRequestPayload(
            reauth_id_token="t", confirmation=request_context.workspace.name,
        ),
        Response(),
        db_session,
        request_context,
        Verifier(),
        None,
        factory,
    )


def _add_billing_customer(db, context):
    db.add(BillingCustomer(
        workspace_id=context.workspace.id,
        stripe_customer_id="cus_endpoint",
    ))
    db.commit()


def test_endpoint_deletes_stripe_customer_after_commit(db_session, request_context):
    _add_billing_customer(db_session, request_context)
    client = FakeStripe()

    body = _delete_via_endpoint(db_session, request_context, lambda: client)

    assert body["deleted"] is True
    assert client.calls == [("delete_customer", "cus_endpoint")]
    record = db_session.query(ErasureRecord).one()
    assert record.stripe_customer_deleted_at is not None
    assert client.closed == 1


def test_endpoint_stripe_failure_never_fails_the_deletion(db_session, request_context):
    _add_billing_customer(db_session, request_context)
    client = FakeStripe(StripeError("boom", status=500, transient=True))

    body = _delete_via_endpoint(db_session, request_context, lambda: client)

    assert body["deleted"] is True
    record = db_session.query(ErasureRecord).one()
    assert record.stripe_customer_deleted_at is None
    assert record.stripe_attempts == 1


def test_endpoint_billing_off_never_fails_the_deletion(db_session, request_context):
    _add_billing_customer(db_session, request_context)

    def factory():
        raise RuntimeError("Stripe billing is not configured")

    body = _delete_via_endpoint(db_session, request_context, factory)

    assert body["deleted"] is True
    record = db_session.query(ErasureRecord).one()
    assert record.stripe_customer_deleted_at is None


def test_cleanup_job_retries_and_purges(db_session, monkeypatch):
    from jobs import account_deletion_cleanup_pass

    pending = _record(db_session, "cus_job")
    old = _record(db_session, None)
    old.erased_at = NOW - timedelta(days=40)
    db_session.commit()
    old_id = old.id
    client = FakeStripe()
    monkeypatch.setattr("jobs._stripe_client_for_cleanup", lambda: client)
    monkeypatch.setattr(
        "account_deletion.purge_due_workspace_deletions",
        Mock(return_value={
            "scanned": 0, "purged": 0, "not_due": 0, "shared": 0, "invalid": 0, "errors": 0,
        }),
    )

    asyncio.run(account_deletion_cleanup_pass(db_session, now=NOW, identity_admin=object()))

    assert client.calls == [("delete_customer", "cus_job")]
    db_session.expire_all()
    assert db_session.get(ErasureRecord, pending.id).stripe_customer_deleted_at is not None
    assert db_session.get(ErasureRecord, old_id) is None
