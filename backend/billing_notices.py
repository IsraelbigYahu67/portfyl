"""Best-effort billing e-mails and the data they need (cloud only).

Four notices live here:

* ``payment_failed`` (dunning): sent once per failed-payment episode when a
  subscription becomes ``past_due``. It runs after a Stripe webhook, the
  checkout confirmation or the daily reconcile has committed. A webhook session
  has no user identity under RLS, so the recipient address and language come
  from ``billing_customers.notice_email`` / ``notice_lang``, which every billing
  action of the owner refreshes (``remember_notice_target``).
* ``withdrawal_confirmed`` is sent by the withdrawal endpoint itself (it has the
  user); ``send_withdrawal_notice`` only builds the parameters.
* ``subscription_confirmed`` is the confirmation of the contract on a durable
  medium that Directive 2011/83/EU art. 8(7) requires before the performance of
  the service begins (Terms 5.6). ``billing_sync.apply_subscription`` calls
  ``send_contract_confirmation`` BEFORE it changes the subscription row to an
  entitled status, so the message is handed to the transport before the
  caller's commit makes the paid features visible. The marker that it went out
  is an audit row (``billing.contract_confirmation.sent``), because the
  schema has no column for it; the confirmation is attempted once per Stripe
  subscription. A failing transport never blocks activation (a paying customer
  must not wait for our mail provider); it leaves a ``.failed`` audit row and
  the daily reconcile retries (``retry_failed_contract_confirmations``). The
  message carries the Terms of Service of ``LEGAL_TERMS_VERSION`` as a PDF
  (``terms_pdf``) and the operator's telephone number; without the PDF, or
  without a recorded immediate-start request (never a dash instead of its
  time), it is held back like a failed send.
* ``subscription_downgraded`` tells the customer, once per failed-payment
  episode, that the 14-day grace period is over and the workspace is on Free
  (``notify_downgraded_to_free``, called by the daily reconcile).

Sending never raises and never rolls anything back (``send_account_notice``
swallows its own failures); a failed send leaves ``past_due_notified_at`` empty
so the next webhook or the daily reconcile tries again.
"""

from __future__ import annotations

import logging
import os
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from audit import record_audit_event
from billing_config import MONTHLY_PRICE_CENTS, BillingConfig, as_utc
from emails.catalog import (
    EmailKind,
    format_date_prague,
    format_datetime_prague,
    format_money,
    locale_for,
    normalize_language,
)
from emails.notify import send_account_notice
from legal_acceptance import LEGAL_TERMS_VERSION
from models import AuditLog, BillingCustomer, Membership, Subscription
from operator_identity import operator_phone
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
    refunded: bool = True,
) -> dict[str, Any]:
    """Parameters of the withdrawal confirmation (CZ civil code s. 1830a;
    Directive 2011/83 art. 11(3)): the contract (plan and order date), the
    exact time the withdrawal was SENT and the amount refunded (all of what
    was paid). Both dates are shown in Czech local time (Europe/Prague).

    ``amount_cents`` is ``None`` when the refund happened but its sum is not
    known (``refunded`` True: a stand-in text is shown) or when nothing was
    paid (``refunded`` False: a dash)."""
    plan_value = plan.value if isinstance(plan, PlanTier) else str(plan)
    cur = currency or "eur"
    if amount_cents is not None:
        amount = format_money(amount_cents, cur, lang)
    elif refunded:
        amount = locale_for(lang).refund_full_amount
    else:
        amount = "-"
    return {
        "email": email,
        "plan": plan_display_name(plan_value) if plan_value else "-",
        "order_date": format_date_prague(ordered_at, lang) if ordered_at is not None else "-",
        "datetime": format_datetime_prague(received_at, lang),
        "amount": amount,
    }


# --- contract confirmation (Directive 2011/83/EU art. 8(7), Terms 5.6) -------

