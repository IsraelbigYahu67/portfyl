"""Cloud-only billing API: Stripe Managed Payments checkout, Customer Portal
and the Stripe webhook.

Stripe (through Link) is the merchant of record. Portfyl never sees card
data; it creates hosted Checkout / Portal sessions and projects the
resulting Subscription into `subscriptions` (billing_sync.py), from which
entitlements.resolve_entitlements derives the plan.
"""

from __future__ import annotations

import logging
import re
import uuid
from datetime import datetime, timezone
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from account_deletion import (
    # The same refund-then-cancel steps a deletion inside the withdrawal window
    # runs, so a withdrawal that keeps the workspace behaves identically.
    _cancel_subscription_before_erasure as cancel_subscription_now,
    _refund_subscription_payments as refund_all_payments,
)
from audit import record_audit_event
from billing_config import (
    CHECKOUT_CONSENT_VERSION,
    MONTHLY_PRICE_CENTS,
    BillingConfig,
    as_utc,
    withdrawal_ends_at,
    withdrawal_open,
)
from billing_notices import apply_notice_target, notify_past_due_if_needed, plan_display_name, withdrawal_notice_params
from billing_preview import downgrade_preview
from billing_withdrawal import checkout_consent_version, find_withdrawable_order, preview_payload, split_payments
from billing_sync import (
    ENTITLED_STATUSES,
    BillingDataError,
    apply_subscription,
    fetch_subscription_state,
    live_subscription,
    make_stripe_client,
    resolve_workspace_id,
    reward_referrals_after_commit,
    scope_to_workspace,
    subscription_id_from_event,
    workspace_public_id_of,
)
from database import get_db, release_connection
from emails.catalog import EmailKind, normalize_language
from emails.notify import send_account_notice
from entitlements import resolve_entitlements
from models import BillingCustomer, StripeEvent
from plans import PlanTier
from routers.auth_email import Mailer, get_mailer
from stripe_client import InvalidWebhookSignature, StripeClientProtocol, StripeError, verify_webhook
from tenancy import RequestContext, get_request_context, require_csrf


log = logging.getLogger("portfyl.billing")

router = APIRouter(prefix="/billing", tags=["billing"])
# Mounted separately in main.py: Stripe authenticates with its signature,
# not a session cookie, so this router needs no request context.
webhook_router = APIRouter(prefix="/billing", tags=["billing"])

RELEVANT_EVENT_PREFIXES = ("customer.subscription.", "invoice.", "checkout.session.", "subscription_schedule.")


class CheckoutPayload(BaseModel):
    plan: PlanTier
    # The customer's express request to start the digital service during the
    # 14-day withdrawal period (Directive 2011/83/EU art. 8(8); CZ civil code
    # s. 1824a para. 3). It does NOT remove the withdrawal right for a monthly
    # subscription: starting the service ends the right only on full
    # performance (art. 16(a)), and a monthly subscription is never fully
    # performed inside the 14 days. On withdrawal Portfyl refunds the price
    # paid minus the proportionate part for the time already used (art. 14(3);
    # s. 1834; see billing_config.withdrawal_retained_cents), and the pricing
    # page says so (POST /billing/withdraw does the refund). That part is
    # retained only for an order whose stored consent carries the pro-rata
    # wording (art. 14(4)(a)); an order placed under the older "full refund"
    # wording is refunded in full. Managed Payments checkout cannot show custom
    # text, so the consent is collected on the pricing page before
    # redirecting. The server rejects `false`, and the accepted consent and its
    # wording version go into the `billing.checkout.created` audit event, which
    # is where the withdrawal later reads the version from.
    accept_immediate_start: bool = False
    # The app language, for e-mails sent later from a webhook. Anything is
    # accepted; unknown values fall back to English.
    lang: Any = None


class CheckoutConfirmPayload(BaseModel):
    session_id: str = Field(min_length=1, max_length=255)


class PlanChangePayload(BaseModel):
    plan: PlanTier


# Stripe's own cancellation-feedback values, so the answer can be passed on
# to Stripe's Dashboard reports unchanged.
CancelReason = Literal[
    "too_expensive", "unused", "missing_features", "switched_service",
    "too_complex", "low_quality", "customer_service", "other",
]


