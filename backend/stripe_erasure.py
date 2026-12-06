"""Delete the Stripe customer of an erased workspace.

Stripe keeps the customer's e-mail address and payment history until the
customer is deleted, so erasing a workspace must delete it there as well.
`DELETE /v1/customers/{id}` also cancels the customer's subscriptions, and a
customer that no longer exists (404 `resource_missing`) counts as deleted.

The first attempt runs right after the erasure commits; whatever fails or was
impossible (billing off) stays pending on its `ErasureRecord` and the daily
cleanup job retries it. Functions here never log the customer id, only the
erasure record id, the HTTP status and the Stripe code.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import ErasureRecord
from stripe_client import StripeClientProtocol, StripeError


logger = logging.getLogger("portfyl.stripe_erasure")

# After this many failed attempts a pending deletion is logged as an ERROR
# (once per daily run) so someone looks at it; it is still retried.
MAX_QUIET_ATTEMPTS = 5


def delete_stripe_customer(
    db: Session,
    record: ErasureRecord,
    client: StripeClientProtocol,
    *,
    now: datetime,
) -> bool:
    """Delete the record's Stripe customer. True when it is gone (deleted now
    or already missing). Updates the record but does not commit."""
    try:
        client.delete_customer(record.stripe_customer_id)
    except StripeError as exc:
        if exc.status == 404 or exc.code == "resource_missing":
            record.stripe_customer_deleted_at = now
            return True
        record.stripe_attempts = (record.stripe_attempts or 0) + 1
        logger.warning(
            "stripe_customer_delete_failed record=%s status=%s code=%s",
            record.id,
            exc.status,
            exc.code,
        )
        return False
    record.stripe_customer_deleted_at = now
    return True


def retry_pending_stripe_customer_deletions(
    db: Session,
    client_factory: Callable[[], StripeClientProtocol],
    *,
    now: datetime,
    limit: int = 100,
) -> dict[str, int]:
    """Retry every erasure record whose Stripe customer is still waiting.

    Commits after each record. When no client can be built (billing off) the
    records stay untouched and are reported as `skipped_billing_off`.
    """
    records = list(
        db.scalars(
            select(ErasureRecord)
            .where(
                ErasureRecord.stripe_customer_id.is_not(None),
                ErasureRecord.stripe_customer_deleted_at.is_(None),
            )
            .order_by(ErasureRecord.erased_at)
            .limit(limit)
        )
    )
    summary = {"pending": len(records), "deleted": 0, "failed": 0, "skipped_billing_off": 0}
    if not records:
        return summary
    try:
        client = client_factory()
    except Exception:  # noqa: BLE001 - billing off / client not buildable
        summary["skipped_billing_off"] = len(records)
        return summary
    try:
        for record in records:
            if delete_stripe_customer(db, record, client, now=now):
                summary["deleted"] += 1
            else:
                summary["failed"] += 1
                if record.stripe_attempts >= MAX_QUIET_ATTEMPTS:
                    logger.error(
                        "stripe_customer_delete_stuck record=%s attempts=%d",
                        record.id,
                        record.stripe_attempts,
                    )
            db.commit()
    finally:
        close = getattr(client, "close", None)
        if callable(close):
            try:
                close()
            except Exception:  # noqa: BLE001 - closing must never mask the result
                pass
    return summary