CHECKOUT_AUDIT_ACTION = "billing.checkout.created"
CONFIRMATION_SENT_ACTION = "billing.contract_confirmation.sent"
CONFIRMATION_FAILED_ACTION = "billing.contract_confirmation.failed"


@dataclass(frozen=True)
class CheckoutRecord:
    """What the audit event written when the Checkout session was created says:
    who ordered, when, and the immediate-start consent (flag, wording version)."""

    actor_user_id: UUID
    at: datetime
    consent_given: bool
    consent_version: str | None


def latest_checkout_record(db: Session, workspace_id: UUID, *, not_after: datetime) -> CheckoutRecord | None:
    """The newest ``billing.checkout.created`` event of the workspace that is not
    newer than ``not_after``."""
    ceiling = as_utc(not_after)
    rows = db.scalars(
        select(AuditLog)
        .where(AuditLog.workspace_id == workspace_id, AuditLog.action == CHECKOUT_AUDIT_ACTION)
        .order_by(AuditLog.created_at.desc())
        .limit(20)
    ).all()
    for row in rows:
        if row.created_at is None or as_utc(row.created_at) > ceiling:
            continue
        metadata = row.event_metadata or {}
        version = metadata.get("consent_version")
        return CheckoutRecord(
            actor_user_id=row.actor_user_id,
            at=as_utc(row.created_at),
            consent_given=metadata.get("immediate_start_consent") is True,
            consent_version=version if isinstance(version, str) and version else None,
        )
    return None


def _confirmation_marker(db: Session, workspace_id: UUID, action: str, stripe_subscription_id: str) -> AuditLog | None:
    return db.scalar(
        select(AuditLog).where(
            AuditLog.workspace_id == workspace_id,
            AuditLog.action == action,
            AuditLog.target_id == stripe_subscription_id,
        ).limit(1)
    )


def contract_confirmation_sent(db: Session, workspace_id: UUID, stripe_subscription_id: str) -> bool:
    return _confirmation_marker(db, workspace_id, CONFIRMATION_SENT_ACTION, stripe_subscription_id) is not None


def _legal_language(lang: str) -> str:
    """The Terms exist in Czech and English only (Terms 17.3)."""
    return "cs" if lang == "cs" else "en"


# The Terms as PDFs, one per version and language, made by
# ``scripts/export_legal_pdf.py`` and committed. A module constant so tests can
# point it at a temporary folder.
LEGAL_DOCS_DIR = Path(__file__).resolve().parent / "legal_docs"
_VERSION_RE = re.compile(r"[0-9A-Za-z._-]+")


def terms_pdf_filename(version: str, lang: str) -> str:
    if not _VERSION_RE.fullmatch(version):
        raise ValueError("invalid terms version")
    if _legal_language(lang) == "cs":
        return f"portfyl-podminky-{version}-cs.pdf"
    return f"portfyl-terms-{version}-en.pdf"


def terms_pdf(version: str, lang: str) -> bytes:
    """The Terms of Service ``version`` as a PDF: Czech for ``cs``, English for
    every other language. Raises ``OSError`` when the file does not exist."""
    return (LEGAL_DOCS_DIR / terms_pdf_filename(version, lang)).read_bytes()


def operator_phone_fragment(lang: str, phone: str | None) -> str:
    """``, tel. +420 ...`` for the seller line of the e-mail, or an empty string
    when no number is configured (``PORTFYL_OPERATOR_PHONE``)."""
    if not phone:
        return ""
    return f", {locale_for(lang).phone_label} {phone}"


