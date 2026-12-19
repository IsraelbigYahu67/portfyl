"""The withdrawal function stays available for the whole 14-day period after a
paid order (Directive 2011/83 art. 11a), also after the customer cancelled the
subscription, after it ended, and with the workspace on Free; and only until
that order has been withdrawn. Stripe and the mailer are faked."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import select

import routers.billing as billing_router
from audit import record_audit_event
from billing_config import withdrawal_ends_at, withdrawal_last_day, withdrawal_open
from billing_withdrawal import find_withdrawable_order
from models import AuditLog, Subscription
from tests.test_billing import _fake_request, _subscription
from tests.test_billing_w6 import (  # noqa: F401 - fixtures are imported by name
    RefundingStripe,
    _actions,
    _mailer,
    _subscribed,
    _withdraw,
    config,
)

DAY = timedelta(days=1)


def _fresh_stripe(db, request_context, config, **extra) -> RefundingStripe:
    base = _subscribed(db, request_context, config, **extra)
    return RefundingStripe(subscriptions=base.subscriptions)


def _window(db, request_context, config, *, now=None):
    return billing_router._status_payload(
        db, _fake_request(config), request_context, now=now,
    )["withdrawal_window"]


def _set_order_time(db, when: datetime) -> None:
    for row in db.scalars(select(Subscription)):
        row.created_at = when
    db.commit()


# ---------------------------------------------------------------------------
# The status payload
# ---------------------------------------------------------------------------


def test_no_window_without_any_order(db_session, request_context, config):
    assert _window(db_session, request_context, config) is None


def test_window_for_a_running_subscription(db_session, request_context, config):
    _fresh_stripe(db_session, request_context, config)
    ordered = datetime.now(timezone.utc) - 2 * DAY
    _set_order_time(db_session, ordered)

    window = _window(db_session, request_context, config)

    assert window["open"] is True and window["plan"] == "investor" and window["subscription_live"] is True
    assert datetime.fromisoformat(window["ordered_at"]) == ordered
    assert window["last_day"] == withdrawal_last_day(ordered).isoformat()
    # The server deadline is never earlier than the end of the Czech last day.
    assert datetime.fromisoformat(window["ends_at"]) >= datetime.fromisoformat(window["ordered_at"]) + 14 * DAY


def test_window_stays_after_the_customer_cancelled(db_session, request_context, config):
    _fresh_stripe(db_session, request_context, config, cancel_at_period_end=True)

    status = billing_router._status_payload(db_session, _fake_request(config), request_context)

    assert status["subscription"]["cancel_at_period_end"] is True
    assert status["withdrawal_window"]["subscription_live"] is True


def test_window_stays_when_the_subscription_already_ended(db_session, request_context, config):
    ended_at = int((datetime.now(timezone.utc) - DAY).timestamp())
    _fresh_stripe(db_session, request_context, config, status="canceled", ended_at=ended_at)

    status = billing_router._status_payload(db_session, _fake_request(config), request_context)

    assert status["subscription"] is None  # nothing live: the workspace is on Free
    assert status["plan"] == "free"
    assert status["withdrawal_window"]["open"] is True
    assert status["withdrawal_window"]["subscription_live"] is False
    assert status["withdrawal_window"]["plan"] == "investor"


def test_window_closes_after_the_period(db_session, request_context, config):
    _fresh_stripe(db_session, request_context, config, status="canceled", ended_at=1)
    _set_order_time(db_session, datetime.now(timezone.utc) - 20 * DAY)

    assert _window(db_session, request_context, config) is None


@pytest.mark.parametrize("status", ["incomplete", "incomplete_expired"])
def test_an_unpaid_row_is_not_an_order(db_session, request_context, config, status):
    _fresh_stripe(db_session, request_context, config, status=status)

    assert _window(db_session, request_context, config) is None


# ---------------------------------------------------------------------------
# Withdrawing
# ---------------------------------------------------------------------------


def test_withdrawal_after_cancelling_refunds_and_ends_the_subscription(
    db_session, request_context, config, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _fresh_stripe(db_session, request_context, config, cancel_at_period_end=True)

    result = _withdraw(db_session, request_context, config, stripe, mailer=_mailer())

    assert stripe.refunds == ["pi_1"] and stripe.cancelled == ["sub_1"]
    assert result["withdrawal"]["refunded"] is True
    assert result["subscription"] is None
    assert result["withdrawal_window"] is None  # the button disappears
    completed = db_session.scalars(select(AuditLog).where(AuditLog.action == "billing.withdrawal.completed")).one()
    assert completed.event_metadata["subscription_id"] == "sub_1"


def test_withdrawal_of_an_already_ended_subscription_refunds_without_cancelling_again(
    db_session, request_context, config, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    ended_at = int((datetime.now(timezone.utc) - DAY).timestamp())
    stripe = _fresh_stripe(db_session, request_context, config, status="canceled", ended_at=ended_at)
    mailer = _mailer()

    preview = billing_router.withdrawal_preview(db=db_session, context=request_context, client=stripe)
    assert preview["withdrawal_open"] is True and preview["paid_cents"] == 599

    result = _withdraw(db_session, request_context, config, stripe, mailer=mailer)

    assert stripe.refunds == ["pi_1"]
    assert stripe.cancelled == []  # Stripe already reports it cancelled
    assert result["withdrawal"]["refunded"] is True and result["withdrawal"]["amount_cents"] == 599
    assert result["withdrawal_window"] is None
    (message,) = mailer.transport.sent
    assert message.tag == "withdrawal_confirmed"
    assert _actions(db_session) == ["billing.withdrawal.completed", "billing.withdrawal.requested"]


def test_a_withdrawn_order_cannot_be_withdrawn_twice(db_session, request_context, config, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    stripe = _fresh_stripe(db_session, request_context, config)
    _withdraw(db_session, request_context, config, stripe, mailer=_mailer())
    refunds_before = list(stripe.refunds)

    with pytest.raises(HTTPException) as exc:
        _withdraw(db_session, request_context, config, stripe, mailer=_mailer())
    assert exc.value.status_code == 409 and exc.value.detail == {"code": "withdrawal_already_done"}

    with pytest.raises(HTTPException) as exc:
        billing_router.withdrawal_preview(db=db_session, context=request_context, client=stripe)
    assert exc.value.detail == {"code": "withdrawal_already_done"}
    assert stripe.refunds == refunds_before
    assert _window(db_session, request_context, config) is None


def test_a_withdrawal_recorded_before_the_subscription_id_was_logged_still_counts(
    db_session, request_context, config,
):
    _fresh_stripe(db_session, request_context, config, status="canceled", ended_at=1)
    record_audit_event(
        db_session, actor_user_id=request_context.user.id, workspace_id=request_context.workspace.id,
        action="billing.withdrawal.completed", metadata={"plan": "investor"},
    )
    db_session.commit()

    lookup = find_withdrawable_order(db_session, request_context.workspace.id, datetime.now(timezone.utc))

    assert lookup.subscription is None and lookup.refusal == "withdrawal_already_done"


def test_withdrawal_after_the_period_and_without_a_paid_order_is_refused(
    db_session, request_context, config,
):
    with pytest.raises(HTTPException) as exc:
        _withdraw(db_session, request_context, config, RefundingStripe())
    assert exc.value.detail == {"code": "no_active_subscription"}

    stripe = _fresh_stripe(db_session, request_context, config, status="canceled", ended_at=1)
    _set_order_time(db_session, datetime.now(timezone.utc) - 20 * DAY)
    with pytest.raises(HTTPException) as exc:
        _withdraw(db_session, request_context, config, stripe)
    assert exc.value.detail == {"code": "withdrawal_window_closed"}
    assert stripe.refunds == [] and stripe.cancelled == []


def test_withdrawal_is_for_the_owner_also_when_the_subscription_ended(db_session, request_context, config):
    stripe = _fresh_stripe(db_session, request_context, config, status="canceled", ended_at=1)
    request_context.membership.role = "member"

    with pytest.raises(HTTPException) as exc:
        _withdraw(db_session, request_context, config, stripe)

    assert exc.value.status_code == 403
    assert stripe.refunds == []


# ---------------------------------------------------------------------------
# Several orders
# ---------------------------------------------------------------------------


def test_the_newest_unwithdrawn_order_in_the_period_is_the_one_offered(db_session, request_context):
    workspace = request_context.workspace
    now = datetime.now(timezone.utc)
    _subscription(db_session, workspace, stripe_subscription_id="sub_old", status="canceled",
                  ended_at=now - 4 * DAY, created_at=now - 5 * DAY, plan="investor")
    _subscription(db_session, workspace, stripe_subscription_id="sub_new", created_at=now - DAY, plan="pro")
    db_session.commit()

    lookup = find_withdrawable_order(db_session, workspace.id, now)
    assert lookup.subscription.stripe_subscription_id == "sub_new" and lookup.live is True

    # Once the newer order was withdrawn the older one (its own contract) is offered.
    record_audit_event(
        db_session, actor_user_id=request_context.user.id, workspace_id=workspace.id,
        action="billing.withdrawal.completed", metadata={"subscription_id": "sub_new"},
    )
    db_session.commit()
    lookup = find_withdrawable_order(db_session, workspace.id, now)
    assert lookup.subscription.stripe_subscription_id == "sub_old" and lookup.live is False


# ---------------------------------------------------------------------------
# The 3-day buffer after the latest zone deadline (DirectCase answer 3)
# ---------------------------------------------------------------------------


def test_button_stays_open_three_days_after_latest_zone_deadline():
    ordered = datetime(2026, 3, 4, 12, tzinfo=timezone.utc)
    ends_at = withdrawal_ends_at(ordered)
    assert withdrawal_open(ordered, ends_at + timedelta(days=3) - timedelta(seconds=1)) is True
    assert withdrawal_open(ordered, ends_at + timedelta(days=3, seconds=1)) is False


def test_displayed_deadline_unchanged():
    # Values computed from the code before the buffer was added: the buffer
    # only widens what the server accepts, never what the customer is shown.
    ordered = datetime(2026, 3, 4, 12, tzinfo=timezone.utc)
    assert withdrawal_ends_at(ordered) == datetime(2026, 3, 19, 4, tzinfo=timezone.utc)
    assert withdrawal_last_day(ordered).isoformat() == "2026-03-18"
    ordered = datetime(2026, 12, 10, 9, 30, tzinfo=timezone.utc)
    assert withdrawal_ends_at(ordered) == datetime(2026, 12, 29, 4, tzinfo=timezone.utc)
    assert withdrawal_last_day(ordered).isoformat() == "2026-12-28"
