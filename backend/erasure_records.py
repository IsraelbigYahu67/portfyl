"""Erasure records: proof that a workspace was erased, kept for a short time.

One ID-only row is written in the same transaction as every erasure (see
``account_deletion._erase_workspace``). It lets a backup restore repeat the
deletion and carries the Stripe customer id until that customer is deleted.
Rows are dropped after ``ERASURE_RECORD_RETENTION`` once nothing is pending.
Functions here flush but never commit: the caller owns the transaction.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from models import ErasureRecord


ERASURE_RECORD_RETENTION = timedelta(days=30)


def record_erasure(
    db: Session,
    *,
    workspace_id: UUID,
    user_id: UUID | None,
    stripe_customer_id: str | None,
    now: datetime,
) -> ErasureRecord:
    row = ErasureRecord(
        workspace_id=workspace_id,
        user_id=user_id,
        stripe_customer_id=stripe_customer_id,
        erased_at=now,
    )
    db.add(row)
    db.flush()
    return row


def purge_expired_erasure_records(
    db: Session,
    *,
    now: datetime,
    max_rows: int = 10_000,
) -> int:
    """Delete records older than the retention that have no Stripe customer
    still waiting to be deleted. Returns the number of rows removed."""
    ids = db.scalars(
        select(ErasureRecord.id)
        .where(
            ErasureRecord.erased_at < now - ERASURE_RECORD_RETENTION,
            or_(
                ErasureRecord.stripe_customer_id.is_(None),
                ErasureRecord.stripe_customer_deleted_at.is_not(None),
            ),
        )
        .limit(max_rows)
    ).all()
    if not ids:
        return 0
    db.execute(delete(ErasureRecord).where(ErasureRecord.id.in_(ids)))
    return len(ids)