def contract_confirmation_params(
    *,
    email: str,
    plan: PlanTier | str,
    price_cents: int,
    currency: str,
    lang: str,
    confirmed_at: datetime,
    checkout: CheckoutRecord | None,
    phone: str | None = None,
    withdrawal_url: str = "",
) -> dict[str, Any]:
    """The values of the ``subscription_confirmed`` e-mail. Dates and times are
    in Czech local time (Europe/Prague), like the withdrawal confirmation.

    The e-mail states when the customer asked for the immediate start, so a
    recorded request is required: without one this raises ``ValueError``
    instead of printing a dash where the time belongs (the caller holds the
    message back)."""
    plan_value = plan.value if isinstance(plan, PlanTier) else str(plan)
    if checkout is None or not checkout.consent_given:
        raise ValueError("no immediate-start consent on record")
    return {
        "email": email,
        "plan": plan_display_name(plan_value),
        "price": format_money(price_cents, currency, lang),
        "datetime": format_datetime_prague(confirmed_at, lang),
        "order_date": format_date_prague(confirmed_at, lang),
        "terms_version": LEGAL_TERMS_VERSION,
        "consent_datetime": format_datetime_prague(checkout.at, lang),
        "consent_version": checkout.consent_version or "-",
        "phone": operator_phone_fragment(lang, phone),
        "withdrawal_url": withdrawal_url,
    }


def _list_price(remote: dict | None, plan: PlanTier) -> tuple[int, str]:
    """Price per period and currency: Stripe's own price object when the
    retrieved Subscription carries it, else the displayed price list."""
    if remote:
        data = ((remote.get("items") or {}).get("data")) or []
        price = (data[0].get("price") if data and isinstance(data[0], dict) else None) or {}
        amount, currency = price.get("unit_amount"), price.get("currency")
        if isinstance(amount, int) and not isinstance(amount, bool) and amount >= 0 and isinstance(currency, str) and currency:
            return amount, currency
    return MONTHLY_PRICE_CENTS.get(plan, 0), "eur"


def send_contract_confirmation(
    db: Session,
    *,
    workspace_id: UUID,
    stripe_subscription_id: str,
    plan: PlanTier,
    remote: dict | None,
    app_url: str,
    now: datetime,
    ordered_at: datetime | None = None,
    mailer: Any = None,
) -> bool:
    """Send the contract confirmation of ``stripe_subscription_id`` once.

    Called by ``billing_sync.apply_subscription`` before the subscription turns
    entitled, with the caller's transaction (and the workspace lock) still open:
    the single outbound call is ``send_account_notice`` (5 s at most). Never
    raises and never commits. Stages one audit row (``.sent`` or ``.failed``)
    when the ordering user is known from the checkout audit event; without it
    (a subscription not created through Portfyl's checkout) only a log line is
    written, because ``audit_logs.actor_user_id`` must name a real user.
    Nothing is sent, and a ``.failed`` row is staged, when the Terms PDF of the
    current version is missing or no immediate-start consent is on record.
    ``ordered_at`` is the order time shown in the message (``now`` when the
    subscription is being activated; the row's creation time on a retry). A
    failed attempt is recorded once; a later success adds the ``.sent`` row.
    Returns True when the message was accepted by the provider, or had already
    been sent.
    """
    ordered_at = ordered_at or now
    try:
        if contract_confirmation_sent(db, workspace_id, stripe_subscription_id):
            return True
        customer = db.scalar(select(BillingCustomer).where(BillingCustomer.workspace_id == workspace_id))
        to = customer.notice_email if customer else None
        lang = normalize_language(customer.notice_lang if customer else None)
        checkout = latest_checkout_record(db, workspace_id, not_after=ordered_at)
        consent_on_record = checkout is not None and checkout.consent_given
        sent = False
        outcome = "no_recipient"
        if to:
            if not consent_on_record:
                # Held back: the e-mail must name the time of the immediate-start
                # request, never a dash. A later retry finds the record, if one
                # appears.
                outcome = "consent_missing"
            else:
                try:
                    pdf = terms_pdf(LEGAL_TERMS_VERSION, lang)
                except (OSError, ValueError):
                    pdf = None
                    outcome = "pdf_missing"
                if pdf is not None:
                    amount, currency = _list_price(remote, plan)
                    sent = send_account_notice(
                        EmailKind.SUBSCRIPTION_CONFIRMED,
                        to=to,
                        lang=lang,
                        params=contract_confirmation_params(
                            email=to, plan=plan, price_cents=amount, currency=currency,
                            lang=lang, confirmed_at=ordered_at, checkout=checkout,
                            phone=operator_phone(os.environ),
                            withdrawal_url=f"{app_url}/pricing",
                        ),
                        action_url=f"{app_url}/pricing",
                        link_url=f"{app_url}/terms?lang={_legal_language(lang)}",
                        mailer=mailer,
                        attachments=[(terms_pdf_filename(LEGAL_TERMS_VERSION, lang), pdf, "application/pdf")],
                    )
                    outcome = "sent" if sent else "send_failed"
        already_failed = (not sent) and _confirmation_marker(
            db, workspace_id, CONFIRMATION_FAILED_ACTION, stripe_subscription_id
        ) is not None
        # The row is attributed to the ordering user; without a checkout record,
        # to the workspace owner, so a missing record never leaves a paying
        # customer without a trace (and without the daily retry).
        actor = None
        if not already_failed:
            actor = checkout.actor_user_id if checkout is not None else _notice_actor(db, workspace_id, now=now)
        if actor is not None:
            record_audit_event(
                db,
                actor_user_id=actor,
                workspace_id=workspace_id,
                action=CONFIRMATION_SENT_ACTION if sent else CONFIRMATION_FAILED_ACTION,
                target_type="subscription",
                target_id=stripe_subscription_id,
                metadata={"plan": plan.value, "lang": lang, "outcome": outcome, "terms_version": LEGAL_TERMS_VERSION},
            )
        if not sent:
            # ERROR (Sentry reports it) for the outcomes only we can fix: a missing
            # Terms PDF, a missing consent record, no row to attribute to. A down
            # provider or a missing address is noise at warning level.
            level = logging.ERROR if outcome in ("pdf_missing", "consent_missing") or (
                not already_failed and actor is None
            ) else logging.WARNING
            logger.log(
                level, "contract_confirmation_not_sent outcome=%s recorded=%s",
                outcome, already_failed or actor is not None,
            )
        return sent
    except Exception as exc:  # noqa: BLE001 - activation must never fail on a notice
        logger.warning("contract_confirmation_failed error=%s", type(exc).__name__)
        return False


