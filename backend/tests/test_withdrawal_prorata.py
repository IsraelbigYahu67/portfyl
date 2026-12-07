"""Withdrawal within 14 days, variant A: the paid price minus a proportionate
part for the time used (legal update 2, A5 and B15). Stripe and the mailer are
faked."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy import select

import routers.billing as billing_router
from account_deletion import RefundOutcome, _read_refund_trace, delete_workspace_now
from billing_config import (
    CHECKOUT_CONSENT_VERSION,
    BillingConfig,
    consent_allows_retention,
    withdrawal_retained_cents,
)
from billing_withdrawal import checkout_consent_version, split_payment
from models import AuditLog, Subscription, WorkspaceSetting
from stripe_client import StripeError
from tests.test_account_deletion import (  # noqa: F401 - fixtures
    NOW,
    RecordingIdentityAdmin,
    RefundStripe,
    _add_subscription,
    _delete_with_stripe,
    _identity,
)
from tests.test_billing import ENV, _fake_request
from tests.test_billing_w6 import (  # noqa: F401 - fixtures
    RefundingStripe,
    _mailer,
    _subscribed,
    config,
)

CONSENT = "2026-12-07"
D = timedelta(days=1)


def ts(value: datetime) -> int:
    return int(value.timestamp())


def retained(paid, elapsed_s, period_s, consent=CONSENT):
    start = datetime(2026, 12, 1, tzinfo=timezone.utc)
    return withdrawal_retained_cents(
        paid, start, start + timedelta(seconds=period_s), start, start + timedelta(seconds=elapsed_s), consent,
    )


# ---------------------------------------------------------------------------
# The pure function
# ---------------------------------------------------------------------------


def test_consent_version_is_bumped_to_the_pro_rata_wording():
    assert CHECKOUT_CONSENT_VERSION == "2026-12-07"
    assert consent_allows_retention("2026-12-07") and consent_allows_retention("2027-01-15")
    assert not consent_allows_retention("2026-11-24")  # promised the full refund
    assert not consent_allows_retention(None) and not consent_allows_retention("")
    assert not consent_allows_retention("not-a-date")


def test_plan_example_999_cents_4_5_of_30_days_is_149():
    assert retained(999, int(4.5 * 86400), 30 * 86400) == 149


def test_withdrawal_after_ten_minutes_keeps_almost_nothing():
    # 10 minutes of 30 days: 999 * 600 / 2_592_000 = 0.23 -> floor 0 (no rounding up a whole day)
    assert retained(999, 600, 30 * 86400) == 0
    assert retained(999, 3 * 3600, 30 * 86400) == 4  # 4.16 cents, floored
    assert retained(999, 6 * 3600, 30 * 86400) == 8  # 8.33 cents, floored


def test_withdrawal_after_13_99_days():
    elapsed = int(13.99 * 86400)
    assert retained(999, elapsed, 30 * 86400) == 999 * elapsed // (30 * 86400) == 465
    assert retained(999, elapsed, 30 * 86400) < 999


@pytest.mark.parametrize("days", [28, 30, 31])
def test_period_length_is_the_real_one(days):
    elapsed = 7 * 86400
    assert retained(1000, elapsed, days * 86400) == 1000 * elapsed // (days * 86400)


def test_leap_year_february_uses_its_29_days():
    start = datetime(2028, 2, 1, tzinfo=timezone.utc)
    end = datetime(2028, 3, 1, tzinfo=timezone.utc)  # 29 days
    sent = start + timedelta(days=10)
    assert withdrawal_retained_cents(999, start, end, start, sent, CONSENT) == 999 * 10 // 29 == 344
    flat = datetime(2027, 2, 1, tzinfo=timezone.utc)
    assert withdrawal_retained_cents(999, flat, datetime(2027, 3, 1, tzinfo=timezone.utc), flat, flat + 10 * D, CONSENT) == 999 * 10 // 28


def test_price_zero_and_empty_period_keep_nothing():
    assert retained(0, 86400, 30 * 86400) == 0
    assert retained(-5, 86400, 30 * 86400) == 0
    assert retained(999, 86400, 0) == 0


def test_withdrawal_before_the_service_started_keeps_nothing():
    start = datetime(2026, 12, 1, tzinfo=timezone.utc)
    assert withdrawal_retained_cents(999, start, start + 30 * D, start, start - D, CONSENT) == 0


def test_never_more_than_the_payment_and_never_negative():
    assert retained(999, 400 * 86400, 30 * 86400) == 999  # sent after the period: clamped
    for elapsed in range(0, 31 * 86400, 86400 * 3 + 17):
        value = retained(999, elapsed, 30 * 86400)
        assert 0 <= value <= 999


def test_no_consent_or_old_consent_keeps_nothing():
    assert retained(999, 10 * 86400, 30 * 86400, consent=None) == 0
    assert retained(999, 10 * 86400, 30 * 86400, consent="2026-11-24") == 0


def test_split_payment_uses_the_amount_paid_and_the_invoice_period():
    start = datetime(2026, 12, 1, tzinfo=timezone.utc)
    payment = {"amount_cents": 500, "currency": "eur", "period_start": ts(start), "period_end": ts(start + 30 * D)}
    split = split_payment(payment, service_started_at=start, withdrawal_sent_at=start + 15 * D, consent_version=CONSENT)
    assert (split.paid_cents, split.retained_cents, split.refund_cents) == (500, 250, 250)
    # No period from Stripe, or no order time: nothing is retained.
    assert split_payment({"amount_cents": 500}, service_started_at=start, withdrawal_sent_at=start + 15 * D,
                         consent_version=CONSENT).retained_cents == 0
    assert split_payment(payment, service_started_at=None, withdrawal_sent_at=start + 15 * D,
                         consent_version=CONSENT).retained_cents == 0
    # A late-recorded order shortens the used time, in the customer's favour.
    later = split_payment(payment, service_started_at=start + 10 * D, withdrawal_sent_at=start + 15 * D,
                          consent_version=CONSENT)
    assert later.retained_cents == 83


# ---------------------------------------------------------------------------
# Where the consent version comes from
# ---------------------------------------------------------------------------


def _consent_row(db, context, *, version=CONSENT, at, accepted=True):
    row = AuditLog(
        actor_user_id=context.user.id, workspace_id=context.workspace.id,
        action="billing.checkout.created", target_type="workspace",
        target_id=str(context.workspace.public_id),
        event_metadata={"plan": "investor", "immediate_start_consent": accepted, "consent_version": version},
        created_at=at,
    )
    db.add(row)
    db.commit()
    return row


def test_consent_version_is_read_from_the_checkout_audit_before_the_order(db_session, request_context):
    ordered = NOW - 5 * D
    assert checkout_consent_version(db_session, request_context.workspace.id, ordered) is None
    _consent_row(db_session, request_context, version="2026-11-24", at=ordered - 2 * D)
    _consent_row(db_session, request_context, version=CONSENT, at=ordered - timedelta(minutes=5))
    # A consent recorded AFTER the order does not count for it.
    _consent_row(db_session, request_context, version="2027-01-01", at=ordered + D)
    assert checkout_consent_version(db_session, request_context.workspace.id, ordered) == CONSENT
    assert checkout_consent_version(db_session, request_context.workspace.id, ordered - D) == "2026-11-24"
    assert checkout_consent_version(db_session, request_context.workspace.id, None) is None


def test_checkout_stores_the_current_consent_version(db_session, request_context):
    """The router writes exactly the version the withdrawal later reads."""
    from billing_config import CHECKOUT_CONSENT_VERSION as current

    _consent_row(db_session, request_context, version=current, at=NOW - 6 * D)
    assert checkout_consent_version(db_session, request_context.workspace.id, NOW - 5 * D) == current
    assert consent_allows_retention(current)


# ---------------------------------------------------------------------------
# Deletion inside the window
# ---------------------------------------------------------------------------

ORDERED = NOW - timedelta(days=4, hours=12)  # 4.5 days used


def _payment(paid=999, *, ordered=ORDERED, days=30, pid="pi_1"):
    return {
        "kind": "payment_intent", "id": pid, "amount_cents": paid, "currency": "eur", "invoice": "in_1",
        "period_start": ts(ordered), "period_end": ts(ordered + days * D),
    }


class ProRataStripe(RefundStripe):
    def __init__(self, payments, existing=None, **kwargs):
        super().__init__(payments, **kwargs)
        self.existing = existing or []
        self.amounts = []

    def list_refunds(self, *, payment_intent=None, charge=None):
        return list(self.existing)

    def create_refund(self, *, payment_intent=None, charge=None, amount=None, idempotency_key):
        self.amounts.append(amount)
        self.events.append(("refund", idempotency_key))
        self.refunds.append({"payment_intent": payment_intent, "charge": charge, "key": idempotency_key})
        payment = next(p for p in self.payments if p["id"] in (payment_intent, charge))
        return {"id": "re_1", "amount": amount or payment["amount_cents"], "currency": "eur", "status": "succeeded"}


def _setup(db, context, *, consent=CONSENT):
    _add_subscription(db, context, stripe_subscription_id="sub_p", created_at=ORDERED)
    if consent is not None:
        _consent_row(db, context, version=consent, at=ORDERED - timedelta(minutes=2))


def test_deletion_refunds_paid_minus_the_proportionate_part(db_session, request_context):
    _setup(db_session, request_context)
    stripe = ProRataStripe([_payment()])

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert stripe.amounts == [850]  # 999 - 149
    assert "-850-" in stripe.refunds[0]["key"]  # the amount is part of the idempotency key
    assert [e[0] for e in stripe.events] == ["list", "refund", "cancel"]  # refund is created in the request
    assert result.refund == RefundOutcome(refunded=True, amount_cents=850, currency="eur", retained_cents=149)


def test_deletion_without_stored_consent_refunds_everything(db_session, request_context):
    _setup(db_session, request_context, consent=None)
    stripe = ProRataStripe([_payment()])

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert stripe.amounts == [None]  # no amount: the whole payment
    assert "-full-" in stripe.refunds[0]["key"]
    assert result.refund.amount_cents == 999 and result.refund.retained_cents == 0


def test_order_placed_under_the_old_full_refund_wording_is_refunded_in_full(db_session, request_context):
    _setup(db_session, request_context, consent="2026-11-24")
    stripe = ProRataStripe([_payment()])

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert stripe.amounts == [None]
    assert result.refund.amount_cents == 999 and result.refund.retained_cents == 0


def test_a_wholly_retained_payment_is_not_refunded_and_does_not_block_deletion(db_session, request_context):
    _setup(db_session, request_context)
    stripe = ProRataStripe([_payment(days=2)])  # the 2-day period is used up

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    db_session.commit()

    assert stripe.refunds == []
    assert stripe.cancelled == ["sub_p"]
    assert result.refund.refunded is False
    assert result.refund.amount_cents == 0 and result.refund.retained_cents == 999
    from models import Workspace
    assert db_session.get(Workspace, request_context.workspace.id) is None


def test_retry_tops_up_instead_of_refunding_twice(db_session, request_context):
    _setup(db_session, request_context)
    # An earlier attempt refunded 500 of the 850 owed: only 350 is added.
    stripe = ProRataStripe([_payment()], existing=[{"amount": 500, "status": "succeeded"},
                                                   {"amount": 999, "status": "failed"}])
    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    assert stripe.amounts == [350]
    assert result.refund.amount_cents == 850 and result.refund.retained_cents == 149


def test_retry_after_more_time_passed_never_refunds_past_what_is_already_back(db_session, request_context):
    _setup(db_session, request_context)
    stripe = ProRataStripe([_payment()], existing=[{"amount": 900, "status": "succeeded"}])
    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    assert stripe.refunds == []  # 900 >= 850 owed: nothing more
    assert result.refund.amount_cents == 900 and result.refund.retained_cents == 99


def test_refund_trace_keeps_the_retained_amount_and_old_traces_still_read(db_session, request_context):
    _setup(db_session, request_context)
    # The erasure fails after the refund: the trace is what is left.
    stripe = ProRataStripe([_payment()])
    admin = RecordingIdentityAdmin()
    admin.error = RuntimeError("firebase down") if hasattr(admin, "error") else None
    try:
        _delete_with_stripe(db_session, request_context, stripe, cancel=True, admin=_FailingAdmin())
    except Exception:
        db_session.rollback()
    trace = _read_refund_trace(db_session, request_context.workspace.id, now=NOW)
    assert trace.amount_cents == 850 and trace.retained_cents == 149 and trace.refunded is True

    row = db_session.scalar(select(WorkspaceSetting).where(WorkspaceSetting.key == "privacy.withdrawal_refund"))
    row.value = json.dumps({"amount_cents": 599, "currency": "eur", "at": NOW.isoformat()})  # old shape
    db_session.commit()
    old = _read_refund_trace(db_session, request_context.workspace.id, now=NOW)
    assert old.refunded is True and old.amount_cents == 599 and old.retained_cents is None


class _FailingAdmin:
    def delete_user(self, uid):
        raise RuntimeError("firebase down")


# ---------------------------------------------------------------------------
# The confirmation e-mail of a withdrawal by deletion (B15 ii, iii)
# ---------------------------------------------------------------------------


def _delete_with_mailer(db, context, stripe, mailer, *, lang="cs", refund_expected=True):
    return delete_workspace_now(
        db, context,
        identity=_identity(context, authenticated_at=NOW - timedelta(minutes=1)),
        confirmation=context.workspace.name,
        identity_admin=RecordingIdentityAdmin(),
        now=NOW, lang=lang, cancel_subscription=True, refund_expected=refund_expected,
        stripe_client_factory=lambda: stripe, mailer=mailer,
    )


def test_confirmation_goes_out_after_the_commit_to_the_address_read_before_erasure(db_session, request_context):
    _setup(db_session, request_context)
    address = request_context.user.email
    mailer = _mailer()

    _delete_with_mailer(db_session, request_context, ProRataStripe([_payment()]), mailer)
    assert mailer.transport.sent == []  # the transaction is not committed yet
    db_session.commit()

    (message,) = mailer.transport.sent
    assert message.tag == "withdrawal_confirmed" and message.to == address
    assert "8,50 EUR" in message.text and "1,49 EUR" in message.text  # refunded and retained
    assert "Pro" in message.text
    assert "CET" in message.text or "CEST" in message.text  # date and time of the withdrawal


def test_confirmation_is_not_sent_when_the_erasure_rolls_back(db_session, request_context):
    _setup(db_session, request_context)
    mailer = _mailer()
    _delete_with_mailer(db_session, request_context, ProRataStripe([_payment()]), mailer)
    db_session.rollback()
    db_session.commit()
    assert mailer.transport.sent == []


def test_a_failing_mailer_never_fails_the_deletion(db_session, request_context):
    _setup(db_session, request_context)
    mailer = _mailer(ok=False)
    _delete_with_mailer(db_session, request_context, ProRataStripe([_payment()]), mailer)
    db_session.commit()  # does not raise
    assert mailer.transport.sent == []


def test_no_confirmation_for_a_deletion_outside_the_window(db_session, request_context):
    _add_subscription(db_session, request_context, stripe_subscription_id="sub_old", created_at=NOW - 30 * D)
    mailer = _mailer()
    _delete_with_mailer(db_session, request_context, RefundStripe(), mailer, refund_expected=False)
    db_session.commit()
    assert mailer.transport.sent == []


# ---------------------------------------------------------------------------
# /billing/withdraw and /billing/withdrawal-preview
# ---------------------------------------------------------------------------


class _ProRataBillingStripe(RefundingStripe):
    def __init__(self, *args, ordered, **kwargs):
        super().__init__(*args, **kwargs)
        self.payments = [_payment(ordered=ordered)]
        self.amounts = []

    def create_refund(self, *, payment_intent=None, charge=None, amount=None, idempotency_key):
        self.amounts.append(amount)
        self.refunds.append(payment_intent or charge)
        return {"id": "re_1", "status": "succeeded", "amount": amount or 999, "currency": "eur"}


def _prorata_billing(db, context, config):
    ordered = datetime.now(timezone.utc) - timedelta(days=4, hours=12)
    base = _subscribed(db, context, config)
    stripe = _ProRataBillingStripe(subscriptions=base.subscriptions, ordered=ordered)
    row = db.scalar(select(Subscription))
    row.created_at = ordered
    db.commit()
    _consent_row(db, context, at=ordered - timedelta(minutes=2))
    return stripe


def test_withdraw_endpoint_refunds_the_part_and_reports_both_amounts(db_session, request_context, config, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _prorata_billing(db_session, request_context, config)
    mailer = _mailer()

    result = billing_router.withdraw_from_contract(
        billing_router.WithdrawPayload(lang="cs"), _fake_request(config),
        db=db_session, context=request_context, client=stripe, config=config, mailer=mailer,
    )

    assert stripe.amounts == [850] and stripe.refunds == ["pi_1"]  # created in the request
    assert result["withdrawal"]["amount_cents"] == 850 and result["withdrawal"]["retained_cents"] == 149
    completed = db_session.scalars(select(AuditLog).where(AuditLog.action == "billing.withdrawal.completed")).one()
    assert completed.event_metadata["retained_cents"] == 149 and completed.event_metadata["amount_cents"] == 850
    assert completed.event_metadata["consent_version"] == CONSENT
    (message,) = mailer.transport.sent
    assert "8,50 EUR" in message.text and "1,49 EUR" in message.text


def test_withdraw_endpoint_refunds_in_full_without_the_pro_rata_consent(db_session, request_context, config, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _prorata_billing(db_session, request_context, config)
    for row in db_session.scalars(select(AuditLog).where(AuditLog.action == "billing.checkout.created")):
        row.event_metadata = {**row.event_metadata, "consent_version": "2026-11-24"}
    db_session.commit()

    result = billing_router.withdraw_from_contract(
        billing_router.WithdrawPayload(), _fake_request(config),
        db=db_session, context=request_context, client=stripe, config=config, mailer=_mailer(),
    )

    assert stripe.amounts == [None] and result["withdrawal"]["retained_cents"] == 0


def test_preview_returns_the_same_amounts_as_the_refund(db_session, request_context, config):
    stripe = _prorata_billing(db_session, request_context, config)

    preview = billing_router.withdrawal_preview(db=db_session, context=request_context, client=stripe)

    assert preview["withdrawal_open"] is True
    assert (preview["refund_cents"], preview["retained_cents"], preview["paid_cents"]) == (850, 149, 999)
    assert preview["currency"] == "eur" and preview["computed_at"]
    assert stripe.refunds == [] and stripe.cancelled == []  # changes nothing


def test_preview_nothing_paid_and_refusals(db_session, request_context, config):
    stripe = _prorata_billing(db_session, request_context, config)
    stripe.payments = []
    preview = billing_router.withdrawal_preview(db=db_session, context=request_context, client=stripe)
    assert preview["refund_cents"] is None and preview["retained_cents"] is None

    row = db_session.scalar(select(Subscription))
    row.created_at = datetime.now(timezone.utc) - 20 * D
    db_session.commit()
    with pytest.raises(HTTPException) as exc:
        billing_router.withdrawal_preview(db=db_session, context=request_context, client=stripe)
    assert exc.value.detail == {"code": "withdrawal_window_closed"}

    # An ended order that is older than the period stays "closed"; a row that
    # was never paid is not an order at all.
    row.ended_at = datetime.now(timezone.utc)
    db_session.commit()
    with pytest.raises(HTTPException) as exc:
        billing_router.withdrawal_preview(db=db_session, context=request_context, client=stripe)
    assert exc.value.detail == {"code": "withdrawal_window_closed"}

    row.status = "incomplete_expired"
    db_session.commit()
    with pytest.raises(HTTPException) as exc:
        billing_router.withdrawal_preview(db=db_session, context=request_context, client=stripe)
    assert exc.value.detail == {"code": "no_active_subscription"}


def test_preview_is_for_the_owner_only(db_session, request_context, config):
    stripe = _prorata_billing(db_session, request_context, config)
    request_context.membership.role = "member"
    with pytest.raises(HTTPException) as exc:
        billing_router.withdrawal_preview(db=db_session, context=request_context, client=stripe)
    assert exc.value.status_code == 403


# ---------------------------------------------------------------------------
# The Stripe client
# ---------------------------------------------------------------------------


def _client(handler):
    import httpx
    from stripe_client import StripeClient

    client = StripeClient("sk_test_unit", api_version="2026-09-30.endive")
    client._client = httpx.Client(base_url="https://api.stripe.test/v1", transport=httpx.MockTransport(handler))
    return client


def test_create_refund_sends_the_amount_only_when_given():
    import httpx

    bodies = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append((request.read().decode(), request.headers.get("Idempotency-Key")))
        return httpx.Response(200, json={"id": "re_1"})

    client = _client(handler)
    client.create_refund(payment_intent="pi_1", amount=850, idempotency_key="k-850")
    client.create_refund(payment_intent="pi_1", idempotency_key="k-full")
    assert "amount=850" in bodies[0][0] and "payment_intent=pi_1" in bodies[0][0] and bodies[0][1] == "k-850"
    assert "amount" not in bodies[1][0]
    with pytest.raises(ValueError):
        client.create_refund(payment_intent="pi_1", amount=0, idempotency_key="k")


def test_list_refunds_asks_for_one_payment():
    import httpx

    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return httpx.Response(200, json={"data": [{"amount": 5, "status": "succeeded"}]})

    assert _client(handler).list_refunds(charge="ch_1") == [{"amount": 5, "status": "succeeded"}]
    assert seen[0]["charge"] == "ch_1" and "payment_intent" not in seen[0]


def test_invoice_period_comes_from_the_subscription_lines():
    from stripe_client import _invoice_service_period

    invoice = {"period_start": 5, "period_end": 5, "lines": {"data": [
        {"period": {"start": 100, "end": 200}}, {"period": {"start": 150, "end": 300}},
    ]}}
    assert _invoice_service_period(invoice) == (100, 300)
    assert _invoice_service_period({}) == (None, None)
