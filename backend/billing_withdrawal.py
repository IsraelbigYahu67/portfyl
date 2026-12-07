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

from billing_config import as_utc, withdrawal_retained_cents
from models import AuditLog

CHECKOUT_AUDIT_ACTION = "billing.checkout.created"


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
