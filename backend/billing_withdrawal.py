"""What a withdrawal within 14 days refunds: everything that was paid.

One place for the arithmetic that two callers share, so the number the dialog
shows and the number the refund uses cannot drift apart:

* ``account_deletion._refund_subscription_payments`` (deleting the workspace
  inside the window, and ``POST /billing/withdraw``),
* ``GET /billing/withdrawal-preview`` (the amount the dialogs show before the
  customer confirms).

The rule is simple: inside the 14-day window the customer gets the full amount
paid back, nothing is kept back, whatever the time used and whatever consent
wording was shown at checkout. This module only reads what was really paid
(``amount_cents`` of the Stripe invoice payment, not the list price) and finds
the order that can still be withdrawn. Nothing here talks to Stripe or writes
to the database.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Iterable, Mapping
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from billing_config import (
    as_utc,
    withdrawal_ends_at,
    withdrawal_last_day,
    withdrawal_open,
)
from models import AuditLog, Subscription

WITHDRAWAL_COMPLETED_ACTION = "billing.withdrawal.completed"

# A subscription row that was never paid is not an order: the row can exist
# before the first payment succeeds (3-D Secure) or after it failed for good.
_UNPAID_STATUSES = frozenset({"incomplete", "incomplete_expired"})


@dataclass(frozen=True)
class WithdrawalLookup:
    """Which paid order a workspace can still withdraw from right now.

    ``subscription`` is the newest paid order inside the 14-day period that has
    not been withdrawn yet, whether the subscription is still running, was
    cancelled (``cancel_at_period_end``), already ended, or the workspace is on
    Free: the withdrawal function must stay available for the whole period
    (Directive 2011/83 art. 11a). When there is none, ``refusal`` is the API
    error code: ``no_active_subscription`` (never paid), ``withdrawal_window_closed``
    (every order is older than the period) or ``withdrawal_already_done``."""

    subscription: Subscription | None
    refusal: str | None = None

    @property
    def ordered_at(self) -> datetime | None:
        return as_utc(self.subscription.created_at) if self.subscription is not None else None

    @property
    def live(self) -> bool:
        return self.subscription is not None and self.subscription.ended_at is None

    def window_payload(self) -> dict | None:
        """The ``withdrawal_window`` part of ``GET /billing/status``."""
        if self.subscription is None:
            return None
        ordered_at = self.ordered_at
        ends_at = withdrawal_ends_at(ordered_at)
        last_day = withdrawal_last_day(ordered_at)
        return {
            "open": True,
            "plan": self.subscription.plan,
            "ordered_at": ordered_at.isoformat(),
            "ends_at": ends_at.isoformat() if ends_at else None,
            "last_day": last_day.isoformat() if last_day else None,
            "subscription_live": self.live,
        }


def _already_withdrawn(db: Session, workspace_id: UUID, subscription: Subscription) -> bool:
    """True when a completed withdrawal is on record for this order. The audit
    event names the Stripe subscription; an older event without it counts for
    every order placed before it."""
    ordered = as_utc(subscription.created_at)
    rows = db.scalars(
        select(AuditLog)
        .where(AuditLog.workspace_id == workspace_id, AuditLog.action == WITHDRAWAL_COMPLETED_ACTION)
        .order_by(AuditLog.created_at.desc())
        .limit(50)
    ).all()
    for row in rows:
        named = (row.event_metadata or {}).get("subscription_id")
        if named is not None:
            if named == subscription.stripe_subscription_id:
                return True
        elif row.created_at is not None and as_utc(row.created_at) >= ordered:
            return True
    return False


def find_withdrawable_order(db: Session, workspace_id: UUID, now: datetime) -> WithdrawalLookup:
    """Newest paid order of the workspace that is still inside the withdrawal
    period and has not been withdrawn (see ``WithdrawalLookup``). Reads only the
    workspace's own rows (``Subscription`` is tenant-scoped)."""
    orders = db.scalars(
        select(Subscription)
        .where(Subscription.workspace_id == workspace_id, Subscription.status.not_in(_UNPAID_STATUSES))
        .order_by(Subscription.created_at.desc())
        .limit(20)
    ).all()
    if not orders:
        return WithdrawalLookup(None, "no_active_subscription")
    in_period = [order for order in orders if withdrawal_open(as_utc(order.created_at), now)]
    if not in_period:
        return WithdrawalLookup(None, "withdrawal_window_closed")
    for order in in_period:
        if not _already_withdrawn(db, workspace_id, order):
            return WithdrawalLookup(order)
    return WithdrawalLookup(None, "withdrawal_already_done")


@dataclass(frozen=True)
class PaymentRefund:
    """One payment of the subscription and what goes back: all of it."""

    payment: Mapping[str, Any]
    paid_cents: int

    @property
    def refund_cents(self) -> int:
        return self.paid_cents

    @property
    def currency(self) -> str | None:
        return self.payment.get("currency")


def refund_payments(payments: Iterable[Mapping[str, Any]]) -> list[PaymentRefund]:
    """Every successful payment, refunded in full. The base is the amount really
    paid (``amount_cents`` of the Stripe invoice payment)."""
    return [
        PaymentRefund(payment, int(payment.get("amount_cents") or 0)) for payment in payments
    ]


def preview_payload(refunds: list[PaymentRefund], *, computed_at: datetime) -> dict:
    """The amount the dialogs show, in the smallest currency unit, at
    ``computed_at``. ``refund_cents`` equals ``paid_cents``. Everything is
    ``None`` when nothing was paid (a trial or a 100 % coupon): there is nothing
    to refund."""
    if not refunds:
        return {
            "refund_cents": None,
            "paid_cents": None,
            "currency": None,
            "computed_at": as_utc(computed_at).isoformat(),
        }
    return {
        "refund_cents": sum(item.refund_cents for item in refunds),
        "paid_cents": sum(item.paid_cents for item in refunds),
        "currency": next((item.currency for item in refunds if item.currency), None),
        "computed_at": as_utc(computed_at).isoformat(),
    }
