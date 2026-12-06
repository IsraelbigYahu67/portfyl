"""Erasure records: one global, ID-only row per erased workspace."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import select

from erasure_records import (
    ERASURE_RECORD_RETENTION,
    purge_expired_erasure_records,
    record_erasure,
)
from models import ErasureRecord


NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def _record(db, *, erased_at, stripe=None, deleted_at=None):
    row = ErasureRecord(
        workspace_id=uuid4(),
        stripe_customer_id=stripe,
        stripe_customer_deleted_at=deleted_at,
        erased_at=erased_at,
    )
    db.add(row)
    db.flush()
    return row


def test_retention_is_thirty_days():
    assert ERASURE_RECORD_RETENTION == timedelta(days=30)


def test_record_erasure_flushes_without_committing(db_session):
    workspace_id, user_id = uuid4(), uuid4()

    row = record_erasure(
        db_session,
        workspace_id=workspace_id,
        user_id=user_id,
        stripe_customer_id="cus_x",
        now=NOW,
    )

    assert row.id is not None
    assert row.workspace_id == workspace_id and row.user_id == user_id
    assert row.stripe_customer_id == "cus_x"
    assert row.stripe_customer_deleted_at is None
    assert row.stripe_attempts == 0
    db_session.rollback()
    assert db_session.scalar(select(ErasureRecord.id)) is None


def test_purge_drops_only_old_records_without_pending_stripe(db_session):
    _record(db_session, erased_at=NOW - timedelta(days=31))
    _record(
        db_session, erased_at=NOW - timedelta(days=31),
        stripe="cus_a", deleted_at=NOW - timedelta(days=30),
    )
    old_pending = _record(db_session, erased_at=NOW - timedelta(days=90), stripe="cus_b")
    fresh = _record(db_session, erased_at=NOW - timedelta(days=29))

    assert purge_expired_erasure_records(db_session, now=NOW) == 2

    remaining = {r.id for r in db_session.scalars(select(ErasureRecord))}
    assert remaining == {old_pending.id, fresh.id}


def test_purge_respects_max_rows(db_session):
    for _ in range(3):
        _record(db_session, erased_at=NOW - timedelta(days=40))

    assert purge_expired_erasure_records(db_session, now=NOW, max_rows=2) == 2
    assert len(db_session.scalars(select(ErasureRecord)).all()) == 1
