"""Payment readiness (roadmap W6): withdrawal button, cancellation with a
reason, downgrade preview, dunning e-mail. Stripe and the mailer are faked."""

from __future__ import annotations

import json
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy import select

import routers.billing as billing_router
from billing_config import BillingConfig
from billing_notices import notify_past_due_if_needed
from billing_sync import apply_subscription
from emails import notify
from entitlements import resolve_entitlements
from edition import Edition
from models import AuditLog, BillingCustomer, Portfolio, Subscription
from plans import PlanTier
from stripe_client import StripeError
from tenancy import RequestContextError
from tests.test_billing import (  # noqa: F401 - fixtures are imported by name
    ENV,
    NOW,
    FakeStripe,
    _add_customer,
    _fake_request,
    _remote,
    _signature,
    _subscribed,
    webhook,
)


@pytest.fixture
def config() -> BillingConfig:
    return BillingConfig.from_env(ENV)


class RecordingTransport:
    def __init__(self, ok=True):
        self.ok = ok
        self.sent = []

    def available(self):
        return True

    def send(self, *, to, email, tag):
        if not self.ok:
            raise RuntimeError("brevo down")
        self.sent.append(SimpleNamespace(to=to, subject=email.subject, text=email.text, html=email.html, tag=tag))
        return "msg_1"


def _mailer(ok=True):
    return SimpleNamespace(transport=RecordingTransport(ok=ok))


class RefundingStripe(FakeStripe):
    """FakeStripe that models payments, refunds, cancellation and updates."""

    def __init__(self, *args, payments=None, refund_error: StripeError | None = None, **kwargs):
        super().__init__(*args, **kwargs)
        self.payments = payments if payments is not None else [
            {"kind": "payment_intent", "id": "pi_1", "amount_cents": 599, "currency": "eur", "invoice": "in_1"},
        ]
        self.refund_error = refund_error
        self.refunds = []
        self.updates = []
        self.cancelled = []

    def list_paid_payments(self, subscription_id):
        return self.payments

    def list_refunds(self, *, payment_intent=None, charge=None):
        return []

    def create_refund(self, *, payment_intent=None, charge=None, amount=None, idempotency_key):
        if self.refund_error is not None:
            raise self.refund_error
        self.refunds.append(payment_intent or charge)
        return {"id": "re_1", "status": "succeeded", "amount": 599, "currency": "eur"}

    def cancel_subscription(self, subscription_id):
        self.cancelled.append(subscription_id)
        sub = self.subscriptions[subscription_id]
        sub["status"] = "canceled"
        sub["ended_at"] = int(NOW.timestamp())
        return sub

    def update_subscription(self, subscription_id, params):
        self.updates.append(params)
        sub = self.subscriptions[subscription_id]
        if params.get("cancel_at_period_end"):
            sub["cancel_at_period_end"] = True
        return sub


def _subscribed_refundable(db, request_context, config, **extra):
    base = _subscribed(db, request_context, config, **extra)
    return RefundingStripe(subscriptions=base.subscriptions)


def _withdraw(db, request_context, config, stripe, mailer=None, lang="cs"):
    return billing_router.withdraw_from_contract(
        billing_router.WithdrawPayload(lang=lang),
        _fake_request(config),
        db=db, context=request_context, client=stripe, config=config, mailer=mailer or _mailer(),
    )


def _actions(db):
    # The contract confirmation leaves its own audit row on activation
    # (test_contract_confirmation.py); these tests are about what follows it.
    return sorted(
        row.action for row in db.scalars(select(AuditLog)).all()
        if not row.action.startswith("billing.contract_confirmation.")
    )


# ---------------------------------------------------------------------------
# 111 / 110: withdrawal
# ---------------------------------------------------------------------------