def retry_failed_contract_confirmations(
    db: Session, workspace_id: UUID, *, app_url: str, mailer: Any = None, now: datetime | None = None,
) -> bool:
    """Daily reconcile: try again for a live, entitled subscription whose
    confirmation failed (a ``.failed`` audit row and no ``.sent`` one). Commits
    its own audit row. Never raises. True when a message went out."""
    now = now or datetime.now(timezone.utc)
    try:
        subscription = db.scalar(select(Subscription).where(
            Subscription.workspace_id == workspace_id,
            Subscription.ended_at.is_(None),
            Subscription.status.in_(("active", "trialing", "past_due")),
        ))
        if (
            subscription is None
            or _confirmation_marker(db, workspace_id, CONFIRMATION_FAILED_ACTION, subscription.stripe_subscription_id) is None
            or contract_confirmation_sent(db, workspace_id, subscription.stripe_subscription_id)
        ):
            db.commit()
            return False
        sent = send_contract_confirmation(
            db,
            workspace_id=workspace_id,
            stripe_subscription_id=subscription.stripe_subscription_id,
            plan=PlanTier(subscription.plan),
            remote=None,
            app_url=app_url,
            now=now,
            ordered_at=as_utc(subscription.created_at),
            mailer=mailer,
        )
        db.commit()
        return sent
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.warning("contract_confirmation_retry_failed error=%s", type(exc).__name__)
        return False


# --- fall back to Free after the grace period (finding 8) ---------------------

