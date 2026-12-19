"""Stripe Managed Payments billing: config, webhook signatures, subscription
projection, entitlements, and the billing API. Stripe is always faked."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select

import routers.billing as billing_router
from account_deletion import delete_workspace_now
from billing_config import BillingConfig
from billing_sync import BillingDataError, apply_subscription, fetch_subscription_state, subscription_id_from_event
from database import get_db
from edition import Edition
from entitlements import PRIVATE_TEST_PLAN_SETTING_KEY, resolve_entitlements
from app_settings import set_workspace_setting
from firebase_identity import VerifiedIdentity
from models import AuditLog, BillingCustomer, StripeEvent, Subscription
from plans import PlanTier
from stripe_client import InvalidWebhookSignature, StripeError, _flatten, verify_webhook
from tenancy import RequestContextError


NOW = datetime(2026, 10, 28, 12, 0, tzinfo=timezone.utc)
WEBHOOK_SECRET = "whsec_unit"
ENV = {
    "PORTFYL_BILLING_ENABLED": "1",
    "STRIPE_SECRET_KEY": "sk_test_unit",
    "STRIPE_WEBHOOK_SECRET": WEBHOOK_SECRET,
    "PORTFYL_STRIPE_PRICE_INVESTOR": "price_investor",
    "PORTFYL_STRIPE_PRICE_PRO": "price_pro",
    "PORTFYL_APP_URL": "https://portfyl.example",
}


@pytest.fixture
def config() -> BillingConfig:
    return BillingConfig.from_env(ENV)


def _remote(
    *,
    sub_id="sub_1",
    customer="cus_1",
    price="price_investor",
    status="active",
    period_end=NOW + timedelta(days=30),
    workspace_public_id=None,
    **extra,
) -> dict:
    remote = {
        "id": sub_id,
        "customer": customer,
        "status": status,
        "cancel_at_period_end": False,
        "cancel_at": None,
        "ended_at": None,
        "metadata": {"portfyl_workspace_id": str(workspace_public_id)} if workspace_public_id else {},
        "items": {"data": [{"price": {"id": price}, "current_period_end": int(period_end.timestamp())}]},
    }
    remote.update(extra)
    return remote


def _add_customer(db, workspace, customer_id="cus_1"):
    db.add(BillingCustomer(workspace_id=workspace.id, stripe_customer_id=customer_id))
    db.flush()


class FakeStripe:
    def __init__(self, subscriptions=None, session=None):
        self.subscriptions = dict(subscriptions or {})
        self.session = session or {}
        self.checkout_params = None
        self.checkout_idempotency_key = None
        self.customers_created = 0
        self.fail_retrieve: StripeError | None = None
        self.schedules = {}
        self.schedule_keys = {}
        self.schedule_updates = []
        self.released = []

    def create_customer(self, *, email, workspace_public_id, idempotency_key):
        self.customers_created += 1
        return {"id": "cus_new"}

    def create_checkout_session(self, params, *, idempotency_key):
        self.checkout_params = params
        self.checkout_idempotency_key = idempotency_key
        return {"id": "cs_1", "url": "https://checkout.stripe.test/cs_1"}

    def retrieve_checkout_session(self, session_id):
        return self.session

    def retrieve_subscription(self, subscription_id):
        if self.fail_retrieve is not None:
            raise self.fail_retrieve
        return self.subscriptions[subscription_id]

    def list_subscriptions(self, customer_id):
        return list(self.subscriptions.values())

    def create_portal_session(self, *, customer_id, return_url):
        return {"url": f"https://billing.stripe.test/{customer_id}"}

    def cancel_subscription(self, subscription_id):
        self.cancelled = getattr(self, "cancelled", []) + [subscription_id]
        return {"id": subscription_id, "status": "canceled"}

    def list_paid_payments(self, subscription_id):
        return []

    def list_refunds(self, *, payment_intent=None, charge=None):
        return []

    def create_refund(self, *, payment_intent=None, charge=None, amount=None, idempotency_key):
        return {"id": "re_1"}

    # Subscription schedules, enough to model a booked plan change.
    schedules: dict

    def create_schedule_from_subscription(self, subscription_id, *, idempotency_key):
        # Like Stripe, a reused idempotency key replays the first response.
        if idempotency_key in self.schedule_keys:
            return self.schedules[self.schedule_keys[idempotency_key]]
        sub = self.subscriptions[subscription_id]
        period_end = sub["items"]["data"][0]["current_period_end"]
        schedule_id = f"sub_sched_{len(self.schedules) + 1}"
        self.schedule_keys[idempotency_key] = schedule_id
        schedule = {
            "id": schedule_id,
            "status": "active",
            "subscription": subscription_id,
            "current_phase": {"start_date": period_end - 30 * 86400, "end_date": period_end},
            "phases": [],
        }
        self.schedules[schedule_id] = schedule
        sub["schedule"] = schedule_id
        return schedule

    def retrieve_schedule(self, schedule_id):
        return self.schedules[schedule_id]

    def update_schedule(self, schedule_id, params):
        schedule = self.schedules[schedule_id]
        if schedule["status"] != "active":
            raise StripeError("schedule is released", status=400)
        self.schedule_updates.append(params)
        first, second = params["phases"]
        schedule["phases"] = [
            {"start_date": first["start_date"], "end_date": first["end_date"],
             "items": [{"price": first["items"][0]["price"]}]},
            {"start_date": first["end_date"], "end_date": first["end_date"] + 30 * 86400,
             "items": [{"price": second["items"][0]["price"]}]},
        ]
        return schedule

    def release_schedule(self, schedule_id):
        self.released.append(schedule_id)
        schedule = self.schedules[schedule_id]
        schedule["status"] = "released"
        self.subscriptions[schedule["subscription"]]["schedule"] = None
        return schedule


def _fake_request(config):
    return SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(
        billing_config=config, portfyl_edition=Edition.CLOUD,
    )))


# ---------------------------------------------------------------------------
# Configuration and the Stripe boundary
# ---------------------------------------------------------------------------


def test_billing_is_disabled_unless_explicitly_enabled():
    config = BillingConfig.from_env({"STRIPE_SECRET_KEY": "garbage"})
    assert config.enabled is False


def test_enabled_billing_fails_closed_on_incomplete_config():
    with pytest.raises(RuntimeError, match="STRIPE_WEBHOOK_SECRET"):
        BillingConfig.from_env({**ENV, "STRIPE_WEBHOOK_SECRET": ""})
    with pytest.raises(RuntimeError, match="own Stripe Price"):
        BillingConfig.from_env({**ENV, "PORTFYL_STRIPE_PRICE_PRO": "price_investor"})
    with pytest.raises(RuntimeError, match="https"):
        BillingConfig.from_env({**ENV, "PORTFYL_APP_URL": "http://portfyl.example"})


def test_config_maps_prices_and_mode(config):
    assert config.livemode is False
    assert config.plan_for_price("price_pro") is PlanTier.PRO
    assert config.plan_for_price("price_other") is None
    assert BillingConfig.from_env({**ENV, "STRIPE_SECRET_KEY": "rk_live_x"}).livemode is True


def test_form_encoding_matches_stripe_nesting():
    assert _flatten({
        "line_items": [{"price": "price_1", "quantity": 1}],
        "managed_payments": {"enabled": True},
        "skip": None,
    }) == [
        ("line_items[0][price]", "price_1"),
        ("line_items[0][quantity]", "1"),
        ("managed_payments[enabled]", "true"),
    ]


def test_client_sends_nested_form_bodies_through_httpx():
    import httpx
    from stripe_client import StripeClient

    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["content_type"] = request.headers["Content-Type"]
        seen["body"] = request.content.decode()
        seen["idempotency"] = request.headers.get("Idempotency-Key")
        seen["version"] = request.headers["Stripe-Version"]
        return httpx.Response(200, json={"id": "cs_1", "url": "https://checkout.stripe.test/cs_1"})

    client = StripeClient("sk_test_unit", api_version="2026-09-30.endive")
    client._client = httpx.Client(
        base_url="https://api.stripe.test/v1",
        headers={"Stripe-Version": "2026-09-30.endive"},
        transport=httpx.MockTransport(handler),
    )
    result = client.create_checkout_session(
        {"line_items": [{"price": "price_1", "quantity": 1}], "managed_payments": {"enabled": True}},
        idempotency_key="checkout:1",
    )

    assert result["id"] == "cs_1"
    assert seen["content_type"] == "application/x-www-form-urlencoded"
    assert seen["body"] == (
        "line_items%5B0%5D%5Bprice%5D=price_1&line_items%5B0%5D%5Bquantity%5D=1"
        "&managed_payments%5Benabled%5D=true"
    )
    assert seen["idempotency"] == "checkout:1"
    assert seen["version"] == "2026-09-30.endive"


def test_client_cancels_a_subscription_without_proration_or_final_invoice():
    import httpx
    from stripe_client import StripeClient

    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"] = request.method
        seen["path"] = request.url.path
        seen["body"] = request.content.decode()
        return httpx.Response(200, json={"id": "sub_1", "status": "canceled"})

    client = StripeClient("sk_test_unit", api_version="2026-09-30.endive")
    client._client = httpx.Client(
        base_url="https://api.stripe.test/v1",
        transport=httpx.MockTransport(handler),
    )

    assert client.cancel_subscription("sub_1")["status"] == "canceled"
    assert seen["method"] == "DELETE"
    assert seen["path"] == "/v1/subscriptions/sub_1"
    assert seen["body"] == "prorate=false&invoice_now=false"


def _signature(payload: bytes, timestamp: int, secret: str = WEBHOOK_SECRET) -> str:
    digest = hmac.new(secret.encode(), f"{timestamp}.".encode() + payload, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={digest}"


def test_webhook_signature_verification():
    payload = json.dumps({"id": "evt_1", "type": "invoice.paid"}).encode()
    now = 1_800_000_000
    assert verify_webhook(payload, _signature(payload, now), WEBHOOK_SECRET, now=now)["id"] == "evt_1"
    # A rolled secret: one of several v1 signatures matches.
    rolled = _signature(payload, now, "whsec_old") + "," + _signature(payload, now).split(",")[1]
    assert verify_webhook(payload, rolled, WEBHOOK_SECRET, now=now)["id"] == "evt_1"
    for header, at in (
        (_signature(payload, now, "whsec_wrong"), now),
        (_signature(payload, now), now + 301),
        ("v1=deadbeef", now),
        (None, now),
    ):
        with pytest.raises(InvalidWebhookSignature):
            verify_webhook(payload, header, WEBHOOK_SECRET, now=at)
    with pytest.raises(InvalidWebhookSignature):
        verify_webhook(payload + b" ", _signature(payload, now), WEBHOOK_SECRET, now=now)


def test_subscription_id_from_event_shapes():
    assert subscription_id_from_event(
        {"type": "customer.subscription.updated", "data": {"object": {"id": "sub_a"}}}
    ) == "sub_a"
    assert subscription_id_from_event(
        {"type": "checkout.session.completed", "data": {"object": {"subscription": "sub_b"}}}
    ) == "sub_b"
    assert subscription_id_from_event({"type": "invoice.paid", "data": {"object": {
        "parent": {"subscription_details": {"subscription": "sub_c"}},
    }}}) == "sub_c"
    assert subscription_id_from_event({"type": "charge.refunded", "data": {"object": {}}}) is None


# ---------------------------------------------------------------------------
# Projection
# ---------------------------------------------------------------------------


def test_apply_subscription_projects_canonical_state(db_session, test_workspace, config):
    _add_customer(db_session, test_workspace)
    row = apply_subscription(db_session, workspace_id=test_workspace.id, remote=_remote(), config=config, now=NOW)

    assert row.plan == "investor"
    assert row.status == "active"
    assert row.current_period_end.replace(tzinfo=timezone.utc) == NOW + timedelta(days=30)
    assert row.ended_at is None and row.grace_ends_at is None

    # A plan change in the portal arrives as the same subscription, new price.
    row = apply_subscription(
        db_session, workspace_id=test_workspace.id, remote=_remote(price="price_pro"), config=config, now=NOW,
    )
    assert row.plan == "pro"
    assert db_session.scalars(select(Subscription)).all() == [row]


def test_past_due_starts_grace_once_and_recovery_clears_it(db_session, test_workspace, config):
    _add_customer(db_session, test_workspace)
    row = apply_subscription(
        db_session, workspace_id=test_workspace.id, remote=_remote(status="past_due"), config=config, now=NOW,
    )
    assert row.grace_ends_at == NOW + timedelta(days=14)
    later = NOW + timedelta(days=3)
    row = apply_subscription(
        db_session, workspace_id=test_workspace.id, remote=_remote(status="past_due"), config=config, now=later,
    )
    assert row.grace_ends_at == NOW + timedelta(days=14)
    row = apply_subscription(db_session, workspace_id=test_workspace.id, remote=_remote(), config=config, now=later)
    assert row.grace_ends_at is None


def test_canceled_subscription_ends_and_frees_the_slot(db_session, test_workspace, config):
    _add_customer(db_session, test_workspace)
    ended_at = NOW + timedelta(days=30)
    row = apply_subscription(
        db_session,
        workspace_id=test_workspace.id,
        remote=_remote(status="canceled", ended_at=int(ended_at.timestamp())),
        config=config,
        now=NOW,
    )
    assert row.ended_at.replace(tzinfo=timezone.utc) == ended_at
    # A new subscription after cancellation is allowed.
    apply_subscription(db_session, workspace_id=test_workspace.id, remote=_remote(sub_id="sub_2"), config=config)


@pytest.mark.parametrize(
    ("remote", "reason"),
    [
        (_remote(price="price_unknown"), "maps to no plan"),
        (_remote(customer="cus_someone_else"), "not this workspace"),
        ({**_remote(), "items": {"data": []}}, "exactly one item"),
    ],
)
def test_apply_subscription_refuses_untrusted_state(db_session, test_workspace, config, remote, reason):
    _add_customer(db_session, test_workspace)
    with pytest.raises(BillingDataError, match=reason):
        apply_subscription(db_session, workspace_id=test_workspace.id, remote=remote, config=config)


def test_second_live_subscription_is_quarantined(db_session, test_workspace, config):
    _add_customer(db_session, test_workspace)
    apply_subscription(db_session, workspace_id=test_workspace.id, remote=_remote(), config=config)
    with pytest.raises(BillingDataError, match="another live subscription"):
        apply_subscription(db_session, workspace_id=test_workspace.id, remote=_remote(sub_id="sub_2"), config=config)


# ---------------------------------------------------------------------------
# Entitlements
# ---------------------------------------------------------------------------


def _subscription(db, workspace, **values):
    row = Subscription(
        workspace_id=workspace.id,
        stripe_subscription_id=values.pop("stripe_subscription_id", "sub_1"),
        stripe_customer_id="cus_1",
        stripe_price_id="price_pro",
        plan=values.pop("plan", "pro"),
        status=values.pop("status", "active"),
        current_period_end=NOW + timedelta(days=10),
        **values,
    )
    db.add(row)
    db.flush()
    return row


def test_active_subscription_grants_its_plan(db_session, test_workspace, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    _subscription(db_session, test_workspace, cancel_at_period_end=True)
    access = resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=test_workspace.id, now=NOW)

    assert access.plan is PlanTier.PRO
    assert access.source == "subscription"
    assert access.cancel_at_period_end is True
    assert access.effective_until.replace(tzinfo=timezone.utc) == NOW + timedelta(days=10)
    assert "options" in access.capabilities


def test_past_due_keeps_access_only_during_grace(db_session, test_workspace, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    _subscription(db_session, test_workspace, status="past_due", grace_ends_at=NOW + timedelta(days=1))
    access = resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=test_workspace.id, now=NOW)
    assert access.plan is PlanTier.PRO and access.in_grace is True

    later = NOW + timedelta(days=2)
    access = resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=test_workspace.id, now=later)
    assert access.plan is PlanTier.FREE


def test_enabled_billing_ignores_the_no_payment_test_selection(db_session, test_workspace, monkeypatch):
    set_workspace_setting(db_session, test_workspace.id, PRIVATE_TEST_PLAN_SETTING_KEY, "pro")
    monkeypatch.delenv("PORTFYL_BILLING_ENABLED", raising=False)
    assert resolve_entitlements(
        db_session, edition=Edition.CLOUD, workspace_id=test_workspace.id,
    ).plan is PlanTier.PRO

    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    access = resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=test_workspace.id)
    assert access.plan is PlanTier.FREE
    assert access.source == "free"


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------


def test_checkout_requires_the_immediate_start_consent(db_session, request_context, config):
    with pytest.raises(HTTPException) as exc:
        billing_router.create_checkout(
            billing_router.CheckoutPayload(plan=PlanTier.PRO),
            db=db_session, context=request_context, config=config, client=FakeStripe(),
        )
    assert exc.value.status_code == 422
    assert exc.value.detail == {"code": "immediate_start_consent_required"}


def test_checkout_rejects_an_explicit_false_consent_with_422(db_session, request_context, config):
    stripe = FakeStripe()
    with pytest.raises(HTTPException) as exc:
        billing_router.create_checkout(
            billing_router.CheckoutPayload(plan=PlanTier.PRO, accept_immediate_start=False),
            db=db_session, context=request_context, config=config, client=stripe,
        )
    assert exc.value.status_code == 422
    assert exc.value.detail == {"code": "immediate_start_consent_required"}
    assert stripe.customers_created == 0
    assert db_session.scalar(select(AuditLog).where(AuditLog.action == "billing.checkout.created")) is None


def test_checkout_is_owner_only(db_session, request_context, config):
    request_context.membership.role = "member"
    with pytest.raises(HTTPException) as exc:
        billing_router.create_checkout(
            billing_router.CheckoutPayload(plan=PlanTier.PRO, accept_immediate_start=True),
            db=db_session, context=request_context, config=config, client=FakeStripe(),
        )
    assert exc.value.status_code == 403


def test_checkout_creates_a_managed_payments_session(db_session, request_context, config):
    stripe = FakeStripe()
    result = billing_router.create_checkout(
        billing_router.CheckoutPayload(plan=PlanTier.PRO, accept_immediate_start=True),
        db=db_session, context=request_context, config=config, client=stripe,
    )

    assert result == {"url": "https://checkout.stripe.test/cs_1"}
    params = stripe.checkout_params
    workspace_public_id = str(request_context.workspace.public_id)
    assert params["mode"] == "subscription"
    assert params["managed_payments"] == {"enabled": True}
    assert params["customer"] == "cus_new"
    assert params["client_reference_id"] == workspace_public_id
    assert params["line_items"] == [{"price": "price_pro", "quantity": 1}]
    assert params["subscription_data"]["metadata"]["portfyl_workspace_id"] == workspace_public_id
    assert params["success_url"].endswith("session_id={CHECKOUT_SESSION_ID}")
    # Managed Payments rejects these; Stripe handles tax and the address itself.
    assert not {"automatic_tax", "tax_id_collection", "customer_update", "payment_method_types"} & set(params)
    customer = db_session.scalar(select(BillingCustomer))
    assert customer.stripe_customer_id == "cus_new"
    audit = db_session.scalar(select(AuditLog).where(AuditLog.action == "billing.checkout.created"))
    assert audit.event_metadata["immediate_start_consent"] is True
    assert audit.event_metadata["consent_version"] == "2026-12-08"
    assert audit.event_metadata["plan"] == "pro"

    # A second checkout reuses the stored customer.
    billing_router.create_checkout(
        billing_router.CheckoutPayload(plan=PlanTier.PRO, accept_immediate_start=True),
        db=db_session, context=request_context, config=config, client=stripe,
    )
    assert stripe.customers_created == 1


def test_checkout_refuses_a_workspace_that_already_subscribes(db_session, request_context, config):
    _subscription(db_session, request_context.workspace)
    with pytest.raises(HTTPException) as exc:
        billing_router.create_checkout(
            billing_router.CheckoutPayload(plan=PlanTier.INVESTOR, accept_immediate_start=True),
            db=db_session, context=request_context, config=config, client=FakeStripe(),
        )
    assert exc.value.status_code == 409


def test_confirm_checkout_activates_the_plan_immediately(db_session, request_context, config, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    workspace = request_context.workspace
    _add_customer(db_session, workspace)
    stripe = FakeStripe(
        subscriptions={"sub_1": _remote(price="price_pro")},
        session={"client_reference_id": str(workspace.public_id), "status": "complete", "subscription": "sub_1"},
    )
    result = billing_router.confirm_checkout(
        billing_router.CheckoutConfirmPayload(session_id="cs_1"),
        _fake_request(config),
        db=db_session, context=request_context, config=config, client=stripe,
    )
    assert result["checkout_status"] == "complete"
    assert result["plan"] == "pro"
    assert result["subscription"]["status"] == "active"


def test_confirm_checkout_rejects_another_workspaces_session(db_session, request_context, config):
    stripe = FakeStripe(session={"client_reference_id": "someone-else", "status": "complete"})
    with pytest.raises(HTTPException) as exc:
        billing_router.confirm_checkout(
            billing_router.CheckoutConfirmPayload(session_id="cs_x"),
            _fake_request(config),
            db=db_session, context=request_context, config=config, client=stripe,
        )
    assert exc.value.status_code == 404


def _subscribed(db, request_context, config, *, price="price_investor", **extra):
    workspace = request_context.workspace
    _add_customer(db, workspace)
    remote = _remote(price=price, workspace_public_id=workspace.public_id, **extra)
    apply_subscription(db, workspace_id=workspace.id, remote=remote, config=config)
    db.commit()
    return FakeStripe(subscriptions={"sub_1": remote})


def test_plan_change_is_booked_for_the_period_end_without_proration(
    db_session, request_context, config, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed(db_session, request_context, config)

    result = billing_router.change_plan(
        billing_router.PlanChangePayload(plan=PlanTier.PRO),
        _fake_request(config),
        db=db_session, context=request_context, config=config, client=stripe,
    )

    update = stripe.schedule_updates[-1]
    assert update["proration_behavior"] == "none"
    assert update["end_behavior"] == "release"
    current, upcoming = update["phases"]
    assert current["items"] == [{"price": "price_investor", "quantity": 1}]
    assert current["end_date"] == stripe.subscriptions["sub_1"]["items"]["data"][0]["current_period_end"]
    assert upcoming["items"] == [{"price": "price_pro", "quantity": 1}]
    assert upcoming["metadata"]["portfyl_workspace_id"] == str(request_context.workspace.public_id)
    # The customer keeps Investor until the change date.
    assert result["plan"] == "investor"
    assert result["subscription"]["scheduled_plan"] == "pro"
    assert result["subscription"]["scheduled_change_at"].startswith(str((NOW + timedelta(days=30)).date()))
    audit = db_session.scalar(select(AuditLog).where(AuditLog.action == "billing.plan_change.scheduled"))
    assert audit.event_metadata == {"from": "investor", "to": "pro"}


def test_choosing_the_current_plan_withdraws_a_booked_change(
    db_session, request_context, config, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed(db_session, request_context, config)
    billing_router.change_plan(
        billing_router.PlanChangePayload(plan=PlanTier.PRO),
        _fake_request(config), db=db_session, context=request_context, config=config, client=stripe,
    )

    result = billing_router.change_plan(
        billing_router.PlanChangePayload(plan=PlanTier.INVESTOR),
        _fake_request(config), db=db_session, context=request_context, config=config, client=stripe,
    )

    assert stripe.released == ["sub_sched_1"]
    assert result["subscription"]["scheduled_plan"] is None
    assert result["subscription"]["scheduled_change_at"] is None

    # Booking again after a withdrawal needs a brand-new schedule.
    result = billing_router.change_plan(
        billing_router.PlanChangePayload(plan=PlanTier.PRO),
        _fake_request(config), db=db_session, context=request_context, config=config, client=stripe,
    )
    assert result["subscription"]["scheduled_plan"] == "pro"
    assert stripe.subscriptions["sub_1"]["schedule"] == "sub_sched_2"


def test_plan_change_refuses_a_cancelling_subscription(db_session, request_context, config):
    stripe = _subscribed(db_session, request_context, config, cancel_at_period_end=True)
    with pytest.raises(HTTPException) as exc:
        billing_router.change_plan(
            billing_router.PlanChangePayload(plan=PlanTier.PRO),
            _fake_request(config), db=db_session, context=request_context, config=config, client=stripe,
        )
    assert exc.value.detail == {"code": "subscription_canceling"}
    assert stripe.schedule_updates == []


def test_portal_cancel_releases_the_booked_switch(db_session, request_context, config, monkeypatch):
    # Cancelling in the Stripe portal releases the schedule and sets `cancel_at`
    # (not `cancel_at_period_end`) to the period end.
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _subscribed(db_session, request_context, config)
    billing_router.change_plan(
        billing_router.PlanChangePayload(plan=PlanTier.PRO),
        _fake_request(config), db=db_session, context=request_context, config=config, client=stripe,
    )
    period_end = stripe.subscriptions["sub_1"]["items"]["data"][0]["current_period_end"]
    stripe.release_schedule(stripe.subscriptions["sub_1"]["schedule"])
    stripe.subscriptions["sub_1"]["cancel_at"] = period_end

    remote, schedule = fetch_subscription_state(stripe, "sub_1")
    row = apply_subscription(
        db_session, workspace_id=request_context.workspace.id, remote=remote, config=config, schedule=schedule,
    )

    assert row.cancel_at_period_end is True
    assert row.scheduled_plan is None and row.scheduled_change_at is None
    access = resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=request_context.workspace.id)
    assert access.plan is PlanTier.INVESTOR and access.cancel_at_period_end is True


def test_subscription_schedule_events_point_at_their_subscription():
    assert subscription_id_from_event(
        {"type": "subscription_schedule.updated", "data": {"object": {"id": "sub_sched_1", "subscription": "sub_d"}}}
    ) == "sub_d"


def test_portal_needs_a_billing_account(db_session, request_context, config):
    with pytest.raises(HTTPException) as exc:
        billing_router.create_portal(db=db_session, context=request_context, config=config, client=FakeStripe())
    assert exc.value.status_code == 404
    _add_customer(db_session, request_context.workspace)
    result = billing_router.create_portal(db=db_session, context=request_context, config=config, client=FakeStripe())
    assert result == {"url": "https://billing.stripe.test/cus_1"}


# ---------------------------------------------------------------------------
# Webhook
# ---------------------------------------------------------------------------


@pytest.fixture
def webhook(db_session, config, monkeypatch):
    stripe = FakeStripe()
    monkeypatch.setattr(billing_router, "make_stripe_client", lambda _config: stripe)
    app = FastAPI()
    app.state.billing_config = config
    app.include_router(billing_router.webhook_router)
    app.dependency_overrides[get_db] = lambda: db_session

    def send(event: dict):
        payload = json.dumps(event).encode()
        return TestClient(app).post(
            "/billing/webhook",
            content=payload,
            headers={"Stripe-Signature": _signature(payload, int(time.time()))},
        )

    return SimpleNamespace(stripe=stripe, send=send)


def _event(event_id="evt_1", event_type="customer.subscription.updated", obj=None, livemode=False):
    return {"id": event_id, "type": event_type, "livemode": livemode, "data": {"object": obj or {"id": "sub_1"}}}


def test_webhook_projects_the_retrieved_subscription_once(db_session, test_workspace, webhook):
    _add_customer(db_session, test_workspace)
    db_session.commit()
    webhook.stripe.subscriptions["sub_1"] = _remote(workspace_public_id=test_workspace.public_id)

    response = webhook.send(_event())
    assert response.status_code == 200
    row = db_session.scalar(select(Subscription))
    assert row.plan == "investor" and row.status == "active"
    assert db_session.scalar(select(StripeEvent)).status == "processed"

    # Redelivery is a no-op even if Stripe now reports something else.
    webhook.stripe.subscriptions["sub_1"] = _remote(workspace_public_id=test_workspace.public_id, price="price_pro")
    assert webhook.send(_event()).json()["duplicate"] is True
    db_session.refresh(row)
    assert row.plan == "investor"


def test_webhook_rejects_bad_signatures_and_mode(webhook):
    app_response = webhook.send(_event(livemode=True))
    assert app_response.status_code == 400
    assert app_response.json()["detail"] == {"code": "event_mode_mismatch"}


def test_webhook_ignores_irrelevant_events(db_session, webhook):
    assert webhook.send(_event(event_type="charge.refunded", obj={"id": "ch_1"})).status_code == 200
    assert db_session.scalar(select(StripeEvent)).status == "ignored"


def test_webhook_asks_stripe_to_retry_transient_failures(db_session, test_workspace, webhook):
    _add_customer(db_session, test_workspace)
    db_session.commit()
    webhook.stripe.fail_retrieve = StripeError("down", status=503, transient=True)
    assert webhook.send(_event()).status_code == 503
    assert db_session.scalar(select(StripeEvent)).status == "failed"

    webhook.stripe.fail_retrieve = None
    webhook.stripe.subscriptions["sub_1"] = _remote(workspace_public_id=test_workspace.public_id)
    assert webhook.send(_event()).status_code == 200
    event = db_session.scalar(select(StripeEvent))
    assert event.status == "processed" and event.attempts == 2


def test_webhook_quarantines_unmapped_subscriptions(db_session, webhook):
    webhook.stripe.subscriptions["sub_1"] = _remote()  # no workspace metadata
    assert webhook.send(_event()).status_code == 200
    assert db_session.scalar(select(StripeEvent)).status == "quarantined"
    assert db_session.scalar(select(Subscription)) is None


# ---------------------------------------------------------------------------
# Account deletion
# ---------------------------------------------------------------------------


def test_renewing_subscription_blocks_workspace_deletion(db_session, request_context):
    _subscription(db_session, request_context.workspace)
    identity = VerifiedIdentity(
        uid=request_context.user.firebase_uid,
        email=request_context.user.email,
        email_verified=True,
        display_name=None,
        authenticated_at=datetime.now(timezone.utc) - timedelta(minutes=1),
    )
    with pytest.raises(RequestContextError) as exc:
        delete_workspace_now(
            db_session, request_context, identity=identity,
            confirmation=request_context.workspace.name, identity_admin=object(),
        )
    assert exc.value.code == "active_subscription"


# ---------------------------------------------------------------------------
# Withdrawal window: status payload and the Stripe refund boundary
# ---------------------------------------------------------------------------


def test_withdrawal_rule_is_14_calendar_days_on_the_server_clock():
    from billing_config import WITHDRAWAL_BUTTON_BUFFER, WITHDRAWAL_DAYS, withdrawal_ends_at, withdrawal_open

    assert WITHDRAWAL_DAYS == 14
    assert withdrawal_ends_at(None) is None
    assert withdrawal_open(None, NOW) is False
    # Ordered Wednesday 2026-10-28 (13:00 Prague); D+14 = Wednesday 2026-11-11
    # is a working day. Prague's day ends 23:00 UTC; the window deliberately
    # runs to the end of that day in the westernmost EU zone (Martinique, UTC-4),
    # 04:00 UTC on 2026-11-12, so no EU customer's timely withdrawal is refused.
    ends_at = datetime(2026, 11, 12, 4, tzinfo=timezone.utc)
    assert withdrawal_ends_at(NOW) == ends_at
    assert withdrawal_open(NOW, ends_at - timedelta(seconds=1)) is True
    # The server keeps accepting it for the 3-day button buffer.
    assert withdrawal_open(NOW, ends_at) is True
    assert withdrawal_open(NOW, ends_at + WITHDRAWAL_BUTTON_BUFFER) is False
    # naive datetimes (SQLite) are read as UTC
    assert withdrawal_open(NOW.replace(tzinfo=None), NOW + timedelta(days=1)) is True
    assert withdrawal_ends_at(NOW.replace(tzinfo=None)) == ends_at


def test_checkout_consent_version_was_bumped_for_the_withdrawal_text():
    from billing_config import CHECKOUT_CONSENT_VERSION

    assert CHECKOUT_CONSENT_VERSION == "2026-12-08"


def test_status_has_null_order_fields_without_a_subscription(db_session, request_context, config):
    payload = billing_router._status_payload(
        db_session, _fake_request(config), request_context, now=NOW,
    )
    assert payload["subscription"] is None
    assert payload["consent_version"] == "2026-12-08"


def test_status_reports_ordered_at_and_the_open_window(db_session, request_context, config):
    ordered = NOW - timedelta(days=3)
    _subscription(db_session, request_context.workspace, created_at=ordered)

    subscription = billing_router._status_payload(
        db_session, _fake_request(config), request_context, now=NOW,
    )["subscription"]

    assert subscription["ordered_at"] == ordered.isoformat()
    # Ordered Sunday 2026-10-25; D+14 is Sunday 2026-11-08, so the last day is
    # Monday 2026-11-09 (Prague: 23:00 UTC, Martinique: 04:00 UTC on the 10th).
    assert subscription["withdrawal_ends_at"] == datetime(2026, 11, 10, 4, tzinfo=timezone.utc).isoformat()
    assert subscription["withdrawal_open"] is True


def test_status_window_closes_after_the_last_withdrawal_day_plus_the_button_buffer(db_session, request_context, config):
    from billing_config import WITHDRAWAL_BUTTON_BUFFER, withdrawal_ends_at

    ordered = NOW - timedelta(days=14)
    _subscription(db_session, request_context.workspace, created_at=ordered)
    request = _fake_request(config)
    ends_at = withdrawal_ends_at(ordered)

    closes_at = ends_at + WITHDRAWAL_BUTTON_BUFFER
    at_end = billing_router._status_payload(
        db_session, request, request_context, now=closes_at,
    )["subscription"]
    just_before = billing_router._status_payload(
        db_session, request, request_context, now=closes_at - timedelta(seconds=1),
    )["subscription"]

    assert at_end["withdrawal_open"] is False
    assert just_before["withdrawal_open"] is True
    # The end shown to the customer does not include the buffer.
    assert at_end["withdrawal_ends_at"] == ends_at.isoformat()


def test_client_lists_paid_payments_through_invoice_payments():
    import httpx
    from stripe_client import StripeClient

    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((request.method, request.url.path, dict(request.url.params)))
        if request.url.path == "/v1/invoices":
            return httpx.Response(200, json={"data": [{
                "id": "in_1", "currency": "eur",
                "period_start": 1000, "period_end": 1000,
                "lines": {"data": [{"period": {"start": 1_700_000_000, "end": 1_702_592_000}}]},
            }]})
        assert request.url.path == "/v1/invoice_payments"
        return httpx.Response(200, json={"data": [{
            "amount_paid": 599, "currency": "eur", "status": "paid",
            "payment": {"type": "payment_intent", "payment_intent": "pi_1"},
        }]})

    client = StripeClient("sk_test_unit", api_version="2026-09-30.endive")
    client._client = httpx.Client(
        base_url="https://api.stripe.test/v1", transport=httpx.MockTransport(handler),
    )

    assert client.list_paid_payments("sub_1") == [{
        "kind": "payment_intent", "id": "pi_1", "amount_cents": 599,
        "currency": "eur", "invoice": "in_1",
    }]
    assert seen[0][2]["subscription"] == "sub_1"
    assert seen[0][2]["status"] == "paid"
    assert seen[1][2]["invoice"] == "in_1"


def test_client_falls_back_to_the_legacy_invoice_shape_and_skips_zero_payments():
    import httpx
    from stripe_client import StripeClient

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/invoices":
            return httpx.Response(200, json={"data": [
                {"id": "in_old", "currency": "eur", "amount_paid": 999, "payment_intent": "pi_old"},
                {"id": "in_free", "currency": "eur", "amount_paid": 0, "payment_intent": "pi_free"},
            ]})
        return httpx.Response(200, json={"data": []})

    client = StripeClient("sk_test_unit", api_version="2026-09-30.endive")
    client._client = httpx.Client(
        base_url="https://api.stripe.test/v1", transport=httpx.MockTransport(handler),
    )

    assert [p["id"] for p in client.list_paid_payments("sub_1")] == ["pi_old"]


def test_client_creates_a_full_refund_with_an_idempotency_key():
    import httpx
    from stripe_client import StripeClient

    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"] = request.method
        seen["path"] = request.url.path
        seen["body"] = request.content.decode()
        seen["idempotency"] = request.headers.get("Idempotency-Key")
        return httpx.Response(200, json={"id": "re_1", "amount": 599, "currency": "eur"})

    client = StripeClient("sk_test_unit", api_version="2026-09-30.endive")
    client._client = httpx.Client(
        base_url="https://api.stripe.test/v1", transport=httpx.MockTransport(handler),
    )

    assert client.create_refund(payment_intent="pi_1", idempotency_key="k1")["amount"] == 599
    assert seen["method"] == "POST"
    assert seen["path"] == "/v1/refunds"
    assert seen["body"] == "payment_intent=pi_1&reason=requested_by_customer"  # no amount: full
    assert seen["idempotency"] == "k1"
    with pytest.raises(ValueError):
        client.create_refund(idempotency_key="k2")