def test_withdrawal_refunds_cancels_audits_and_confirms_by_email(
    db_session, request_context, config, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed_refundable(db_session, request_context, config)
    mailer = _mailer()

    result = _withdraw(db_session, request_context, config, stripe, mailer=mailer, lang="cs")

    assert stripe.refunds == ["pi_1"]
    assert stripe.cancelled == ["sub_1"]
    received_at = result["withdrawal"].pop("received_at")
    assert datetime.fromisoformat(received_at).utcoffset() == timedelta(0)
    assert result["withdrawal"].pop("confirmation_sent") is True
    assert result["withdrawal"] == {"refunded": True, "amount_cents": 599, "currency": "eur"}
    assert result["subscription"] is None  # ended: the workspace is back on Free
    row = db_session.scalar(select(Subscription))
    assert row.ended_at is not None and row.status == "canceled"
    access = resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=request_context.workspace.id)
    assert access.plan is PlanTier.FREE
    assert _actions(db_session) == ["billing.withdrawal.completed", "billing.withdrawal.requested"]
    completed = db_session.scalars(select(AuditLog).where(AuditLog.action == "billing.withdrawal.completed")).one()
    assert completed.event_metadata["amount_cents"] == 599

    (message,) = mailer.transport.sent
    assert message.tag == "withdrawal_confirmed" and message.to == request_context.user.email
    assert "5,99 EUR" in message.text  # Czech decimal comma
    assert "Investor" in message.text