DOWNGRADE_NOTICE_ACTION = "billing.downgrade_to_free.notified"
# The daily reconcile sends the notice within a day of the grace period ending
# (a failed send is retried the next day). An episode that ended longer ago is
# history, for instance from before billing was switched on: no stale e-mail.
DOWNGRADE_NOTICE_WINDOW = timedelta(days=7)


def _notice_actor(db: Session, workspace_id: UUID, *, now: datetime) -> UUID | None:
    """The user an audit row of a system-made notice is attributed to: the user
    who ordered, else the workspace owner."""
    checkout = latest_checkout_record(db, workspace_id, not_after=now)
    if checkout is not None:
        return checkout.actor_user_id
    return db.scalar(select(Membership.user_id).where(
        Membership.workspace_id == workspace_id,
        Membership.role == "owner",
        Membership.status == "active",
    ).order_by(Membership.created_at).limit(1))


def notify_downgraded_to_free(
    db: Session,
    workspace_id: UUID,
    *,
    mailer: Any = None,
    now: datetime,
    app_url: str | None = None,
) -> bool:
    """Tell the customer, once per failed-payment episode, that the 14-day grace
    period is over and the workspace is on the Free plan. Data stays.

    The episode is the workspace's newest subscription whose ``grace_ends_at``
    (set when it turned ``past_due``, cleared when it is paid again) has passed
    while it is not entitled. The marker that it went out is an audit row
    (``billing.downgrade_to_free.notified``, target = subscription and grace
    end), staged and committed only after the provider accepted the message, so
    a failed send is tried again by the next daily reconcile. Never raises.
    ``app_url`` defaults to ``PORTFYL_APP_URL``. True when a message was sent.
    """
    try:
        subscription = db.scalar(
            select(Subscription)
            .where(Subscription.workspace_id == workspace_id)
            .order_by(Subscription.created_at.desc(), Subscription.id.desc())
            .limit(1)
        )
        grace_ends_at = as_utc(subscription.grace_ends_at) if subscription and subscription.grace_ends_at else None
        if (
            subscription is None
            or grace_ends_at is None
            or grace_ends_at > as_utc(now)
            or as_utc(now) - grace_ends_at > DOWNGRADE_NOTICE_WINDOW
            or subscription.status in ("active", "trialing")
        ):
            db.commit()
            return False
        target = f"{subscription.stripe_subscription_id}@{grace_ends_at.date().isoformat()}"
        if _confirmation_marker(db, workspace_id, DOWNGRADE_NOTICE_ACTION, target) is not None:
            db.commit()
            return False
        customer = db.scalar(select(BillingCustomer).where(BillingCustomer.workspace_id == workspace_id))
        to = customer.notice_email if customer else None
        if not to:
            logger.warning("downgrade_notice_skipped reason=no_recipient")
            db.commit()
            return False
        actor = _notice_actor(db, workspace_id, now=now)
        if actor is None:
            logger.warning("downgrade_notice_skipped reason=no_actor")
            db.commit()
            return False
        lang = normalize_language(customer.notice_lang)
        plan = plan_display_name(subscription.plan)
        plan_value = subscription.plan
        base_url = app_url or BillingConfig.from_env(os.environ).app_url
        # Hand the pooled connection back before the outbound call.
        db.commit()
        sent = send_account_notice(
            EmailKind.SUBSCRIPTION_DOWNGRADED,
            to=to,
            lang=lang,
            params={"email": to, "plan": plan, "date": grace_ends_at},
            action_url=f"{base_url}/pricing",
            mailer=mailer,
        )
        if sent:
            record_audit_event(
                db,
                actor_user_id=actor,
                workspace_id=workspace_id,
                action=DOWNGRADE_NOTICE_ACTION,
                target_type="subscription",
                target_id=target,
                metadata={"plan": plan_value, "lang": lang},
            )
            db.commit()
        return sent
    except Exception as exc:  # noqa: BLE001 - a notice must never fail the reconcile
        db.rollback()
        logger.warning("downgrade_notice_failed error=%s", type(exc).__name__)
        return False
