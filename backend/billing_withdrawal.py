"""What a withdrawal within 14 days refunds and what Portfyl keeps.

One place for the arithmetic that three callers share, so the number the dialog
shows, the number the refund uses and the number the e-mail states cannot
drift apart:

* ``account_deletion._refund_subscription_payments`` (deleting the workspace
  inside the window, and ``POST /billing/withdraw``),
* ``GET /billing/withdrawal-preview`` (the amounts the dialogs show before the
  customer confirms, computed at "now").

The rule itself is ``billing_config.withdrawal_retained_cents`` (variant A of
the legal update: the paid price minus the proportionate part for the time
used). This module only feeds it the facts of each payment: what was really
paid (from the Stripe invoice payment, not the list price), the invoice's
service period, when the service started and which consent the customer gave
at checkout. Nothing here talks to Stripe or writes to the database.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from billing_config import (
    as_utc,
    withdrawal_ends_at,
    withdrawal_last_day,
    withdrawal_open,
    withdrawal_retained_cents,
)
from models import AuditLog, Subscription

CHECKOUT_AUDIT_ACTION = "billing.checkout.created"
WITHDRAWAL_COMPLETED_ACTION = "billing.withdrawal.completed"

# A subscription row that was never paid is not an order: the row can exist
# before the first payment succeeds (3-D Secure) or after it failed for good.
_UNPAID_STATUSES = frozenset({"incomplete", "incomplete_expired"})


def checkout_consent_version(
    db: Session, workspace_id: UUID, ordered_at: datetime | None
) -> str | None:
    """The wording version of the immediate-start consent the customer gave for
    the order placed at ``ordered_at``, or ``None`` when none is on record.

    The consent is stored in the audit event ``billing.checkout.created``
    (version, accepted flag and time), written when the Checkout session is
    created, i.e. before the customer pays. The order's own checkout is the
    latest such event that is not newer than the subscription row (which is
    only projected after the payment); a consent that is missing, was not
    accepted, or was recorded AFTER the order does not count, and then nothing
    may be retained (Directive 2011/83 art. 14(4)(a)).
    """
    if ordered_at is None:
        return None
    ordered = as_utc(ordered_at)
    rows = db.scalars(
        select(AuditLog)
        .where(AuditLog.workspace_id == workspace_id, AuditLog.action == CHECKOUT_AUDIT_ACTION)
        .order_by(AuditLog.created_at.desc())
        .limit(20)
    ).all()
    for row in rows:
        if row.created_at is None or as_utc(row.created_at) > ordered:
            continue
        metadata = row.event_metadata or {}
        if metadata.get("immediate_start_consent") is not True:
            return None
        version = metadata.get("consent_version")
        return version if isinstance(version, str) and version else None
    return None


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
class PaymentSplit:
    """One payment of the subscription split into what goes back and what stays."""

    payment: Mapping[str, Any]
    paid_cents: int
    retained_cents: int

    @property
    def refund_cents(self) -> int:
        return self.paid_cents - self.retained_cents

    @property
    def currency(self) -> str | None:
        return self.payment.get("currency")


def _from_unix(value: Any) -> datetime | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return datetime.fromtimestamp(value, tz=timezone.utc)


def split_payment(
    payment: Mapping[str, Any],
    *,
    service_started_at: datetime | None,
    withdrawal_sent_at: datetime,
    consent_version: str | None,
) -> PaymentSplit:
    """Retained part of one payment. The base is the amount really paid
    (``amount_cents`` of the Stripe invoice payment) and the period is the one
    the invoice paid for. The service is taken to start at the later of the
    invoice period's start and ``service_started_at`` (the order time Portfyl
    recorded): a late-recorded order only ever shortens the used time, in the
    customer's favour. Whatever cannot be established (no period from Stripe,
    no order time, no consent) retains nothing."""
    paid = int(payment.get("amount_cents") or 0)
    period_start = _from_unix(payment.get("period_start"))
    period_end = _from_unix(payment.get("period_end"))
    if period_start is None or period_end is None or service_started_at is None:
        return PaymentSplit(payment, paid, 0)
    started = max(as_utc(service_started_at), period_start)
    retained = withdrawal_retained_cents(
        paid, period_start, period_end, started, withdrawal_sent_at, consent_version,
    )
    return PaymentSplit(payment, paid, retained)


def split_payments(
    payments: Iterable[Mapping[str, Any]],
    *,
    service_started_at: datetime | None,
    withdrawal_sent_at: datetime,
    consent_version: str | None,
) -> list[PaymentSplit]:
    return [
        split_payment(
            payment,
            service_started_at=service_started_at,
            withdrawal_sent_at=withdrawal_sent_at,
            consent_version=consent_version,
        )
        for payment in payments
    ]


def preview_payload(splits: list[PaymentSplit], *, computed_at: datetime) -> dict:
    """The amounts the dialogs show: what is refunded and what is kept, in the
    smallest currency unit, at ``computed_at``. Both are ``None`` when nothing
    was paid (a trial or a 100 % coupon): there is nothing to refund or keep."""
    if not splits:
        return {
            "refund_cents": None,
            "retained_cents": None,
            "paid_cents": None,
            "currency": None,
            "computed_at": as_utc(computed_at).isoformat(),
        }
    return {
        "refund_cents": sum(item.refund_cents for item in splits),
        "retained_cents": sum(item.retained_cents for item in splits),
        "paid_cents": sum(item.paid_cents for item in splits),
        "currency": next((item.currency for item in splits if item.currency), None),
        "computed_at": as_utc(computed_at).isoformat(),
    }