def test_withdrawal_email_failure_does_not_undo_the_withdrawal(
    db_session, request_context, config, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed_refundable(db_session, request_context, config)

    result = _withdraw(db_session, request_context, config, stripe, mailer=_mailer(ok=False))

    assert result["withdrawal"]["refunded"] is True
    assert db_session.scalar(select(Subscription)).ended_at is not None


def test_withdrawal_after_the_window_is_refused_without_touching_stripe(
    db_session, request_context, config,
):
    stripe = _subscribed_refundable(db_session, request_context, config)
    row = db_session.scalar(select(Subscription))
    # 20 days: past D+14 even when that day is moved over a weekend/holidays
    row.created_at = datetime.now(timezone.utc) - timedelta(days=20)
    db_session.commit()

    with pytest.raises(HTTPException) as exc:
        _withdraw(db_session, request_context, config, stripe)

    assert exc.value.status_code == 409 and exc.value.detail == {"code": "withdrawal_window_closed"}
    assert stripe.refunds == [] and stripe.cancelled == []
    assert _actions(db_session) == []


def test_withdrawal_needs_a_subscription_and_the_owner(db_session, request_context, config):
    with pytest.raises(HTTPException) as exc:
        _withdraw(db_session, request_context, config, RefundingStripe())
    assert exc.value.detail == {"code": "no_active_subscription"}

    stripe = _subscribed_refundable(db_session, request_context, config)
    request_context.membership.role = "member"
    with pytest.raises(HTTPException) as exc:
        _withdraw(db_session, request_context, config, stripe)
    assert exc.value.status_code == 403
    assert stripe.refunds == []


def test_failed_refund_keeps_the_subscription_but_keeps_the_receipt(db_session, request_context, config):
    stripe = _subscribed_refundable(
        db_session, request_context, config, refund_error=None,
    )
    stripe.refund_error = StripeError("boom", status=500, code="api_error", transient=True)

    with pytest.raises(RequestContextError) as exc:
        _withdraw(db_session, request_context, config, stripe)

    assert exc.value.code == "subscription_refund_failed"
    assert stripe.cancelled == []
    assert db_session.scalar(select(Subscription)).ended_at is None
    # The moment the withdrawal was received is on record even though it failed.
    assert _actions(db_session) == ["billing.withdrawal.requested"]


def test_retry_after_a_refund_that_already_happened_still_cancels(
    db_session, request_context, config, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed_refundable(db_session, request_context, config)
    stripe.refund_error = StripeError("done", status=400, code="charge_already_refunded")
    mailer = _mailer()

    result = _withdraw(db_session, request_context, config, stripe, mailer=mailer, lang="en")

    assert stripe.cancelled == ["sub_1"]
    assert result["withdrawal"]["refunded"] is True and result["withdrawal"]["amount_cents"] is None
    assert "The full amount you paid" in mailer.transport.sent[0].text


def test_withdrawal_with_nothing_paid_just_cancels(db_session, request_context, config, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed_refundable(db_session, request_context, config)
    stripe.payments = []

    result = _withdraw(db_session, request_context, config, stripe)

    result["withdrawal"].pop("received_at")
    assert isinstance(result["withdrawal"].pop("confirmation_sent"), bool)
    assert result["withdrawal"] == {"refunded": False, "amount_cents": None, "currency": None}
    assert stripe.cancelled == ["sub_1"]


# ---------------------------------------------------------------------------
# 190: cancel with a reason
# ---------------------------------------------------------------------------


def _cancel(db, request_context, config, stripe, **payload):
    return billing_router.cancel_subscription_at_period_end(
        billing_router.CancelPayload(**payload),
        _fake_request(config), db=db, context=request_context, client=stripe, config=config,
    )


def test_cancel_sets_cancel_at_period_end_and_records_the_reason(
    db_session, request_context, config, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed_refundable(db_session, request_context, config)

    result = _cancel(
        db_session, request_context, config, stripe, reason="too_expensive", comment="cheaper please", lang="de",
    )

    assert stripe.updates == [{
        "cancel_at_period_end": True,
        "cancellation_details": {"feedback": "too_expensive", "comment": "cheaper please"},
    }]
    assert result["subscription"]["cancel_at_period_end"] is True
    event = db_session.scalars(select(AuditLog).where(AuditLog.action == "billing.cancellation.requested")).one()
    assert event.event_metadata["reason"] == "too_expensive"
    assert "cheaper" not in json.dumps(event.event_metadata)  # free text stays out of the audit log
    customer = db_session.scalar(select(BillingCustomer))
    assert customer.notice_lang == "de" and customer.notice_email == request_context.user.email


def test_cancel_may_skip_the_question_and_is_idempotent(db_session, request_context, config, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed_refundable(db_session, request_context, config)

    _cancel(db_session, request_context, config, stripe)
    assert stripe.updates == [{"cancel_at_period_end": True}]
    again = _cancel(db_session, request_context, config, stripe, reason="other")

    assert len(stripe.updates) == 1  # no second Stripe call
    assert again["subscription"]["cancel_at_period_end"] is True
    events = db_session.scalars(select(AuditLog).where(AuditLog.action == "billing.cancellation.requested")).all()
    assert [e.event_metadata["reason"] for e in events] == ["skipped"]


def test_cancel_releases_a_booked_plan_switch_first(db_session, request_context, config, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed_refundable(db_session, request_context, config)
    billing_router.change_plan(
        billing_router.PlanChangePayload(plan=PlanTier.PRO),
        _fake_request(config), db=db_session, context=request_context, config=config, client=stripe,
    )
    assert stripe.subscriptions["sub_1"]["schedule"]

    result = _cancel(db_session, request_context, config, stripe, reason="unused")

    assert stripe.released == ["sub_sched_1"]
    assert result["subscription"]["scheduled_plan"] is None
    assert result["subscription"]["cancel_at_period_end"] is True


def test_cancel_rejects_unknown_reasons_and_non_owners(db_session, request_context, config):
    with pytest.raises(ValueError):
        billing_router.CancelPayload(reason="because")
    stripe = _subscribed_refundable(db_session, request_context, config)
    request_context.membership.role = "member"
    with pytest.raises(HTTPException) as exc:
        _cancel(db_session, request_context, config, stripe)
    assert exc.value.status_code == 403
    assert stripe.updates == []


# ---------------------------------------------------------------------------
# 129: downgrade preview
# ---------------------------------------------------------------------------


def _preview(db, request_context, config, plan):
    return billing_router.downgrade_preview_endpoint(
        plan, _fake_request(config), db=db, context=request_context,
    )


def test_downgrade_preview_lists_lost_capabilities_and_read_only_resources(
    db_session, request_context, config, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    _subscribed_refundable(db_session, request_context, config, price="price_pro")
    workspace_id = request_context.workspace.id
    for name in ("One", "Two", "Three"):
        db_session.add(Portfolio(workspace_id=workspace_id, name=name))
    db_session.commit()

    to_free = _preview(db_session, request_context, config, PlanTier.FREE)
    assert to_free["current_plan"] == "pro" and to_free["target_plan"] == "free"
    assert {"broker_sync", "options", "custom_benchmarks", "portfolio_analytics"} <= set(to_free["lost_capabilities"])
    assert {"resource": "portfolios", "limit": 1, "used": 3, "read_only_count": 2} in to_free["read_only"]

    to_investor = _preview(db_session, request_context, config, PlanTier.INVESTOR)
    assert "broker_sync" not in to_investor["lost_capabilities"]
    assert "options" in to_investor["lost_capabilities"]
    assert to_investor["read_only"] == []  # 3 portfolios fit the Investor limit of 5


def test_downgrade_preview_is_empty_for_the_same_or_a_higher_plan(
    db_session, request_context, config, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    _subscribed_refundable(db_session, request_context, config)
    for plan in (PlanTier.INVESTOR, PlanTier.PRO):
        result = _preview(db_session, request_context, config, plan)
        assert result["lost_capabilities"] == [] and result["read_only"] == []


# ---------------------------------------------------------------------------
# 127 / 191: dunning e-mail
# ---------------------------------------------------------------------------


@pytest.fixture
def default_mailer():
    mailer = _mailer()
    notify.set_default_mailer(mailer)
    yield mailer
    notify.set_default_mailer(None)


def _past_due_workspace(db, workspace, config, *, lang="cs"):
    db.add(BillingCustomer(
        workspace_id=workspace.id, stripe_customer_id="cus_1",
        notice_email="owner@example.com", notice_lang=lang,
    ))
    db.flush()
    apply_subscription(
        db, workspace_id=workspace.id, remote=_remote(status="past_due", workspace_public_id=workspace.public_id),
        config=config, now=NOW,
    )
    db.commit()


def test_dunning_email_is_sent_once_per_past_due_episode(db_session, test_workspace, config, default_mailer):
    _past_due_workspace(db_session, test_workspace, config)

    assert notify_past_due_if_needed(db_session, test_workspace.id, app_url="https://portfyl.example") is True
    assert notify_past_due_if_needed(db_session, test_workspace.id, app_url="https://portfyl.example") is False

    (message,) = default_mailer.transport.sent
    assert message.to == "owner@example.com" and message.tag == "payment_failed"
    assert "https://portfyl.example/pricing" in message.html
    assert "Investor" in message.text
    row = db_session.scalar(select(Subscription))
    assert row.past_due_notified_at is not None

    # Paid again, then failing again: a new episode, a new e-mail.
    apply_subscription(
        db_session, workspace_id=test_workspace.id,
        remote=_remote(status="active", workspace_public_id=test_workspace.public_id), config=config, now=NOW,
    )
    db_session.commit()
    assert db_session.scalar(select(Subscription)).past_due_notified_at is None
    apply_subscription(
        db_session, workspace_id=test_workspace.id,
        remote=_remote(status="past_due", workspace_public_id=test_workspace.public_id), config=config, now=NOW,
    )
    db_session.commit()
    assert notify_past_due_if_needed(db_session, test_workspace.id, app_url="https://portfyl.example") is True
    assert len(default_mailer.transport.sent) == 2


def test_dunning_retries_after_a_failed_send_and_skips_without_recipient(
    db_session, test_workspace, config,
):
    _past_due_workspace(db_session, test_workspace, config)
    notify.set_default_mailer(_mailer(ok=False))
    try:
        assert notify_past_due_if_needed(db_session, test_workspace.id, app_url="https://portfyl.example") is False
        assert db_session.scalar(select(Subscription)).past_due_notified_at is None  # will retry

        db_session.scalar(select(BillingCustomer)).notice_email = None
        db_session.commit()
        notify.set_default_mailer(_mailer())
        assert notify_past_due_if_needed(db_session, test_workspace.id, app_url="https://portfyl.example") is False
    finally:
        notify.set_default_mailer(None)


def test_dunning_ignores_active_subscriptions(db_session, test_workspace, config, default_mailer):
    db_session.add(BillingCustomer(
        workspace_id=test_workspace.id, stripe_customer_id="cus_1", notice_email="owner@example.com",
    ))
    db_session.flush()
    apply_subscription(
        db_session, workspace_id=test_workspace.id,
        remote=_remote(workspace_public_id=test_workspace.public_id), config=config, now=NOW,
    )
    db_session.commit()
    assert notify_past_due_if_needed(db_session, test_workspace.id, app_url="https://x.test") is False
    # No dunning notice (the contract confirmation is held: no consent on record).
    assert "payment_failed" not in [m.tag for m in default_mailer.transport.sent]


def test_webhook_for_a_failed_payment_sends_the_dunning_email(
    db_session, test_workspace, webhook, default_mailer,
):
    db_session.add(BillingCustomer(
        workspace_id=test_workspace.id, stripe_customer_id="cus_1",
        notice_email="owner@example.com", notice_lang="de",
    ))
    db_session.commit()
    webhook.stripe.subscriptions["sub_1"] = _remote(
        status="past_due", workspace_public_id=test_workspace.public_id,
    )

    response = webhook.send({
        "id": "evt_pf", "type": "invoice.payment_failed", "livemode": False,
        "data": {"object": {"subscription": "sub_1"}},
    })

    assert response.status_code == 200
    (message,) = default_mailer.transport.sent
    assert message.tag == "payment_failed" and "Investor" in message.text
    assert db_session.scalar(select(Subscription)).status == "past_due"


# ---------------------------------------------------------------------------
# Checkout remembers where to write
# ---------------------------------------------------------------------------


def test_checkout_stores_the_owner_address_and_language_for_later_e_mails(
    db_session, request_context, config,
):
    stripe = FakeStripe()
    billing_router.create_checkout(
        billing_router.CheckoutPayload(plan=PlanTier.INVESTOR, accept_immediate_start=True, lang="fr-FR"),
        db=db_session, context=request_context, config=config, client=stripe,
    )
    customer = db_session.scalar(select(BillingCustomer))
    assert customer.notice_email == request_context.user.email
    assert customer.notice_lang == "fr"


# ---------------------------------------------------------------------------
# 133: states paused and refunded
# ---------------------------------------------------------------------------


def test_a_paused_subscription_gives_no_paid_access(db_session, request_context, config, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    workspace = request_context.workspace
    _add_customer(db_session, workspace)
    apply_subscription(
        db_session, workspace_id=workspace.id,
        remote=_remote(status="paused", workspace_public_id=workspace.public_id), config=config, now=NOW,
    )
    db_session.commit()

    access = resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=workspace.id)
    assert access.plan is PlanTier.FREE

    # And it resumes with the next projection.
    apply_subscription(
        db_session, workspace_id=workspace.id,
        remote=_remote(status="active", workspace_public_id=workspace.public_id), config=config, now=NOW,
    )
    db_session.commit()
    assert resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=workspace.id).plan is PlanTier.INVESTOR


def test_webhook_projects_pause_events_and_ignores_refund_events(db_session, test_workspace, webhook):
    db_session.add(BillingCustomer(workspace_id=test_workspace.id, stripe_customer_id="cus_1"))
    db_session.commit()
    webhook.stripe.subscriptions["sub_1"] = _remote(
        status="paused", workspace_public_id=test_workspace.public_id,
    )

    paused = webhook.send({
        "id": "evt_pause", "type": "customer.subscription.paused", "livemode": False,
        "data": {"object": {"id": "sub_1"}},
    })
    assert paused.status_code == 200
    assert db_session.scalar(select(Subscription)).status == "paused"

    # A refund made in the Stripe Dashboard changes no subscription state by
    # itself: Portfyl only reacts to the subscription's own status.
    refunded = webhook.send({
        "id": "evt_refund", "type": "charge.refunded", "livemode": False,
        "data": {"object": {"id": "ch_1"}},
    })
    assert refunded.status_code == 200
    assert db_session.scalar(select(Subscription)).status == "paused"


def test_a_withdrawn_subscription_stays_ended_when_stripes_deleted_event_arrives(
    db_session, request_context, config, webhook, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed_refundable(db_session, request_context, config)
    _withdraw(db_session, request_context, config, stripe)

    webhook.stripe.subscriptions["sub_1"] = stripe.subscriptions["sub_1"]
    response = webhook.send({
        "id": "evt_del", "type": "customer.subscription.deleted", "livemode": False,
        "data": {"object": {"id": "sub_1"}},
    })

    assert response.status_code == 200
    row = db_session.scalar(select(Subscription))
    assert row.status == "canceled" and row.ended_at is not None
    access = resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=request_context.workspace.id)
    assert access.plan is PlanTier.FREE
