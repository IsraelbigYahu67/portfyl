"""The Stripe credit of the referral program (backend/referral_credit.py): a
referrer who already pays gets their next monthly invoice free (a 100 % once
coupon on their subscription), one credit at a time, consumed only when Stripe
shows an invoice that used it, turned into Pro days when the subscription ends
first. Stripe is faked by a stateful `CreditStripe`; it also checks that no
database transaction is open while Stripe is called."""
from __future__ import annotations

from datetime import timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select

import referral_credit
import referrals
from billing_sync import reward_referrals_after_commit
from models import AuditLog, Referral, ReferralReward, Subscription
from stripe_client import StripeError
from tests.test_referrals import (  # noqa: F401 - fixtures are imported by name
    NOW,
    _invite,
    _person,
    _qualify,
    on,
)

COUPON = "coupon_free_month"
DAY = timedelta(days=1)


class CreditStripe:
    """Just enough Stripe for the referral credit and the refund check."""

    def __init__(self, db=None):
        self.db = db
        self.subs: dict[str, dict] = {}
        self.invoices: dict[str, list[dict]] = {}
        self.payments: dict[str, list[dict]] = {}
        self.refunds: dict[str, list[dict]] = {}
        self.writes: list[dict] = []
        self.reads = 0
        self.fail_writes: StripeError | None = None
        self.fail_reads: StripeError | None = None
        self.on_write = None
        self._n = 0

    def add_sub(self, sid, *, status="active", discounts=(), cancel=False, schedule=None):
        self.subs[sid] = {
            "id": sid, "status": status, "cancel_at_period_end": cancel, "cancel_at": None,
            "schedule": schedule, "discounts": [dict(d) for d in discounts],
        }

    def _check(self):
        self.reads += 1
        if self.db is not None:
            assert not self.db.in_transaction(), "Stripe was called inside a database transaction"

    # --- what billing_sync.fetch_subscription_state needs
    def retrieve_subscription(self, sid):
        self._check()
        if self.fail_reads:
            raise self.fail_reads
        sub = self.subs[sid]
        return {k: v for k, v in sub.items() if k != "discounts"}

    def retrieve_schedule(self, schedule_id):
        self._check()
        return {"id": schedule_id, "status": "active"}

    # --- the referral credit
    def list_subscription_discounts(self, sid):
        self._check()
        if self.fail_reads:
            raise self.fail_reads
        if sid not in self.subs:
            raise StripeError("no such subscription", status=404, code="resource_missing")
        return [dict(d) for d in self.subs[sid]["discounts"]]

    def set_subscription_discounts(self, sid, *, keep_discount_ids, add_coupon_id, idempotency_key):
        self._check()
        if self.fail_writes:
            raise self.fail_writes
        if self.on_write:
            self.on_write()
        sub = self.subs[sid]
        kept = [d for d in sub["discounts"] if d["id"] in keep_discount_ids]
        if add_coupon_id:
            self._n += 1
            kept.append({"id": f"di_{self._n}", "coupon": add_coupon_id})
        sub["discounts"] = kept
        self.writes.append({
            "sid": sid, "keep": list(keep_discount_ids), "add": add_coupon_id, "key": idempotency_key,
        })
        return [dict(d) for d in kept]

    def list_subscription_invoices(self, sid, *, limit=12):
        self._check()
        if self.fail_reads:
            raise self.fail_reads
        return list(self.invoices.get(sid, []))

    def consume(self, sid, discount_id):
        """An invoice was created and the once-discount went with it."""
        sub = self.subs[sid]
        sub["discounts"] = [d for d in sub["discounts"] if d["id"] != discount_id]
        self.invoices.setdefault(sid, []).append(
            {"id": f"in_{len(self.invoices.get(sid, [])) + 1}", "created": 1, "discount_ids": [discount_id]}
        )

    def discounts(self, sid):
        return [d["id"] for d in self.subs[sid]["discounts"]]

    # --- the refund check
    def list_paid_payments(self, sid):
        self._check()
        return list(self.payments.get(sid, []))

    def list_refunds(self, *, payment_intent=None, charge=None):
        self._check()
        return list(self.refunds.get(payment_intent or charge, []))


