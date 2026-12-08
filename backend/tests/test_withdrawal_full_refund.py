"""Withdrawal within 14 days: the customer gets the FULL amount paid back,
nothing is kept back (operator decision 2026-12-08, replacing the pro-rata
variant). Stripe and the mailer are faked."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import select

import routers.billing as billing_router
from account_deletion import RefundOutcome, _read_refund_trace, delete_workspace_now
from billing_config import CHECKOUT_CONSENT_VERSION
from billing_withdrawal import preview_payload, refund_payments
from models import AuditLog, Subscription, WorkspaceSetting
from tests.test_account_deletion import (  # noqa: F401 - fixtures
    NOW,
    RecordingIdentityAdmin,
    RefundStripe,
    _add_subscription,
    _delete_with_stripe,
    _identity,
)
from tests.test_billing import _fake_request
from tests.test_billing_w6 import (  # noqa: F401 - fixtures
    RefundingStripe,
    _mailer,
    _subscribed,
    config,
)

D = timedelta(days=1)


def ts(value: datetime) -> int:
    return int(value.timestamp())


# ---------------------------------------------------------------------------
# The pure rule
# ---------------------------------------------------------------------------

def test_consent_version_is_the_full_refund_wording():
    assert CHECKOUT_CONSENT_VERSION == "2026-12-08"


def test_refund_is_the_whole_amount_paid_of_every_payment():
    payments = [
        {"kind": "payment_intent", "id": "pi_1", "amount_cents": 500, "currency": "eur"},
        {"kind": "charge", "id": "ch_2", "amount_cents": 499, "currency": "eur"},
    ]
    refunds = refund_payments(payments)
    assert [(r.paid_cents, r.refund_cents) for r in refunds] == [(500, 500), (499, 499)]
    assert preview_payload(refunds, computed_at=NOW) == {
        "refund_cents": 999, "paid_cents": 999, "currency": "eur", "computed_at": NOW.isoformat(),
    }


def test_preview_payload_has_no_retained_part_and_nothing_paid_is_none():
    nothing = preview_payload([], computed_at=NOW)
    assert nothing == {"refund_cents": None, "paid_cents": None, "currency": None, "computed_at": NOW.isoformat()}
    assert "retained_cents" not in nothing
    assert "retained_cents" not in preview_payload(refund_payments([{"id": "x", "amount_cents": 1}]), computed_at=NOW)


def _consent_row(db, context, *, version=CHECKOUT_CONSENT_VERSION, at, accepted=True):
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


# ---------------------------------------------------------------------------
# Deletion inside the window
# ---------------------------------------------------------------------------

ORDERED = NOW - timedelta(days=4, hours=12)  # 4.5 days used


def _payment(paid=999, *, ordered=ORDERED, days=30, pid="pi_1"):
    # Stripe's service period is still sent along; it must not matter.
    return {
        "kind": "payment_intent", "id": pid, "amount_cents": paid, "currency": "eur", "invoice": "in_1",
        "period_start": ts(ordered), "period_end": ts(ordered + days * D),
    }


class FullRefundStripe(RefundStripe):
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
        owed = payment["amount_cents"] - sum(int(r["amount"]) for r in self.existing if r["status"] == "succeeded")
        return {"id": "re_1", "amount": owed, "currency": "eur", "status": "succeeded"}


def _setup(db, context, *, consent=CHECKOUT_CONSENT_VERSION, ordered=ORDERED):
    _add_subscription(db, context, stripe_subscription_id="sub_p", created_at=ordered)
    if consent is not None:
        _consent_row(db, context, version=consent, at=ordered - timedelta(minutes=2))


@pytest.mark.parametrize("elapsed_days", [0, 1, 4.5, 13])
def test_deletion_refunds_the_full_amount_whatever_time_has_passed(db_session, request_context, elapsed_days):
    ordered = NOW - timedelta(days=elapsed_days, minutes=1)
    _setup(db_session, request_context, ordered=ordered)
    stripe = FullRefundStripe([_payment(ordered=ordered)])

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert stripe.amounts == [None]  # no amount: the whole payment
    assert "-full-" in stripe.refunds[0]["key"]
    assert [e[0] for e in stripe.events] == ["list", "refund", "cancel"]  # refund is created in the request
    assert result.refund == RefundOutcome(refunded=True, amount_cents=999, currency="eur")


@pytest.mark.parametrize("consent", [None, "2026-11-24", "2026-12-07", CHECKOUT_CONSENT_VERSION, "2027-02-01"])
def test_consent_version_is_irrelevant_to_the_refund(db_session, request_context, consent):
    _setup(db_session, request_context, consent=consent)
    stripe = FullRefundStripe([_payment()])

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert stripe.amounts == [None]
    assert result.refund.amount_cents == 999


def test_a_payment_whose_period_is_used_up_is_still_refunded_in_full(db_session, request_context):
    _setup(db_session, request_context)
    stripe = FullRefundStripe([_payment(days=2)])  # the 2-day period would be used up

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    db_session.commit()

    assert len(stripe.refunds) == 1
    assert stripe.cancelled == ["sub_p"]
    assert result.refund.refunded is True and result.refund.amount_cents == 999
    from models import Workspace
    assert db_session.get(Workspace, request_context.workspace.id) is None


def test_every_payment_is_refunded_in_full(db_session, request_context):
    _setup(db_session, request_context)
    stripe = FullRefundStripe([_payment(), _payment(499, pid="pi_2")])

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert [r["payment_intent"] for r in stripe.refunds] == ["pi_1", "pi_2"]
    assert result.refund.amount_cents == 999 + 499


def test_retry_tops_up_to_the_full_amount_instead_of_refunding_twice(db_session, request_context):
    _setup(db_session, request_context)
    # An earlier attempt refunded 500 of the 999 paid: Stripe is asked for the
    # remainder (no amount) and the total reported is the whole payment.
    stripe = FullRefundStripe([_payment()], existing=[{"amount": 500, "status": "succeeded"},
                                                      {"amount": 999, "status": "failed"}])
    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    assert stripe.amounts == [None] and len(stripe.refunds) == 1
    assert result.refund.amount_cents == 999


def test_retry_after_everything_is_already_back_creates_no_second_refund(db_session, request_context):
    _setup(db_session, request_context)
    stripe = FullRefundStripe([_payment()], existing=[{"amount": 999, "status": "succeeded"}])
    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    assert stripe.refunds == []
    assert stripe.cancelled == ["sub_p"]
    assert result.refund.refunded is True and result.refund.amount_cents == 999


def test_nothing_paid_means_nothing_refunded_but_the_subscription_is_cancelled(db_session, request_context):
    _setup(db_session, request_context)
    stripe = FullRefundStripe([])

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert stripe.refunds == [] and stripe.cancelled == ["sub_p"]
    assert result.refund == RefundOutcome()


def test_window_closed_means_no_refund(db_session, request_context):
    old = NOW - 30 * D
    _add_subscription(db_session, request_context, stripe_subscription_id="sub_old", created_at=old)
    stripe = FullRefundStripe([_payment(ordered=old)])

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert stripe.refunds == []
    assert stripe.cancelled == ["sub_old"]
    assert result.refund.refunded is False


def test_refund_trace_keeps_the_amount_and_old_traces_still_read(db_session, request_context):
    _setup(db_session, request_context)
    # The erasure fails after the refund: the trace is what is left.
    stripe = FullRefundStripe([_payment()])
    try:
        _delete_with_stripe(db_session, request_context, stripe, cancel=True, admin=_FailingAdmin())
    except Exception:
        db_session.rollback()
    trace = _read_refund_trace(db_session, request_context.workspace.id, now=NOW)
    assert trace.amount_cents == 999 and trace.refunded is True
    assert not hasattr(trace, "retained_cents")

    row = db_session.scalar(select(WorkspaceSetting).where(WorkspaceSetting.key == "privacy.withdrawal_refund"))
    # An old trace (written by the pro-rata variant, or even older) still reads.
    row.value = json.dumps({"amount_cents": 850, "retained_cents": 149, "currency": "eur", "at": NOW.isoformat()})
    db_session.commit()
    old = _read_refund_trace(db_session, request_context.workspace.id, now=NOW)
    assert old.refunded is True and old.amount_cents == 850


class _FailingAdmin:
    def delete_user(self, uid):
        raise RuntimeError("firebase down")


# ---------------------------------------------------------------------------
# The confirmation e-mail of a withdrawal by deletion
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

    _delete_with_mailer(db_session, request_context, FullRefundStripe([_payment()]), mailer)
    assert mailer.transport.sent == []  # the transaction is not committed yet
    db_session.commit()

    (message,) = mailer.transport.sent
    assert message.tag == "withdrawal_confirmed" and message.to == address
    assert "9,99 EUR" in message.text  # the whole amount paid
    assert "Pro" in message.text
    assert "CET" in message.text or "CEST" in message.text  # date and time of the withdrawal


def test_confirmation_is_not_sent_when_the_erasure_rolls_back(db_session, request_context):
    _setup(db_session, request_context)
    mailer = _mailer()
    _delete_with_mailer(db_session, request_context, FullRefundStripe([_payment()]), mailer)
    db_session.rollback()
    db_session.commit()
    assert mailer.transport.sent == []


def test_a_failing_mailer_never_fails_the_deletion(db_session, request_context):
    _setup(db_session, request_context)
    mailer = _mailer(ok=False)
    _delete_with_mailer(db_session, request_context, FullRefundStripe([_payment()]), mailer)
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


class _FullRefundBillingStripe(RefundingStripe):
    def __init__(self, *args, ordered, **kwargs):
        super().__init__(*args, **kwargs)
        self.payments = [_payment(ordered=ordered)]
        self.amounts = []

    def create_refund(self, *, payment_intent=None, charge=None, amount=None, idempotency_key):
        self.amounts.append(amount)
        self.refunds.append(payment_intent or charge)
        return {"id": "re_1", "status": "succeeded", "amount": 999, "currency": "eur"}


def _billing(db, context, config, *, consent=CHECKOUT_CONSENT_VERSION):
    ordered = datetime.now(timezone.utc) - timedelta(days=4, hours=12)
    base = _subscribed(db, context, config)
    stripe = _FullRefundBillingStripe(subscriptions=base.subscriptions, ordered=ordered)
    row = db.scalar(select(Subscription))
    row.created_at = ordered
    db.commit()
    if consent is not None:
        _consent_row(db, context, version=consent, at=ordered - timedelta(minutes=2))
    return stripe


def test_withdraw_endpoint_refunds_the_full_amount(db_session, request_context, config, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _billing(db_session, request_context, config)
    mailer = _mailer()

    result = billing_router.withdraw_from_contract(
        billing_router.WithdrawPayload(lang="cs"), _fake_request(config),
        db=db_session, context=request_context, client=stripe, config=config, mailer=mailer,
    )

    assert stripe.amounts == [None] and stripe.refunds == ["pi_1"]  # created in the request, whole payment
    assert result["withdrawal"]["amount_cents"] == 999
    assert "retained_cents" not in result["withdrawal"]
    completed = db_session.scalars(select(AuditLog).where(AuditLog.action == "billing.withdrawal.completed")).one()
    assert completed.event_metadata["amount_cents"] == 999
    assert "retained_cents" not in completed.event_metadata
    (message,) = mailer.transport.sent
    assert "9,99 EUR" in message.text


@pytest.mark.parametrize("consent", [None, "2026-11-24", "2026-12-07"])
def test_withdraw_endpoint_ignores_the_stored_consent_version(db_session, request_context, config, monkeypatch, consent):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _billing(db_session, request_context, config, consent=consent)

    result = billing_router.withdraw_from_contract(
        billing_router.WithdrawPayload(), _fake_request(config),
        db=db_session, context=request_context, client=stripe, config=config, mailer=_mailer(),
    )

    assert stripe.amounts == [None] and result["withdrawal"]["amount_cents"] == 999


def test_preview_returns_the_whole_amount_and_no_retained_part(db_session, request_context, config):
    stripe = _billing(db_session, request_context, config)

    preview = billing_router.withdrawal_preview(db=db_session, context=request_context, client=stripe)

    assert preview["withdrawal_open"] is True
    assert (preview["refund_cents"], preview["paid_cents"]) == (999, 999)
    assert "retained_cents" not in preview
    assert preview["currency"] == "eur" and preview["computed_at"]
    assert stripe.refunds == [] and stripe.cancelled == []  # changes nothing


def test_preview_and_reported_amount_both_mean_the_full_amount_paid_after_an_earlier_partial_refund(
    db_session, request_context, config,
):
    # Link or support already returned 500 of the 999 paid. The preview says what
    # the customer ends up with in total (the whole payment) and, to stay free of
    # extra Stripe calls, never looks at refunds; the refund Portfyl creates is
    # only the remainder, and the amount reported afterwards is again the total
    # returned for the payment (earlier part + remainder), not just the remainder.
    stripe = _billing(db_session, request_context, config)

    def no_refund_listing(**_kwargs):
        raise AssertionError("the preview must not list refunds")

    stripe.list_refunds = no_refund_listing
    preview = billing_router.withdrawal_preview(db=db_session, context=request_context, client=stripe)
    assert (preview["refund_cents"], preview["paid_cents"]) == (999, 999)

    partial = FullRefundStripe([_payment()], existing=[{"amount": 500, "status": "succeeded"}])
    sent = _delete_with_stripe(db_session, request_context, partial, cancel=True)
    assert partial.amounts == [None] and len(partial.refunds) == 1
    assert sent.refund.amount_cents == 999 == preview["refund_cents"]


def test_preview_does_not_depend_on_the_consent_version(db_session, request_context, config):
    stripe = _billing(db_session, request_context, config, consent=None)
    preview = billing_router.withdrawal_preview(db=db_session, context=request_context, client=stripe)
    assert preview["refund_cents"] == preview["paid_cents"] == 999


def test_preview_nothing_paid_and_refusals(db_session, request_context, config):
    stripe = _billing(db_session, request_context, config)
    stripe.payments = []
    preview = billing_router.withdrawal_preview(db=db_session, context=request_context, client=stripe)
    assert preview["refund_cents"] is None and preview["paid_cents"] is None and preview["currency"] is None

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
    stripe = _billing(db_session, request_context, config)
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


def test_create_refund_never_sends_an_amount():
    import httpx

    bodies = []

    def handler(request: httpx.Request) -> httpx.Response:
        bodies.append((request.read().decode(), request.headers.get("Idempotency-Key")))
        return httpx.Response(200, json={"id": "re_1"})

    client = _client(handler)
    client.create_refund(payment_intent="pi_1", idempotency_key="k-full")
    assert "payment_intent=pi_1" in bodies[0][0] and bodies[0][1] == "k-full"
    assert "amount" not in bodies[0][0]  # the whole remaining amount
    with pytest.raises(TypeError):
        client.create_refund(payment_intent="pi_1", amount=850, idempotency_key="k")


def test_list_refunds_asks_for_one_payment():
    import httpx

    seen = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(dict(request.url.params))
        return httpx.Response(200, json={"data": [{"amount": 5, "status": "succeeded"}]})

    assert _client(handler).list_refunds(charge="ch_1") == [{"amount": 5, "status": "succeeded"}]
    assert seen[0]["charge"] == "ch_1" and "payment_intent" not in seen[0]
