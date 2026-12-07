"""Best-effort billing e-mails and the data they need (cloud only).

Two notices live here:

* ``payment_failed`` (dunning): sent once per failed-payment episode when a
  subscription becomes ``past_due``. It runs after a Stripe webhook, the
  checkout confirmation or the daily reconcile has committed. A webhook session
  has no user identity under RLS, so the recipient address and language come
  from ``billing_customers.notice_email`` / ``notice_lang``, which every billing
  action of the owner refreshes (``remember_notice_target``).
* ``withdrawal_confirmed`` is sent by the withdrawal endpoint itself (it has the
  user); ``send_withdrawal_notice`` only builds the parameters.

Sending never raises and never rolls anything back (``send_account_notice``
swallows its own failures); a failed send leaves ``past_due_notified_at`` empty
so the next webhook or the daily reconcile tries again.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from billing_config import as_utc
from emails.catalog import (
    EmailKind,
    format_date_prague,
    format_datetime_prague,
    format_money,
    locale_for,
    normalize_language,
)
from emails.notify import send_account_notice
from models import BillingCustomer, Subscription
from plans import PlanTier

logger = logging.getLogger("portfyl.billing.notices")

_PLAN_NAMES = {"investor": "Investor", "pro": "Pro"}


def plan_display_name(plan: str) -> str:
    return _PLAN_NAMES.get(plan, str(plan).capitalize())


def remember_notice_target(
    db: Session, workspace_id: UUID, *, email: str | None, lang: Any
) -> None:
    """Store the owner's address and language on the billing customer, if the
    workspace has one. Stages the change; the caller commits."""
    customer = db.scalar(select(BillingCustomer).where(BillingCustomer.workspace_id == workspace_id))
    if customer is None:
        return
    apply_notice_target(customer, email=email, lang=lang)


def apply_notice_target(customer: BillingCustomer, *, email: str | None, lang: Any) -> None:
    if email:
        customer.notice_email = email[:320]
    if lang is not None:
        customer.notice_lang = normalize_language(lang)


def notify_past_due_if_needed(
    db: Session,
    workspace_id: UUID,
    *,
    app_url: str,
    mailer: Any = None,
    now: datetime | None = None,
) -> bool:
    """Send the dunning e-mail for the workspace's live ``past_due``
    subscription unless it already went out for this episode. Commits only the
    ``past_due_notified_at`` mark. Never raises. True when a message was sent."""
    now = now or datetime.now(timezone.utc)
    try:
        subscription = db.scalar(select(Subscription).where(
            Subscription.workspace_id == workspace_id,
            Subscription.ended_at.is_(None),
        ))
        if (
            subscription is None
            or subscription.status != "past_due"
            or subscription.past_due_notified_at is not None
        ):
            db.commit()
            return False
        customer = db.scalar(select(BillingCustomer).where(BillingCustomer.workspace_id == workspace_id))
        to = customer.notice_email if customer else None
        if not to:
            logger.warning("dunning_notice_skipped reason=no_recipient")
            db.commit()
            return False
        lang = normalize_language(customer.notice_lang)
        plan = plan_display_name(subscription.plan)
        grace_ends_at = subscription.grace_ends_at
        # Hand the pooled connection back before the outbound call.
        db.commit()
        sent = send_account_notice(
            EmailKind.PAYMENT_FAILED,
            to=to,
            lang=lang,
            params={"email": to, "plan": plan, "date": as_utc(grace_ends_at) if grace_ends_at else now},
            action_url=f"{app_url}/pricing",
            mailer=mailer,
        )
        if sent:
            subscription.past_due_notified_at = now
            db.commit()
        return sent
    except Exception as exc:  # noqa: BLE001 - a notice must never fail a webhook
        db.rollback()
        logger.warning("dunning_notice_failed error=%s", type(exc).__name__)
        return False


def withdrawal_notice_params(
    *, email: str, plan: PlanTier | str, received_at: datetime, lang: str,
    amount_cents: int | None, currency: str | None, ordered_at: datetime | None = None,
    retained_cents: int | None = None, refunded: bool = True,
) -> dict[str, Any]:
    """Parameters of the withdrawal confirmation (CZ civil code s. 1830a;
    Directive 2011/83 art. 11(3)): the contract (plan and order date), the
    exact time the withdrawal was SENT, the amount refunded and the amount
    retained for the time used. Both dates are shown in Czech local time
    (Europe/Prague).

    ``amount_cents`` is ``None`` when the refund happened but its sum is not
    known (``refunded`` True: a stand-in text is shown) or when nothing was
    paid (``refunded`` False: a dash). ``retained_cents`` is ``None`` when not
    known; a dash is shown then."""
    plan_value = plan.value if isinstance(plan, PlanTier) else str(plan)
    cur = currency or "eur"
    if amount_cents is not None:
        amount = format_money(amount_cents, cur, lang)
    elif refunded:
        amount = locale_for(lang).refund_full_amount
    else:
        amount = "-"
    retained = format_money(retained_cents, cur, lang) if retained_cents is not None else "-"
    return {
        "email": email,
        "plan": plan_display_name(plan_value) if plan_value else "-",
        "order_date": format_date_prague(ordered_at, lang) if ordered_at is not None else "-",
        "datetime": format_datetime_prague(received_at, lang),
        "amount": amount,
        "retained": retained,
    }