@pytest.fixture
def credit_on(on, monkeypatch):
    monkeypatch.setenv(referrals.STRIPE_CREDIT_ENABLED_ENV, "1")
    monkeypatch.setenv(referrals.COUPON_ID_ENV, COUPON)


def _paying(db, workspace, stripe, sid=None, **sub):
    """`workspace` has a live, paid subscription that Stripe knows too."""
    sid = sid or f"sub_{uuid4().hex[:8]}"
    db.add(Subscription(
        workspace_id=workspace.id, stripe_subscription_id=sid, stripe_customer_id="cus_x",
        stripe_price_id="price_x", plan="investor", status="active",
        current_period_end=NOW + 20 * DAY,
    ))
    db.flush()
    stripe.add_sub(sid, **sub)
    return sid


def _earn(db, referrer, name, *, ip=None):
    """One invitee pays; the reward is created for `referrer` (a user and a workspace)."""
    _, _, referral = _invite(db, referrer, name, ip=ip)
    _qualify(db, referral)
    referrals.process_pending_rewards(db, now=NOW)
    return db.scalar(select(ReferralReward).where(ReferralReward.referral_id == referral.id))


def _rewards(db):
    return list(db.scalars(select(ReferralReward).order_by(ReferralReward.earned_at, ReferralReward.id)))


def _apply(db, stripe, now=NOW):
    return referral_credit.apply_stripe_credits(db, stripe, now=now)


# --- switches -----------------------------------------------------------------


def test_without_the_switch_or_the_coupon_nothing_calls_stripe(db_session, on, monkeypatch):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    reward = _earn(db_session, referrer, "friend")
    assert (reward.reward_kind, reward.status) == ("stripe_credit", "earned")

    assert referral_credit.apply_stripe_credits(db_session, stripe, now=NOW)["credit_applied"] == 0
    monkeypatch.setenv(referrals.STRIPE_CREDIT_ENABLED_ENV, "1")  # switch, no coupon id
    assert referral_credit.apply_stripe_credits(db_session, stripe, now=NOW)["credit_applied"] == 0
    monkeypatch.delenv(referrals.STRIPE_CREDIT_ENABLED_ENV)
    monkeypatch.setenv(referrals.COUPON_ID_ENV, COUPON)  # coupon id, no switch
    assert referral_credit.apply_stripe_credits(db_session, stripe, now=NOW)["credit_applied"] == 0
    assert stripe.reads == 0 and stripe.writes == []
    assert db_session.get(ReferralReward, reward.id).status == "earned"


def test_the_whole_program_off_applies_nothing(db_session, monkeypatch):
    monkeypatch.setenv(referrals.STRIPE_CREDIT_ENABLED_ENV, "1")
    monkeypatch.setenv(referrals.COUPON_ID_ENV, COUPON)
    monkeypatch.delenv("PORTFYL_REFERRALS_ENABLED", raising=False)
    stripe = CreditStripe(db_session)
    assert referral_credit.apply_stripe_credits(db_session, stripe, now=NOW) == {
        "credit_applied": 0, "credit_deferred": 0, "credit_errors": 0}
    assert referral_credit.run_credit_maintenance(db_session, stripe, now=NOW, env={}) is not None
    assert referrals.run_maintenance(db_session, now=NOW, client=stripe) == {}
    assert stripe.reads == 0


# --- applying the credit ---------------------------------------------------------