class CancelPayload(BaseModel):
    # One optional question; ``None`` means the customer skipped it.
    reason: CancelReason | None = None
    comment: str | None = Field(default=None, max_length=500)
    lang: Any = None


# A plausible single address: no whitespace or header-injection characters, a
# dotted domain. Not a full RFC 5322 check; the mail provider rejects the rest.
_CONTACT_EMAIL = re.compile(
    r"^[^@\s<>,;:\"'()\[\]\\]{1,64}@"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)+$"
)


class WithdrawPayload(BaseModel):
    """The withdrawal form (CZ civil code s. 1830a, from 2027-01-01). Both
    fields are optional: the account holder is identified by the session."""

    lang: Any = None
    full_name: str | None = Field(default=None, max_length=200)
    contact_email: str | None = Field(default=None, max_length=254)

    @field_validator("full_name", mode="before")
    @classmethod
    def _clean_name(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @field_validator("contact_email", mode="before")
    @classmethod
    def _clean_contact_email(cls, value: Any) -> Any:
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @field_validator("contact_email")
    @classmethod
    def _check_contact_email(cls, value: str | None) -> str | None:
        if value is not None and not _CONTACT_EMAIL.match(value):
            raise ValueError("contact_email must be a valid e-mail address")
        return value


def get_billing_config(request: Request) -> BillingConfig:
    return request.app.state.billing_config


def get_stripe_client(config: BillingConfig = Depends(get_billing_config)) -> StripeClientProtocol:
    if not config.enabled:
        raise HTTPException(status_code=503, detail={"code": "billing_unavailable"})
    return make_stripe_client(config)


def _require_owner(context: RequestContext) -> None:
    if context.membership.role != "owner":
        raise HTTPException(status_code=403, detail={"code": "workspace_owner_required"})


def _stripe_unavailable(exc: StripeError) -> HTTPException:
    log.warning("stripe_request_failed status=%s code=%s", exc.status, exc.code)
    return HTTPException(status_code=502, detail={"code": "payment_provider_unavailable"})


def _status_payload(
    db: Session, request: Request, context: RequestContext, *, now: datetime | None = None,
) -> dict:
    config: BillingConfig = request.app.state.billing_config
    access = resolve_entitlements(db, edition=request.app.state.portfyl_edition, workspace_id=context.workspace.id)
    subscription = live_subscription(db, context.workspace.id)
    has_customer = db.scalar(
        select(BillingCustomer.id).where(BillingCustomer.workspace_id == context.workspace.id)
    ) is not None
    # `ordered_at` is the creation time of the local subscription row. The row
    # is written when Portfyl first projects the Stripe Subscription (checkout
    # confirmation or the first webhook, i.e. within seconds of the first paid
    # order), and a plan change updates the same row, so it stays the first
    # order. Late projection (a lost webhook until the daily reconcile) pushes
    # it later, which favours the customer. The opposite also happens: an
    # `incomplete` payment (3DS, up to ~23 h) can have a row BEFORE it is paid,
    # so the window can end that many hours earlier than 14 days after the paid
    # order. The server clock decides `withdrawal_open`; the browser never does.
    # `withdrawal_ends_at` counts calendar days (CZ civil code s. 1829, 605,
    # 607): D+14 (D = the local date of the order), moved to the next working
    # day when it is a weekend or public holiday, ends at the LATEST end of that
    # day in any EU time zone and is never shorter than 14 x 24 h (see
    # billing_config.withdrawal_ends_at; deliberately generous).
    ordered_at = as_utc(subscription.created_at) if subscription is not None else None
    ends_at = withdrawal_ends_at(ordered_at)
    now = now or datetime.now(timezone.utc)
    # The withdrawal function is not tied to the live subscription: it stays
    # available for the whole period after ANY paid order, also after the
    # customer cancelled it or it ended (Directive 2011/83 art. 11a). Hence its
    # own, separate key, which is `null` once the order was withdrawn.
    withdrawal_window = find_withdrawable_order(db, context.workspace.id, now).window_payload()
    return {
        **access.payload(),
        "billing_enabled": config.enabled,
        "can_manage_billing": context.membership.role == "owner",
        "has_billing_account": has_customer,
        "consent_version": CHECKOUT_CONSENT_VERSION,
        # Dunning (roadmap 127/191): the live subscription's last payment
        # failed and Stripe is retrying. Plain boolean for the in-app banner.
        "past_due": subscription is not None and subscription.status == "past_due",
        "prices": {
            "currency": "eur",
            "monthly_cents": {plan.value: cents for plan, cents in MONTHLY_PRICE_CENTS.items()},
        },
        "subscription": None if subscription is None else {
            "plan": subscription.plan,
            "status": subscription.status,
            "current_period_end": (
                subscription.current_period_end.isoformat() if subscription.current_period_end else None
            ),
            "cancel_at_period_end": bool(subscription.cancel_at_period_end),
            "grace_ends_at": subscription.grace_ends_at.isoformat() if subscription.grace_ends_at else None,
            "scheduled_plan": subscription.scheduled_plan,
            "scheduled_change_at": (
                subscription.scheduled_change_at.isoformat() if subscription.scheduled_change_at else None
            ),
            "ordered_at": ordered_at.isoformat() if ordered_at else None,
            "withdrawal_ends_at": ends_at.isoformat() if ends_at else None,
            "withdrawal_open": withdrawal_open(ordered_at, now),
        },
        "withdrawal_window": withdrawal_window,
    }


@router.get("/status")
def billing_status(
    request: Request,
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
):
    return _status_payload(db, request, context)


@router.post("/checkout")
def create_checkout(
    payload: CheckoutPayload,
    db: Session = Depends(get_db),
    context: RequestContext = Depends(require_csrf),
    config: BillingConfig = Depends(get_billing_config),
    client: StripeClientProtocol = Depends(get_stripe_client),
):
    _require_owner(context)
    if payload.plan is PlanTier.FREE:
        raise HTTPException(status_code=422, detail={"code": "paid_plan_required"})
    if not payload.accept_immediate_start:
        raise HTTPException(status_code=422, detail={"code": "immediate_start_consent_required"})
    if live_subscription(db, context.workspace.id) is not None:
        # Plan changes and cancellation of an existing subscription go
        # through the Customer Portal, never a second Checkout.
        raise HTTPException(status_code=409, detail={"code": "subscription_exists"})

    workspace_public_id = str(context.workspace.public_id)
    customer = db.scalar(select(BillingCustomer).where(BillingCustomer.workspace_id == context.workspace.id))
    customer_id = customer.stripe_customer_id if customer else None
    release_connection(db, commit_pending=True)
    try:
        if customer_id is None:
            remote_customer = client.create_customer(
                email=context.user.email,
                workspace_public_id=workspace_public_id,
                idempotency_key=f"customer:{workspace_public_id}",
            )
            customer_id = remote_customer["id"]
        # Repeated clicks within the same ten minutes reuse one session.
        bucket = int(datetime.now(timezone.utc).timestamp() // 600)
        session = client.create_checkout_session(
            {
                "mode": "subscription",
                "managed_payments": {"enabled": True},
                "customer": customer_id,
                "client_reference_id": workspace_public_id,
                "line_items": [{"price": config.price_id(payload.plan), "quantity": 1}],
                "metadata": {"portfyl_workspace_id": workspace_public_id, "portfyl_plan": payload.plan.value},
                "subscription_data": {"metadata": {"portfyl_workspace_id": workspace_public_id}},
                "success_url": f"{config.app_url}/pricing?checkout=success&session_id={{CHECKOUT_SESSION_ID}}",
                "cancel_url": f"{config.app_url}/pricing?checkout=canceled",
            },
            idempotency_key=f"checkout:{workspace_public_id}:{payload.plan.value}:{bucket}",
        )
    except StripeError as exc:
        raise _stripe_unavailable(exc) from exc

    if customer is None:
        new_customer = BillingCustomer(workspace_id=context.workspace.id, stripe_customer_id=customer_id)
        apply_notice_target(new_customer, email=context.user.email, lang=payload.lang)
        db.add(new_customer)
        try:
            db.flush()
        except IntegrityError:
            # A concurrent request stored the same customer first.
            db.rollback()
    else:
        apply_notice_target(customer, email=context.user.email, lang=payload.lang)
    record_audit_event(
        db,
        actor_user_id=context.user.id,
        workspace_id=context.workspace.id,
        action="billing.checkout.created",
        target_type="workspace",
        target_id=workspace_public_id,
        metadata={
            "plan": payload.plan.value,
            "immediate_start_consent": payload.accept_immediate_start,
            "consent_version": CHECKOUT_CONSENT_VERSION,
        },
    )
    db.commit()
    return {"url": session["url"]}


@router.post("/checkout/confirm")
def confirm_checkout(
    payload: CheckoutConfirmPayload,
    request: Request,
    db: Session = Depends(get_db),
    context: RequestContext = Depends(require_csrf),
    config: BillingConfig = Depends(get_billing_config),
    client: StripeClientProtocol = Depends(get_stripe_client),
):
    """Called by the pricing page after Stripe redirects back, so the new
    plan is active immediately instead of whenever the webhook lands."""
    release_connection(db, commit_pending=True)
    try:
        session = client.retrieve_checkout_session(payload.session_id)
    except StripeError as exc:
        if exc.status == 404:
            raise HTTPException(status_code=404, detail={"code": "checkout_not_found"}) from exc
        raise _stripe_unavailable(exc) from exc
    if session.get("client_reference_id") != str(context.workspace.public_id):
        raise HTTPException(status_code=404, detail={"code": "checkout_not_found"})
    subscription_id = session.get("subscription")
    if isinstance(subscription_id, dict):
        subscription_id = subscription_id.get("id")
    if session.get("status") == "complete" and subscription_id:
        try:
            remote, schedule = fetch_subscription_state(client, subscription_id)
        except StripeError as exc:
            raise _stripe_unavailable(exc) from exc
        try:
            apply_subscription(
                db, workspace_id=context.workspace.id, remote=remote, config=config, schedule=schedule,
            )
            db.commit()
        except BillingDataError as exc:
            db.rollback()
            log.error("checkout_confirm_quarantined subscription=%s reason=%s", subscription_id, exc)
        except IntegrityError:
            db.rollback()  # the webhook stored it concurrently; the status below reflects it
    return {"checkout_status": session.get("status"), **_status_payload(db, request, context)}


@router.post("/change-plan")
def change_plan(
    payload: PlanChangePayload,
    request: Request,
    db: Session = Depends(get_db),
    context: RequestContext = Depends(require_csrf),
    config: BillingConfig = Depends(get_billing_config),
    client: StripeClientProtocol = Depends(get_stripe_client),
):
    """Book a switch between the paid plans for the end of the paid period.

    No proration: the current plan runs until the period ends and the new
    plan's price is charged from the next renewal. Choosing the current plan
    again withdraws a booked change.
    """
    _require_owner(context)
    if payload.plan is PlanTier.FREE:
        # Moving to Free is a cancellation, done in the Customer Portal.
        raise HTTPException(status_code=422, detail={"code": "paid_plan_required"})
    subscription = live_subscription(db, context.workspace.id)
    if subscription is None or subscription.status not in ENTITLED_STATUSES:
        raise HTTPException(status_code=409, detail={"code": "no_active_subscription"})
    if subscription.cancel_at_period_end:
        raise HTTPException(status_code=409, detail={"code": "subscription_canceling"})
    subscription_id = subscription.stripe_subscription_id
    workspace_public_id = str(context.workspace.public_id)
    release_connection(db, commit_pending=True)

    try:
        remote, schedule = fetch_subscription_state(client, subscription_id)
        items = (remote.get("items") or {}).get("data") or []
        current_price = items[0]["price"]["id"] if len(items) == 1 else None
        current_plan = config.plan_for_price(current_price)
        if current_plan is None:
            raise HTTPException(status_code=409, detail={"code": "subscription_not_changeable"})
        if payload.plan is current_plan:
            if schedule is not None:
                client.release_schedule(schedule["id"])
        else:
            if schedule is None:
                # A fresh key per booking: Stripe replays a reused key's first
                # response, which after a withdrawal is a released schedule.
                schedule = client.create_schedule_from_subscription(
                    subscription_id, idempotency_key=f"schedule:{subscription_id}:{uuid.uuid4().hex}",
                )
            phase = schedule.get("current_phase") or {}
            metadata = {"portfyl_workspace_id": workspace_public_id}
            client.update_schedule(schedule["id"], {
                "end_behavior": "release",
                "proration_behavior": "none",
                "phases": [
                    {
                        "items": [{"price": current_price, "quantity": 1}],
                        "start_date": phase["start_date"],
                        "end_date": phase["end_date"],
                        "proration_behavior": "none",
                        "metadata": metadata,
                    },
                    {
                        "items": [{"price": config.price_id(payload.plan), "quantity": 1}],
                        "duration": {"interval": "month", "interval_count": 1},
                        "proration_behavior": "none",
                        "metadata": metadata,
                    },
                ],
            })
        remote, schedule = fetch_subscription_state(client, subscription_id)
    except StripeError as exc:
        raise _stripe_unavailable(exc) from exc

    try:
        apply_subscription(db, workspace_id=context.workspace.id, remote=remote, config=config, schedule=schedule)
    except BillingDataError as exc:
        db.rollback()
        log.error("change_plan_quarantined subscription=%s reason=%s", subscription_id, exc)
        raise HTTPException(status_code=409, detail={"code": "subscription_not_changeable"}) from exc
    record_audit_event(
        db,
        actor_user_id=context.user.id,
        workspace_id=context.workspace.id,
        action="billing.plan_change.scheduled" if payload.plan is not current_plan else "billing.plan_change.withdrawn",
        target_type="workspace",
        target_id=workspace_public_id,
        metadata={"from": current_plan.value, "to": payload.plan.value},
    )
    result = _status_payload(db, request, context)
    db.commit()
    return result


@router.get("/downgrade-preview")
def downgrade_preview_endpoint(
    plan: Annotated[PlanTier, Query()],
    request: Request,
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
):
    """What moving to ``plan`` would take away: lost capabilities and the
    resources that turn read-only. Changes nothing; works with billing off."""
    access = resolve_entitlements(db, edition=request.app.state.portfyl_edition, workspace_id=context.workspace.id)
    return downgrade_preview(
        db, workspace_id=context.workspace.id, current_plan=access.plan, target_plan=plan,
    )


@router.post("/cancel")
def cancel_subscription_at_period_end(
    payload: CancelPayload,
    request: Request,
    db: Session = Depends(get_db),
    context: RequestContext = Depends(require_csrf),
    client: StripeClientProtocol = Depends(get_stripe_client),
    config: BillingConfig = Depends(get_billing_config),
):
    """Cancel at the end of the paid period (no refund), with the optional
    one-question reason. Idempotent. The reason goes to Stripe's cancellation
    details and, as a code only, to the audit log."""
    _require_owner(context)
    subscription = live_subscription(db, context.workspace.id)
    if subscription is None:
        raise HTTPException(status_code=409, detail={"code": "no_active_subscription"})
    workspace_public_id = str(context.workspace.public_id)
    plan_value = subscription.plan
    subscription_id = subscription.stripe_subscription_id
    if not subscription.cancel_at_period_end:
        release_connection(db, commit_pending=True)
        try:
            remote, schedule = fetch_subscription_state(client, subscription_id)
            if schedule is not None:
                # Stripe refuses to change a subscription a schedule manages;
                # cancelling also withdraws any booked plan switch.
                client.release_schedule(schedule["id"])
            update: dict[str, Any] = {"cancel_at_period_end": True}
            if payload.reason or payload.comment:
                update["cancellation_details"] = {"feedback": payload.reason, "comment": payload.comment or None}
            client.update_subscription(subscription_id, update)
            remote, schedule = fetch_subscription_state(client, subscription_id)
        except StripeError as exc:
            raise _stripe_unavailable(exc) from exc
        try:
            apply_subscription(db, workspace_id=context.workspace.id, remote=remote, config=config, schedule=schedule)
        except BillingDataError as exc:
            db.rollback()
            log.error("cancel_quarantined subscription=%s reason=%s", subscription_id, exc)
            raise HTTPException(status_code=409, detail={"code": "subscription_not_changeable"}) from exc
        customer = db.scalar(select(BillingCustomer).where(BillingCustomer.workspace_id == context.workspace.id))
        if customer is not None:
            apply_notice_target(customer, email=context.user.email, lang=payload.lang)
        record_audit_event(
            db,
            actor_user_id=context.user.id,
            workspace_id=context.workspace.id,
            action="billing.cancellation.requested",
            target_type="workspace",
            target_id=workspace_public_id,
            metadata={
                "plan": plan_value,
                "reason": payload.reason or "skipped",
                "has_comment": bool(payload.comment),
            },
        )
    result = _status_payload(db, request, context)
    db.commit()
    return result


@router.get("/withdrawal-preview")
def withdrawal_preview(
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
    client: StripeClientProtocol = Depends(get_stripe_client),
):
    """What a withdrawal sent right now would refund and retain, computed with
    the same function the refund uses (``billing_withdrawal``), at the server's
    "now". The dialogs for withdrawing and for deleting the workspace inside the
    14 days show these two amounts and can only be confirmed after they are on
    screen. Changes nothing. ``refund_cents`` / ``retained_cents`` are ``None``
    when nothing was paid. The final amounts follow the moment the withdrawal
    is sent, a few cents later at most."""
    _require_owner(context)
    now = datetime.now(timezone.utc)
    lookup = find_withdrawable_order(db, context.workspace.id, now)
    if lookup.subscription is None:
        raise HTTPException(status_code=409, detail={"code": lookup.refusal})
    subscription = lookup.subscription
    ordered_at = lookup.ordered_at
    consent_version = checkout_consent_version(db, context.workspace.id, ordered_at)
    subscription_id = subscription.stripe_subscription_id
    release_connection(db, commit_pending=True)
    try:
        payments = client.list_paid_payments(subscription_id)
    except StripeError as exc:
        raise _stripe_unavailable(exc) from exc
    splits = split_payments(
        payments, service_started_at=ordered_at, withdrawal_sent_at=now, consent_version=consent_version,
    )
    return {"withdrawal_open": True, **preview_payload(splits, computed_at=now)}


@router.post("/withdraw")
def withdraw_from_contract(
    payload: WithdrawPayload,
    request: Request,
    db: Session = Depends(get_db),
    context: RequestContext = Depends(require_csrf),
    client: StripeClientProtocol = Depends(get_stripe_client),
    config: BillingConfig = Depends(get_billing_config),
    mailer: Mailer | None = Depends(get_mailer),
):
    """Withdraw from the subscription contract (EU 2023/2673 "withdrawal
    function"): inside the 14 days after the order every payment is refunded
    minus the proportionate part for the time used (nothing is retained without
    the stored pro-rata consent) and the subscription ends now. The refund is
    created in this request, not batched later. The workspace stays and falls
    to Free. The time used runs to the moment this request arrived (``now``),
    when the customer sent the withdrawal.

    The function works for the whole period after a paid order that was not
    withdrawn yet, also when the customer cancelled the subscription meanwhile
    (``cancel_at_period_end``), the subscription already ended or the workspace
    is on Free (``billing_withdrawal.find_withdrawable_order``). Errors (409):
    ``no_active_subscription`` (nothing was ever paid), ``withdrawal_window_closed``
    and ``withdrawal_already_done``.

    The server clock decides whether the window is open. The request is
    audited before Stripe is called (``billing.withdrawal.requested`` is the
    moment the withdrawal was received), and again with the outcome. A refund
    failure leaves the subscription untouched; a cancel failure after a refund
    is repaired by a retry (the refund is idempotent). The confirmation of
    receipt (contract, receipt date and time in Czech local time, refund) is
    sent after the commit, best effort, to the account address and, when the
    optional form named a different ``contact_email``, to that one too.
    """
    _require_owner(context)
    now = datetime.now(timezone.utc)
    lookup = find_withdrawable_order(db, context.workspace.id, now)
    if lookup.subscription is None:
        raise HTTPException(status_code=409, detail={"code": lookup.refusal})
    subscription = lookup.subscription

    workspace_public_id = str(context.workspace.public_id)
    workspace_id = context.workspace.id
    subscription_id = subscription.stripe_subscription_id
    plan_value = subscription.plan
    # A subscription Stripe already reports as cancelled needs no cancelling.
    already_cancelled = subscription.status == "canceled"
    ordered_at = lookup.ordered_at
    lang = normalize_language(payload.lang)
    email = context.user.email
    # The consent wording the customer accepted before paying decides whether
    # the proportionate part may be retained (art. 14(4)(a)).
    consent_version = checkout_consent_version(db, workspace_id, ordered_at)
    # Receipt of the withdrawal (s. 1830a): the exact UTC time is recorded in
    # the audit before Stripe is called. The raw contact e-mail is never
    # logged, only whether one was given.
    record_audit_event(
        db,
        actor_user_id=context.user.id,
        workspace_id=workspace_id,
        action="billing.withdrawal.requested",
        target_type="workspace",
        target_id=workspace_public_id,
        metadata={
            "plan": plan_value,
            "subscription_id": subscription_id,
            "received_at": now.isoformat(),
            "full_name": payload.full_name,
            "contact_email_given": payload.contact_email is not None,
        },
    )
    # The receipt must survive a failing Stripe call below.
    release_connection(db, commit_pending=True)
    try:
        outcome = refund_all_payments(
            client, subscription_id, now=now,
            service_started_at=ordered_at, consent_version=consent_version,
            withdrawal_sent_at=now,
        )
        if not already_cancelled:
            cancel_subscription_now(
                client, subscription_id, workspace_ref=workspace_public_id, refunded=outcome.refunded,
            )
        remote, schedule = fetch_subscription_state(client, subscription_id)
    except StripeError as exc:
        raise _stripe_unavailable(exc) from exc

    try:
        apply_subscription(db, workspace_id=workspace_id, remote=remote, config=config, schedule=schedule)
    except BillingDataError as exc:
        db.rollback()
        # Money is already back and the subscription cancelled; the daily
        # reconcile or the webhook converges the local row.
        log.error("withdrawal_quarantined subscription=%s reason=%s", subscription_id, exc)
    customer = db.scalar(select(BillingCustomer).where(BillingCustomer.workspace_id == workspace_id))
    if customer is not None:
        apply_notice_target(customer, email=email, lang=payload.lang)
    record_audit_event(
        db,
        actor_user_id=context.user.id,
        workspace_id=workspace_id,
        action="billing.withdrawal.completed",
        target_type="workspace",
        target_id=workspace_public_id,
        metadata={
            "plan": plan_value,
            "subscription_id": subscription_id,
            "refunded": outcome.refunded,
            "amount_cents": outcome.amount_cents,
            "retained_cents": outcome.retained_cents,
            "consent_version": consent_version,
            "currency": outcome.currency,
        },
    )
    result = _status_payload(db, request, context)
    db.commit()

    release_connection(db)
    notice_params = withdrawal_notice_params(
        email=email, plan=plan_value, received_at=now, lang=lang,
        amount_cents=outcome.amount_cents, currency=outcome.currency,
        ordered_at=ordered_at, retained_cents=outcome.retained_cents,
        refunded=outcome.refunded,
    )
    recipients = [email]
    if payload.contact_email and payload.contact_email.lower() != email.lower():
        recipients.append(payload.contact_email)
    # Best effort: the withdrawal stands even if no e-mail goes out, but the
    # app must not claim a confirmation was sent when none was.
    sent = [
        send_account_notice(
            EmailKind.WITHDRAWAL_CONFIRMED,
            to=recipient,
            lang=lang,
            params=notice_params,
            mailer=mailer,
        )
        for recipient in recipients
    ]
    return {
        **result,
        "withdrawal": {
            "received_at": now.isoformat(),
            "confirmation_sent": any(sent),
            "refunded": outcome.refunded,
            "amount_cents": outcome.amount_cents if outcome.refunded else None,
            "retained_cents": outcome.retained_cents,
            "currency": outcome.currency,
        },
    }


@router.post("/portal")
def create_portal(
    db: Session = Depends(get_db),
    context: RequestContext = Depends(require_csrf),
    config: BillingConfig = Depends(get_billing_config),
    client: StripeClientProtocol = Depends(get_stripe_client),
):
    _require_owner(context)
    customer = db.scalar(select(BillingCustomer).where(BillingCustomer.workspace_id == context.workspace.id))
    if customer is None:
        raise HTTPException(status_code=404, detail={"code": "billing_account_not_found"})
    customer_id = customer.stripe_customer_id
    release_connection(db, commit_pending=True)
    try:
        session = client.create_portal_session(customer_id=customer_id, return_url=f"{config.app_url}/pricing")
    except StripeError as exc:
        raise _stripe_unavailable(exc) from exc
    return {"url": session["url"]}


async def _raw_body(request: Request) -> bytes:
    # The signature covers the exact bytes Stripe sent, so read them before
    # any JSON parsing. Async only to await the body; it touches no database.
    return await request.body()


def _mark(db: Session, row: StripeEvent, status: str, error: str | None = None) -> None:
    row.status = status
    row.last_error = error
    if status in ("processed", "ignored"):
        row.processed_at = datetime.now(timezone.utc)
    db.commit()


@webhook_router.post("/webhook")
def stripe_webhook(
    payload: bytes = Depends(_raw_body),
    stripe_signature: Annotated[str | None, Header(alias="Stripe-Signature")] = None,
    db: Session = Depends(get_db),
    config: BillingConfig = Depends(get_billing_config),
):
    if not config.enabled or not config.webhook_secret:
        raise HTTPException(status_code=503, detail={"code": "billing_unavailable"})
    try:
        event = verify_webhook(payload, stripe_signature, config.webhook_secret)
    except InvalidWebhookSignature as exc:
        raise HTTPException(status_code=400, detail={"code": "invalid_signature"}) from exc
    event_id = event.get("id")
    event_type = event.get("type") or ""
    if not event_id or bool(event.get("livemode")) != config.livemode:
        raise HTTPException(status_code=400, detail={"code": "event_mode_mismatch"})

    subscription_id = subscription_id_from_event(event)
    row = db.scalar(select(StripeEvent).where(StripeEvent.stripe_event_id == event_id))
    if row is None:
        row = StripeEvent(stripe_event_id=event_id, event_type=event_type, object_id=subscription_id)
        db.add(row)
        try:
            db.commit()
        except IntegrityError:
            # A parallel delivery of the same event is being handled.
            db.rollback()
            return {"received": True, "duplicate": True}
    elif row.status in ("processed", "ignored", "quarantined"):
        return {"received": True, "duplicate": True}

    if not event_type.startswith(RELEVANT_EVENT_PREFIXES) or not subscription_id:
        _mark(db, row, "ignored")
        return {"received": True}

    row.attempts += 1
    db.commit()
    release_connection(db)
    try:
        remote, schedule = fetch_subscription_state(make_stripe_client(config), subscription_id)
    except StripeError as exc:
        if exc.transient:
            _mark(db, row, "failed", exc.code or "stripe_unavailable")
            # Non-2xx makes Stripe redeliver the event with backoff.
            raise HTTPException(status_code=503, detail={"code": "retry_later"}) from exc
        _mark(db, row, "quarantined", exc.code or "stripe_error")
        return {"received": True}

    workspace_public_id = workspace_public_id_of(remote)
    workspace_id = resolve_workspace_id(db, workspace_public_id) if workspace_public_id else None
    if workspace_id is None:
        log.error("stripe_webhook_unmapped event=%s subscription=%s", event_id, subscription_id)
        _mark(db, row, "quarantined", "workspace_not_found")
        return {"received": True}

    scope_to_workspace(db, workspace_id)
    try:
        apply_subscription(db, workspace_id=workspace_id, remote=remote, config=config, schedule=schedule)
    except BillingDataError as exc:
        db.rollback()
        log.error("stripe_webhook_quarantined event=%s subscription=%s reason=%s", event_id, subscription_id, exc)
        _mark(db, row, "quarantined", str(exc)[:200])
        return {"received": True}
    except IntegrityError as exc:
        db.rollback()
        _mark(db, row, "failed", "concurrent_update")
        raise HTTPException(status_code=503, detail={"code": "retry_later"}) from exc
    _mark(db, row, "processed")
    # Dunning e-mail on a first past_due (best effort, commits only its mark).
    notify_past_due_if_needed(db, workspace_id, app_url=config.app_url)
    # Last: it moves the session's workspace scope to the referrer's. A no-op
    # while PORTFYL_REFERRALS_ENABLED is off.
    reward_referrals_after_commit(db)
    return {"received": True}