def test_the_next_invoice_is_made_free_and_other_discounts_are_kept(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    sid = _paying(db_session, referrer[1], stripe, discounts=[{"id": "di_old", "coupon": "other"}])
    reward = _earn(db_session, referrer, "friend")

    assert _apply(db_session, stripe)["credit_applied"] == 1

    (write,) = stripe.writes
    assert write["keep"] == ["di_old"] and write["add"] == COUPON
    assert write["key"] == f"referral-credit-{reward.id}-0"  # derived from the reward id
    assert sorted(stripe.discounts(sid)) == ["di_1", "di_old"]
    db_session.refresh(reward)
    assert reward.status == "applied" and reward.applied_at is not None
    assert (reward.stripe_subscription_id, reward.stripe_discount_id) == (sid, "di_1")
    event = db_session.scalar(select(AuditLog).where(AuditLog.action == "referral.credit_applied"))
    assert event.workspace_id == referrer[1].id and event.event_metadata == {"reward_kind": "stripe_credit"}


def test_applying_twice_never_puts_two_discounts_on(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    sid = _paying(db_session, referrer[1], stripe)
    _earn(db_session, referrer, "f1")
    _earn(db_session, referrer, "f2", ip="203.0.113.7")
    for _ in range(3):
        _apply(db_session, stripe)
    assert len(stripe.writes) == 1 and len(stripe.discounts(sid)) == 1
    assert [r.status for r in _rewards(db_session)] == ["applied", "earned"]


def test_a_discount_already_on_the_subscription_is_adopted_not_doubled(db_session, credit_on):
    """The app crashed after Stripe accepted the coupon and before the row was
    saved: the next run finds the coupon and adopts it."""
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    sid = _paying(db_session, referrer[1], stripe, discounts=[{"id": "di_ours", "coupon": COUPON}])
    reward = _earn(db_session, referrer, "friend")

    assert _apply(db_session, stripe)["credit_applied"] == 1
    assert stripe.writes == []
    db_session.refresh(reward)
    assert (reward.status, reward.stripe_discount_id) == ("applied", "di_ours")
    assert stripe.discounts(sid) == ["di_ours"]


def test_stripe_is_never_called_inside_a_transaction(db_session, credit_on):
    stripe = CreditStripe(db_session)  # asserts `not db.in_transaction()` on every call
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    _earn(db_session, referrer, "friend")
    _apply(db_session, stripe)
    referral_credit.sync_applied_credits(db_session, stripe, now=NOW)
    referral_credit.settle_revocations(db_session, stripe, now=NOW)
    assert stripe.reads > 0


@pytest.mark.parametrize("state", [
    {"cancel": True}, {"schedule": "sub_sched_1"}, {"status": "past_due"},
])
def test_a_cancelling_or_changing_or_unpaid_subscription_waits(db_session, credit_on, state):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe, **state)
    reward = _earn(db_session, referrer, "friend")
    assert _apply(db_session, stripe)["credit_applied"] == 0
    assert stripe.writes == [] and db_session.get(ReferralReward, reward.id).status == "earned"


def test_a_subscription_marked_cancelling_in_our_database_waits_without_calling_stripe(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    db_session.scalar(select(Subscription)).cancel_at_period_end = True
    _earn(db_session, referrer, "friend")
    assert _apply(db_session, stripe) == {"credit_applied": 0, "credit_deferred": 1, "credit_errors": 0}
    assert stripe.reads == 0


def test_a_stripe_failure_leaves_the_credit_earned_and_the_next_run_retries(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    reward = _earn(db_session, referrer, "friend")
    stripe.fail_writes = StripeError("down", status=503, transient=True)

    assert _apply(db_session, stripe) == {"credit_applied": 0, "credit_deferred": 0, "credit_errors": 1}
    assert db_session.get(ReferralReward, reward.id).status == "earned"

    stripe.fail_writes = None
    assert _apply(db_session, stripe, now=NOW + DAY)["credit_applied"] == 1
    assert db_session.get(ReferralReward, reward.id).status == "applied"


def test_a_stripe_failure_never_fails_the_webhook_hook(db_session, credit_on, monkeypatch):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    _, _, referral = _invite(db_session, referrer, "friend")
    _qualify(db_session, referral)
    db_session.commit()
    stripe.fail_reads = StripeError("down", status=503, transient=True)

    reward_referrals_after_commit(db_session, lambda: stripe)  # does not raise

    reward = db_session.scalar(select(ReferralReward))
    assert reward.status == "earned"  # rewarded, credit retried by the daily run
    assert db_session.get(Referral, referral.id).status == "rewarded"


def test_the_webhook_hook_applies_the_credit_right_away(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    _, _, referral = _invite(db_session, referrer, "friend")
    _qualify(db_session, referral)
    db_session.commit()
    reward_referrals_after_commit(db_session, lambda: stripe)
    assert db_session.scalar(select(ReferralReward)).status == "applied"


def test_a_non_paying_referrer_still_gets_pro_days_not_a_discount(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "free")
    reward = _earn(db_session, referrer, "friend")
    assert (reward.reward_kind, reward.status) == ("pro_grant", "granted")
    _apply(db_session, stripe)
    assert stripe.reads == 0


# --- one at a time, consumed from Stripe's state -----------------------------------


def test_credits_are_queued_one_invoice_at_a_time(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    sid = _paying(db_session, referrer[1], stripe)
    _earn(db_session, referrer, "f1")
    _earn(db_session, referrer, "f2", ip="203.0.113.7")
    _earn(db_session, referrer, "f3", ip="203.0.113.8")

    _apply(db_session, stripe)
    assert [r.status for r in _rewards(db_session)] == ["applied", "earned", "earned"]

    # Month passes: Stripe makes the next invoice, the discount is used up.
    first = _rewards(db_session)[0]
    stripe.consume(sid, first.stripe_discount_id)
    assert referral_credit.sync_applied_credits(db_session, stripe, now=NOW + 30 * DAY)["credit_consumed"] == 1
    assert [r.status for r in _rewards(db_session)] == ["consumed", "earned", "earned"]
    assert _rewards(db_session)[0].consumed_at is not None

    _apply(db_session, stripe, now=NOW + 30 * DAY)
    assert [r.status for r in _rewards(db_session)] == ["consumed", "applied", "earned"]
    assert len(stripe.writes) == 2  # one coupon per credit, never two at once


def test_time_alone_never_consumes_a_credit(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    reward = _earn(db_session, referrer, "friend")
    _apply(db_session, stripe)
    for days in (31, 90, 400):
        summary = referral_credit.sync_applied_credits(db_session, stripe, now=NOW + days * DAY)
        assert summary["credit_consumed"] == 0
    assert db_session.get(ReferralReward, reward.id).status == "applied"


def test_a_vanished_discount_without_an_invoice_is_never_applied_again(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    sid = _paying(db_session, referrer[1], stripe)
    reward = _earn(db_session, referrer, "friend")
    _apply(db_session, stripe)
    stripe.subs[sid]["discounts"] = []  # someone removed it by hand: no invoice used it

    summary = referral_credit.sync_applied_credits(db_session, stripe, now=NOW + 40 * DAY)
    assert summary["credit_unconfirmed"] == 1 and summary["credit_consumed"] == 0
    _apply(db_session, stripe, now=NOW + 40 * DAY)
    assert db_session.get(ReferralReward, reward.id).status == "applied"
    assert len(stripe.writes) == 1  # never given a second time


# --- the subscription ends before the credit is used ----------------------------------


def test_an_earned_credit_becomes_pro_days_when_the_referrer_stops_paying(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    reward = _earn(db_session, referrer, "friend")
    assert reward.status == "earned"
    sub = db_session.scalar(select(Subscription))
    sub.status, sub.ended_at = "canceled", NOW + DAY

    summary = referrals.convert_orphaned_credits(db_session, now=NOW + 2 * DAY)
    assert summary["converted"] == 1
    db_session.refresh(reward)
    assert (reward.reward_kind, reward.status) == ("pro_grant", "granted")
    assert reward.grant_expires_at.replace(tzinfo=NOW.tzinfo) == NOW + 2 * DAY + 30 * DAY
    assert referrals.active_referral_grant(db_session, referrer[1].id, NOW + 3 * DAY) is not None
    assert db_session.scalar(select(AuditLog).where(AuditLog.action == "referral.credit_converted"))
    assert referrals.convert_orphaned_credits(db_session, now=NOW + 3 * DAY)["converted"] == 0  # once


def test_a_credit_is_not_converted_while_the_referrer_still_pays(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    reward = _earn(db_session, referrer, "friend")
    assert referrals.convert_orphaned_credits(db_session, now=NOW + 5 * DAY)["converted"] == 0
    assert db_session.get(ReferralReward, reward.id).reward_kind == "stripe_credit"


def test_an_applied_credit_unused_when_the_subscription_ends_becomes_pro_days(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    sid = _paying(db_session, referrer[1], stripe)
    reward = _earn(db_session, referrer, "friend")
    _apply(db_session, stripe)
    sub = db_session.scalar(select(Subscription))
    sub.status, sub.ended_at = "canceled", NOW + DAY
    stripe.subs[sid]["discounts"] = []  # Stripe drops discounts with a cancelled subscription

    summary = referral_credit.sync_applied_credits(db_session, stripe, now=NOW + 2 * DAY)
    assert summary["credit_converted"] == 1
    db_session.refresh(reward)
    assert (reward.reward_kind, reward.status) == ("pro_grant", "granted")


def test_an_applied_credit_that_an_invoice_used_stays_consumed_when_the_subscription_ends(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    sid = _paying(db_session, referrer[1], stripe)
    reward = _earn(db_session, referrer, "friend")
    _apply(db_session, stripe)
    db_session.refresh(reward)
    stripe.consume(sid, reward.stripe_discount_id)
    sub = db_session.scalar(select(Subscription))
    sub.status, sub.ended_at = "canceled", NOW + 40 * DAY

    referral_credit.sync_applied_credits(db_session, stripe, now=NOW + 41 * DAY)
    db_session.refresh(reward)
    assert (reward.reward_kind, reward.status) == ("stripe_credit", "consumed")


def test_converted_pro_days_stack_after_an_existing_grant(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    credit = _earn(db_session, referrer, "f1")
    sub = db_session.scalar(select(Subscription))
    sub.status, sub.ended_at = "canceled", NOW + DAY
    grant = _earn(db_session, referrer, "f2", ip="203.0.113.9")  # now a non-payer: 30 days
    assert grant.reward_kind == "pro_grant"

    referrals.convert_orphaned_credits(db_session, now=NOW + 2 * DAY)
    db_session.refresh(credit)
    assert credit.grant_expires_at.replace(tzinfo=NOW.tzinfo) == grant.grant_expires_at.replace(tzinfo=NOW.tzinfo) + 30 * DAY


# --- the daily run -----------------------------------------------------------------


def test_the_daily_run_applies_settles_and_reports(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    _earn(db_session, referrer, "friend")
    summary = referrals.run_maintenance(db_session, now=NOW, client=stripe)
    assert summary["credit_applied"] == 1 and summary["purged"] == 0
    assert [r.status for r in _rewards(db_session)] == ["applied"]


def test_the_daily_run_without_a_stripe_client_still_converts(db_session, credit_on):
    referrer = _person(db_session, "payer")
    stripe = CreditStripe(db_session)
    _paying(db_session, referrer[1], stripe)
    reward = _earn(db_session, referrer, "friend")
    sub = db_session.scalar(select(Subscription))
    sub.status, sub.ended_at = "canceled", NOW + DAY
    summary = referrals.run_maintenance(db_session, now=NOW + 2 * DAY, client=None)
    assert summary["converted"] == 1
    assert db_session.get(ReferralReward, reward.id).reward_kind == "pro_grant"


def test_one_failing_daily_step_does_not_stop_the_others(db_session, credit_on, monkeypatch):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    _earn(db_session, referrer, "friend")

    def boom(*args, **kwargs):
        raise RuntimeError("sync broke")

    monkeypatch.setattr(referral_credit, "sync_applied_credits", boom)
    summary = referrals.run_maintenance(db_session, now=NOW, client=stripe)
    assert summary["sync_failed"] == 1 and summary["credit_applied"] == 1
