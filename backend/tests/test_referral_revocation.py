"""Cancelling a referral reward when the invitee gets their money back
(`referrals.revoke_for_referred_workspace`, `referral_credit.settle_revocations`
and the three callers: the withdrawal endpoint, the deletion inside the 14 days
and the check for a full refund made in Stripe). Stripe is faked."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import select

import referral_credit
import referrals
from account_deletion import RefundOutcome  # noqa: F401
from edition import Edition
from entitlements import resolve_entitlements
from models import AuditLog, Referral, ReferralReward, Subscription, TrialGrant
from stripe_client import StripeError
from tests.test_account_deletion import (  # noqa: F401 - fixtures
    IN_WINDOW,
    NOW as DELETE_NOW,
    RecordingIdentityAdmin,
    RefundStripe,
    _add_subscription,
    _delete_with_stripe,
)
from tests.test_billing_w6 import (  # noqa: F401 - fixtures
    RefundingStripe,
    _subscribed_refundable,
    _withdraw,
    config,
)
from tests.test_referral_credit import COUPON, CreditStripe, _apply, _earn, _paying, _rewards, credit_on  # noqa: F401
from tests.test_referrals import (  # noqa: F401 - fixtures
    NOW,
    _code,
    _count,
    _invite,
    _me_client,
    _person,
    _qualify,
    _register,
    on,
)

DAY = timedelta(days=1)


def _utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def _grant(db, referrer, name, *, now=NOW, ip=None):
    """A rewarded referral whose reward is a Pro grant (the referrer does not pay)."""
    referred, ws, referral = _invite(db, referrer, name, ip=ip, now=now)
    _qualify(db, referral)
    referrals.process_pending_rewards(db, now=now)
    reward = db.scalar(select(ReferralReward).where(ReferralReward.referral_id == referral.id))
    assert reward.reward_kind == "pro_grant"
    return referral, reward, ws


def _revoke(db, ws, *, now=NOW, reason="withdrawal"):
    result = referrals.revoke_for_referred_workspace(db, ws.id, reason=reason, now=now)
    db.flush()
    return result


# --- referrals that were never rewarded ----------------------------------------------


def test_a_pending_referral_is_revoked_and_can_never_qualify_or_earn(db_session, on):
    referrer = _person(db_session, "a")
    _, ws, referral = _invite(db_session, referrer, "friend")
    result = _revoke(db_session, ws)
    assert result is not None and result.outcome == "cancelled" and result.settlement_owed is False
    db_session.refresh(referral)
    assert (referral.status, referral.reason, referral.revoked_at is not None) == (
        "revoked", "withdrawal", True)
    # Paying again later (a new subscription) does not bring it back.
    assert not referrals.mark_qualified_if_paid(
        db_session, workspace_id=ws.id, subscription_status="active", now=NOW)
    assert referrals.process_pending_rewards(db_session, now=NOW)["rewarded"] == 0
    assert _count(db_session, ReferralReward) == 0


def test_a_qualified_referral_revoked_before_it_is_rewarded_is_never_rewarded(db_session, on):
    referrer = _person(db_session, "a")
    _, ws, referral = _invite(db_session, referrer, "friend")
    _qualify(db_session, referral)
    _revoke(db_session, ws)
    assert referrals.process_pending_rewards(db_session, now=NOW + DAY)["rewarded"] == 0
    assert _count(db_session, ReferralReward) == 0
    assert db_session.get(Referral, referral.id).status == "revoked"


def test_a_rejected_referral_has_nothing_to_revoke(db_session, on):
    referrer = _person(db_session, "ref", email="same.box@gmail.com")
    twin, ws = _person(db_session, "twin", email="samebox@gmail.com")
    code = _code(db_session, *referrer)
    assert _register(db_session, twin, ws, code).status == "rejected"
    assert _revoke(db_session, ws) is None


def test_revoking_again_changes_nothing(db_session, on):
    referrer = _person(db_session, "a")
    referral, reward, ws = _grant(db_session, referrer, "friend")
    first = _revoke(db_session, ws, now=NOW + 5 * DAY)
    snap = lambda: (  # noqa: E731
        reward.status, _utc(reward.grant_expires_at), _utc(reward.revoked_at), _utc(referral.revoked_at))
    snapshot = snap()
    assert first is not None
    for _ in range(3):
        assert _revoke(db_session, ws, now=NOW + 9 * DAY) is None
    db_session.refresh(reward)
    db_session.refresh(referral)
    assert snapshot == snap()


def test_unknown_workspaces_and_a_switched_off_program_do_nothing(db_session, on, monkeypatch):
    referrer = _person(db_session, "a")
    referral, reward, ws = _grant(db_session, referrer, "friend")
    assert referrals.revoke_for_referred_workspace(
        db_session, uuid4(), reason="withdrawal", now=NOW) is None
    monkeypatch.delenv("PORTFYL_REFERRALS_ENABLED")
    assert _revoke(db_session, ws) is None
    db_session.refresh(referral)
    assert referral.status == "rewarded" and reward.status == "granted"


# --- a Pro grant ------------------------------------------------------------------------


def test_a_running_pro_grant_ends_now_and_an_old_instance_sees_it_as_ended(db_session, on):
    referrer = _person(db_session, "a")
    referral, reward, ws = _grant(db_session, referrer, "friend")
    later = NOW + 10 * DAY
    assert resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=referrer[1].id, now=later).source == "referral"

    result = _revoke(db_session, ws, now=later)

    assert result.outcome == "cancelled" and result.settlement_owed is True
    db_session.refresh(reward)
    assert (reward.status, referral.status) == ("revoked", "revoked")
    assert _utc(reward.grant_expires_at) == later
    assert referrals.active_referral_grant(db_session, referrer[1].id, later) is None
    assert resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=referrer[1].id, now=later).source == "free"
    # What an instance that predates the revocation reads: `grant_expires_at > now`.
    old_query = select(ReferralReward).where(
        ReferralReward.workspace_id == referrer[1].id, ReferralReward.reward_kind == "pro_grant",
        ReferralReward.grant_expires_at > later,
    )
    assert db_session.scalar(old_query) is None


def test_stacked_grants_move_forward_so_no_days_are_added_or_lost(db_session, on):
    referrer = _person(db_session, "a")
    g1, g2, g3 = (_grant(db_session, referrer, f"f{i}", ip=f"203.0.113.{i}")[1] for i in (1, 2, 3))
    ends = [_utc(g.grant_expires_at) for g in (g1, g2, g3)]
    assert ends == [NOW + 30 * DAY, NOW + 60 * DAY, NOW + 90 * DAY]
    ws1 = db_session.scalar(select(Referral.referred_workspace_id).where(Referral.id == g1.referral_id))
    day10 = NOW + 10 * DAY

    _revoke_ws(db_session, ws1, day10)
    for g in (g1, g2, g3):
        db_session.refresh(g)

    # Day 0-10 were really given (grant 1 ran 10 days); grant 2 starts on day 10.
    assert _utc(g1.grant_expires_at) == day10
    assert _utc(g2.grant_expires_at) == day10 + 30 * DAY
    assert _utc(g3.grant_expires_at) == day10 + 60 * DAY
    for moment, expected in ((NOW + 69 * DAY, "referral"), (NOW + 71 * DAY, "free")):
        assert resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=referrer[1].id, now=moment).source == expected


def _revoke_ws(db, workspace_id, now):
    result = referrals.revoke_for_referred_workspace(db, workspace_id, reason="withdrawal", now=now)
    db.flush()
    return result


def test_a_grant_that_has_not_started_yet_is_dropped_and_the_next_one_takes_its_place(db_session, on):
    referrer = _person(db_session, "a")
    g1, g2, g3 = (_grant(db_session, referrer, f"f{i}", ip=f"203.0.113.{i}")[1] for i in (1, 2, 3))
    ws2 = db_session.scalar(select(Referral.referred_workspace_id).where(Referral.id == g2.referral_id))
    _revoke_ws(db_session, ws2, NOW + 5 * DAY)
    for g in (g1, g2, g3):
        db_session.refresh(g)
    assert _utc(g1.grant_expires_at) == NOW + 30 * DAY  # running, untouched
    assert (g2.status, _utc(g2.grant_expires_at)) == ("revoked", NOW + 5 * DAY)
    assert _utc(g3.grant_expires_at) == NOW + 60 * DAY  # starts when grant 1 ends


def test_the_last_grant_revoked_moves_nothing(db_session, on):
    referrer = _person(db_session, "a")
    g1, g2 = (_grant(db_session, referrer, f"f{i}", ip=f"203.0.113.{i}")[1] for i in (1, 2))
    ws2 = db_session.scalar(select(Referral.referred_workspace_id).where(Referral.id == g2.referral_id))
    _revoke_ws(db_session, ws2, NOW + 3 * DAY)
    db_session.refresh(g1)
    assert _utc(g1.grant_expires_at) == NOW + 30 * DAY


def test_a_grant_that_followed_a_gap_is_not_pulled_over_it(db_session, on):
    referrer = _person(db_session, "a")
    _, g1, ws1 = _grant(db_session, referrer, "f1", ip="203.0.113.1")
    _, g2, _ = _grant(db_session, referrer, "f2", now=NOW + 40 * DAY, ip="203.0.113.2")
    assert _utc(g2.grant_expires_at) == NOW + 70 * DAY  # started on day 40, after a gap
    _revoke_ws(db_session, ws1.id, NOW + 10 * DAY)
    db_session.refresh(g2)
    assert _utc(g2.grant_expires_at) == NOW + 70 * DAY


def test_a_grant_already_used_up_is_kept_and_nothing_is_taken_back(db_session, on):
    referrer = _person(db_session, "a")
    referral, reward, ws = _grant(db_session, referrer, "friend")
    end = _utc(reward.grant_expires_at)
    result = _revoke_ws(db_session, ws.id, NOW + 45 * DAY)
    db_session.refresh(reward)
    assert result.outcome == "too_late"
    assert (reward.status, referral.status) == ("revoked_late", "revoked")
    assert _utc(reward.grant_expires_at) == end


def test_a_running_trial_does_not_change_how_a_revoked_grant_is_cancelled(db_session, on):
    referrer = _person(db_session, "a")
    db_session.add(TrialGrant(workspace_id=referrer[1].id, started_at=NOW - 6 * DAY, ends_at=NOW + 4 * DAY))
    db_session.flush()
    _, reward, ws = _grant(db_session, referrer, "friend")
    assert _utc(reward.grant_expires_at) == NOW + 34 * DAY
    _revoke_ws(db_session, ws.id, NOW + DAY)  # not started: the trial still runs
    db_session.refresh(reward)
    assert reward.status == "revoked" and _utc(reward.grant_expires_at) == NOW + DAY
    assert resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=referrer[1].id, now=NOW + 2 * DAY).source == "trial"


# --- the Stripe credit ------------------------------------------------------------------


def test_an_earned_credit_is_cancelled_and_never_applied(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    reward = _earn(db_session, referrer, "friend")
    ws = db_session.scalar(select(Referral.referred_workspace_id).where(Referral.id == reward.referral_id))
    result = _revoke_ws(db_session, ws, NOW + DAY)
    assert result.outcome == "cancelled"
    db_session.commit()
    assert _apply(db_session, stripe, now=NOW + 2 * DAY)["credit_applied"] == 0
    assert stripe.writes == [] and db_session.get(ReferralReward, reward.id).status == "revoked"
    assert referral_credit.settle_revocations(db_session, stripe, now=NOW + 2 * DAY)["settled"] == 1
    assert stripe.writes == []  # nothing was on Stripe


def _applied(db, stripe, *, discounts=()):
    referrer = _person(db, "payer")
    sid = _paying(db, referrer[1], stripe, discounts=list(discounts))
    reward = _earn(db, referrer, "friend")
    _apply(db, stripe)
    db.refresh(reward)
    assert reward.status == "applied"
    ws = db.scalar(select(Referral.referred_workspace_id).where(Referral.id == reward.referral_id))
    return referrer, sid, reward, ws


def test_an_applied_credit_is_taken_off_and_only_ours(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer, sid, reward, ws = _applied(db_session, stripe, discounts=[{"id": "di_old", "coupon": "other"}])
    assert sorted(stripe.discounts(sid)) == ["di_1", "di_old"]

    result = _revoke_ws(db_session, ws, NOW + DAY)
    assert result.outcome == "cancelled" and result.settlement_owed
    db_session.commit()
    assert referral_credit.settle_revocations(db_session, stripe, now=NOW + DAY)["settled"] == 1

    assert stripe.discounts(sid) == ["di_old"]
    assert stripe.writes[-1]["keep"] == ["di_old"] and stripe.writes[-1]["add"] is None
    db_session.refresh(reward)
    assert reward.status == "revoked" and reward.revocation_settled_at is not None
    event = db_session.scalar(select(AuditLog).where(AuditLog.action == "referral.revoked"))
    assert event.workspace_id == referrer[1].id
    assert event.event_metadata == {"outcome": "cancelled", "reward_kind": "stripe_credit", "reason": "withdrawal"}


def test_a_stripe_failure_leaves_the_removal_owed_and_the_retry_finishes_it(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer, sid, reward, ws = _applied(db_session, stripe)
    _revoke_ws(db_session, ws, NOW + DAY)
    db_session.commit()
    stripe.fail_writes = StripeError("down", status=503, transient=True)

    summary = referral_credit.settle_revocations(db_session, stripe, now=NOW + DAY)
    assert summary["settled"] == 0 and summary["settle_errors"] == 1
    db_session.refresh(reward)
    assert reward.revocation_settled_at is None and stripe.discounts(sid) == ["di_1"]
    # While the removal is owed no further credit goes onto this subscription.
    _earn(db_session, referrer, "second", ip="203.0.113.50")
    assert _apply(db_session, stripe, now=NOW + DAY)["credit_applied"] == 0

    stripe.fail_writes = None
    assert referral_credit.settle_revocations(db_session, stripe, now=NOW + 2 * DAY)["settled"] == 1
    assert stripe.discounts(sid) == []
    assert _apply(db_session, stripe, now=NOW + 2 * DAY)["credit_applied"] == 1  # the queue moves on


def test_with_no_stripe_client_the_removal_waits(db_session, credit_on):
    stripe = CreditStripe(db_session)
    _, sid, reward, ws = _applied(db_session, stripe)
    _revoke_ws(db_session, ws, NOW + DAY)
    db_session.commit()
    assert referral_credit.settle_revocations(db_session, None, now=NOW + DAY)["settle_deferred"] == 1
    db_session.refresh(reward)
    assert reward.revocation_settled_at is None and stripe.discounts(sid) == ["di_1"]


def test_a_consumed_credit_is_kept_never_charged_back(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer, sid, reward, ws = _applied(db_session, stripe)
    stripe.consume(sid, reward.stripe_discount_id)
    referral_credit.sync_applied_credits(db_session, stripe, now=NOW + 30 * DAY)
    assert db_session.get(ReferralReward, reward.id).status == "consumed"
    writes = len(stripe.writes)

    result = _revoke_ws(db_session, ws, NOW + 31 * DAY)
    db_session.commit()
    referral_credit.settle_revocations(db_session, stripe, now=NOW + 31 * DAY)

    assert result.outcome == "too_late"
    db_session.refresh(reward)
    assert reward.status == "revoked_late" and reward.revocation_settled_at is not None
    assert len(stripe.writes) == writes  # no Stripe change, nothing charged retroactively
    event = db_session.scalar(select(AuditLog).where(AuditLog.action == "referral.revoked"))
    assert event.event_metadata["outcome"] == "too_late"


def test_a_discount_used_between_the_revocation_and_the_settlement_is_kept(db_session, credit_on):
    stripe = CreditStripe(db_session)
    _, sid, reward, ws = _applied(db_session, stripe)
    _revoke_ws(db_session, ws, NOW + DAY)
    db_session.commit()
    stripe.consume(sid, reward.stripe_discount_id)  # the renewal invoice came first
    writes = len(stripe.writes)
    referral_credit.settle_revocations(db_session, stripe, now=NOW + DAY)
    db_session.refresh(reward)
    assert reward.status == "revoked_late" and len(stripe.writes) == writes


def test_a_revocation_during_the_stripe_call_still_removes_the_discount(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    sid = _paying(db_session, referrer[1], stripe)
    reward = _earn(db_session, referrer, "friend")
    ws = db_session.scalar(select(Referral.referred_workspace_id).where(Referral.id == reward.referral_id))

    def withdrawal_arrives():
        stripe.on_write = None
        _revoke_ws(db_session, ws, NOW + DAY)
        db_session.commit()

    stripe.on_write = withdrawal_arrives
    # The fake checks "no open transaction" before the hook, the hook opens its own.
    assert _apply(db_session, stripe)["credit_applied"] == 0
    db_session.refresh(reward)
    assert reward.status == "revoked" and reward.stripe_discount_id == "di_1"
    assert reward.revocation_settled_at is None  # reopened: the discount must come off
    referral_credit.settle_revocations(db_session, stripe, now=NOW + DAY)
    assert stripe.discounts(sid) == []


def test_after_an_unfinished_removal_the_old_discount_is_found_by_its_coupon(db_session, credit_on):
    stripe = CreditStripe(db_session)
    _, sid, reward, ws = _applied(db_session, stripe)
    reward.stripe_discount_id = None  # the id was never saved
    _revoke_ws(db_session, ws, NOW + DAY)
    db_session.commit()
    referral_credit.settle_revocations(db_session, stripe, now=NOW + DAY)
    assert stripe.discounts(sid) == []


# --- fairness: slots, counts, re-subscribing -------------------------------------------------


def test_a_revoked_reward_still_uses_up_its_slot_of_the_yearly_cap(db_session, on):
    referrer = _person(db_session, "a")
    workspaces = []
    for i in range(referrals.MAX_REWARDS_PER_YEAR):
        _, _, ws = _grant(db_session, referrer, f"f{i}", ip=f"198.51.100.{i + 1}")
        workspaces.append(ws)
    _revoke_ws(db_session, workspaces[0].id, NOW + DAY)  # one of the twelve got the money back
    _, _, referral = _invite(db_session, referrer, "thirteenth", ip="198.51.100.99")
    _qualify(db_session, referral)
    assert referrals.process_pending_rewards(db_session, now=NOW + 2 * DAY) == {
        "rewarded": 0, "capped": 1, "errors": 0}


def test_a_referral_revoked_before_any_reward_does_not_use_a_slot(db_session, on):
    referrer = _person(db_session, "a")
    for i in range(referrals.MAX_REWARDS_PER_YEAR - 1):
        _grant(db_session, referrer, f"f{i}", ip=f"198.51.100.{i + 1}")
    _, ws, referral = _invite(db_session, referrer, "never-rewarded", ip="198.51.100.90")
    _qualify(db_session, referral)
    _revoke_ws(db_session, ws.id, NOW)
    _, ws2, referral2 = _invite(db_session, referrer, "twelfth", ip="198.51.100.91")
    _qualify(db_session, referral2)
    assert referrals.process_pending_rewards(db_session, now=NOW + DAY)["rewarded"] == 1


def test_the_referrer_sees_truthful_counts_after_a_revocation_and_never_who(db_session, on):
    referrer = _person(db_session, "referrer", email="ref.erer@gmail.com")
    client = _me_client(db_session, *referrer)
    code = client.get("/api/referrals/me").json()["code"]
    friend, fws = _person(db_session, "friend")
    other, ows = _person(db_session, "other")
    for person, ws in ((friend, fws), (other, ows)):
        _register(db_session, person, ws, code)
        referral = db_session.scalar(select(Referral).where(Referral.referred_user_id == person.id))
        _qualify(db_session, referral)
    referrals.process_pending_rewards(db_session, now=NOW)
    assert client.get("/api/referrals/me").json()["counts"] == {"joined": 2, "qualified": 2, "rewarded": 2}

    _revoke_ws(db_session, fws.id, NOW + DAY)

    payload = client.get("/api/referrals/me").json()
    # Both still joined; only one reward is left. Counts say nothing about who.
    assert payload["counts"] == {"joined": 2, "qualified": 1, "rewarded": 1}
    assert payload["pending_rewards"] == 0
    assert set(payload) == {"enabled", "code", "link", "counts", "pending_rewards", "limit_per_year"}
    text = str(payload).lower()
    for secret in ("friend", "other", "revok", "withdraw", "refund", str(friend.id)):
        assert secret not in text


def test_a_revoked_earned_credit_is_not_a_waiting_reward(db_session, credit_on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    _paying(db_session, referrer[1], stripe)
    reward = _earn(db_session, referrer, "friend")
    assert referrals.pending_reward_count(db_session, referrer[0].id) == 1
    ws = db_session.scalar(select(Referral.referred_workspace_id).where(Referral.id == reward.referral_id))
    _revoke_ws(db_session, ws, NOW + DAY)
    assert referrals.pending_reward_count(db_session, referrer[0].id) == 0


def test_a_failing_revocation_never_raises_and_leaves_the_transaction_usable(db_session, on, monkeypatch):
    referrer = _person(db_session, "a")
    referral, reward, ws = _grant(db_session, referrer, "friend")

    def boom(*args, **kwargs):
        raise RuntimeError("database hiccup")

    monkeypatch.setattr(referrals, "_lock_chain", boom)
    assert _revoke_ws(db_session, ws.id, NOW + DAY) is None
    monkeypatch.undo()
    db_session.refresh(referral)
    assert referral.status == "rewarded" and reward.status == "granted"


def test_the_audit_event_names_the_referral_only_and_lives_in_the_referrers_workspace(db_session, on):
    referrer = _person(db_session, "a")
    referral, reward, ws = _grant(db_session, referrer, "friend")
    invited_user = db_session.scalar(select(Referral.referred_user_id).where(Referral.id == referral.id))
    _revoke_ws(db_session, ws.id, NOW + DAY)
    db_session.commit()
    assert referral_credit.settle_revocations(db_session, None, now=NOW + DAY)["settled"] == 1
    assert referral_credit.settle_revocations(db_session, None, now=NOW + DAY)["settled"] == 0  # once
    event = db_session.scalar(select(AuditLog).where(AuditLog.action == "referral.revoked"))
    assert event.workspace_id == referrer[1].id and event.actor_user_id == referrer[0].id
    assert event.target_id == str(referral.public_id)
    assert event.event_metadata == {"outcome": "cancelled", "reward_kind": "pro_grant", "reason": "withdrawal"}
    assert str(invited_user) not in str(event.event_metadata) and "example.com" not in str(event.event_metadata)


# --- the withdrawal endpoint ---------------------------------------------------------------


def _invitee_pays(db, request_context, referrer):
    """The signed-in test user is the invitee of `referrer`; their first payment
    qualifies and rewards the referral."""
    code = _code(db, *referrer)
    referral = _register(db, request_context.user, request_context.workspace, code)
    assert referral.status == "pending"
    return referral


def test_withdrawing_cancels_the_referrers_reward(db_session, request_context, config, on, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    referrer = _person(db_session, "referrer")
    referral = _invitee_pays(db_session, request_context, referrer)
    stripe = _subscribed_refundable(db_session, request_context, config)
    assert db_session.get(Referral, referral.id).status == "qualified"
    referrals.process_pending_rewards(db_session, now=datetime.now(timezone.utc))
    assert referrals.active_referral_grant(db_session, referrer[1].id, datetime.now(timezone.utc)) is not None

    result = _withdraw(db_session, request_context, config, stripe)

    assert result["withdrawal"]["refunded"] is True  # the invitee's refund is untouched
    db_session.refresh(referral)
    assert (referral.status, referral.reason) == ("revoked", "withdrawal")
    assert referrals.active_referral_grant(db_session, referrer[1].id, datetime.now(timezone.utc)) is None
    # Settled right away, in the referrer's workspace.
    event = db_session.scalar(select(AuditLog).where(AuditLog.action == "referral.revoked"))
    assert event is not None and event.workspace_id == referrer[1].id


def test_withdrawing_before_the_reward_pass_ran_means_no_reward_ever(db_session, request_context, config, on, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    referrer = _person(db_session, "referrer")
    referral = _invitee_pays(db_session, request_context, referrer)
    stripe = _subscribed_refundable(db_session, request_context, config)

    _withdraw(db_session, request_context, config, stripe)  # the webhook's reward pass is late

    assert referrals.process_pending_rewards(db_session, now=datetime.now(timezone.utc))["rewarded"] == 0
    assert db_session.get(Referral, referral.id).status == "revoked"
    assert _count(db_session, ReferralReward) == 0


def test_a_withdrawal_that_refunded_nothing_keeps_the_reward(db_session, request_context, config, on, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    referrer = _person(db_session, "referrer")
    referral = _invitee_pays(db_session, request_context, referrer)
    stripe = _subscribed_refundable(db_session, request_context, config)
    stripe.payments = []  # nothing was paid (a free period): nothing came back
    referrals.process_pending_rewards(db_session, now=datetime.now(timezone.utc))

    result = _withdraw(db_session, request_context, config, stripe)

    assert result["withdrawal"]["refunded"] is False
    assert db_session.get(Referral, referral.id).status == "rewarded"


def test_a_stripe_failure_while_taking_the_discount_off_never_fails_the_withdrawal(
    db_session, request_context, config, credit_on, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    credit = CreditStripe(db_session)
    referrer = _person(db_session, "payer")
    sid = _paying(db_session, referrer[1], credit)
    referral = _invitee_pays(db_session, request_context, referrer)
    base = _subscribed_refundable(db_session, request_context, config)
    referrals.process_pending_rewards(db_session, now=datetime.now(timezone.utc))
    reward = db_session.scalar(select(ReferralReward))
    assert reward.status == "earned"
    _apply(db_session, credit, now=datetime.now(timezone.utc))
    assert db_session.get(ReferralReward, reward.id).status == "applied"
    credit.fail_writes = StripeError("down", status=503, transient=True)
    credit.fail_reads = None

    class Both(RefundingStripe):
        list_subscription_discounts = lambda self, s: credit.list_subscription_discounts(s)  # noqa: E731
        set_subscription_discounts = lambda self, s, **kw: credit.set_subscription_discounts(s, **kw)  # noqa: E731
        list_subscription_invoices = lambda self, s, **kw: credit.list_subscription_invoices(s, **kw)  # noqa: E731

    result = _withdraw(db_session, request_context, config, Both(subscriptions=base.subscriptions))

    assert result["withdrawal"]["refunded"] is True
    db_session.refresh(reward)
    assert (reward.status, reward.revocation_settled_at) == ("revoked", None)  # owed, retried daily
    assert credit.discounts(sid) == ["di_1"]
    credit.fail_writes = None
    assert referral_credit.settle_revocations(db_session, credit)["settled"] == 1
    assert credit.discounts(sid) == []


def test_resubscribing_after_a_withdrawal_earns_nothing(db_session, request_context, config, on, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    referrer = _person(db_session, "referrer")
    referral = _invitee_pays(db_session, request_context, referrer)
    stripe = _subscribed_refundable(db_session, request_context, config)
    _withdraw(db_session, request_context, config, stripe)

    assert not referrals.mark_qualified_if_paid(
        db_session, workspace_id=request_context.workspace.id, subscription_status="active")
    assert referrals.process_pending_rewards(db_session, now=datetime.now(timezone.utc))["rewarded"] == 0
    assert db_session.get(Referral, referral.id).status == "revoked"


# --- deleting the account inside the window --------------------------------------------------


def _delete_setup(db, request_context, referrer, *, created_at):
    code = _code(db, *referrer, now=DELETE_NOW)
    referral = _register(db, request_context.user, request_context.workspace, code, now=DELETE_NOW)
    _add_subscription(db, request_context, stripe_subscription_id="sub_w", created_at=created_at)
    assert referrals.mark_qualified_if_paid(
        db, workspace_id=request_context.workspace.id, subscription_status="active", now=DELETE_NOW)
    referrals.process_pending_rewards(db, now=DELETE_NOW)
    assert db.get(Referral, referral.id).status == "rewarded"
    return referral


def test_deleting_the_account_inside_the_window_cancels_the_reward_before_the_erasure(
    db_session, request_context, on,
):
    referrer = _person(db_session, "referrer")
    referral = _delete_setup(db_session, request_context, referrer, created_at=IN_WINDOW)

    result = _delete_with_stripe(db_session, request_context, RefundStripe(), cancel=True)
    db_session.commit()

    assert result.refund.refunded is True
    db_session.refresh(referral)
    assert (referral.status, referral.reason) == ("revoked", "account_deleted")
    reward = db_session.scalar(select(ReferralReward))
    assert reward.status == "revoked" and _utc(reward.grant_expires_at) <= DELETE_NOW
    assert referrals.active_referral_grant(db_session, referrer[1].id, DELETE_NOW) is None


def test_deleting_the_account_after_the_window_without_a_refund_leaves_the_reward(
    db_session, request_context, on,
):
    referrer = _person(db_session, "referrer")
    referral = _delete_setup(db_session, request_context, referrer, created_at=DELETE_NOW - 30 * DAY)

    result = _delete_with_stripe(db_session, request_context, RefundStripe(), cancel=True)
    db_session.commit()

    assert result.refund.refunded is False
    reward = db_session.scalar(select(ReferralReward))
    assert db_session.get(Referral, referral.id).status == "rewarded" and reward.status == "granted"
    assert referrals.active_referral_grant(db_session, referrer[1].id, DELETE_NOW) is not None


def test_a_deletion_retry_after_the_refund_still_cancels_the_reward(db_session, request_context, on, monkeypatch):
    """The first attempt refunded, then the erasure failed and the revocation
    went with the rolled-back transaction (simulated: the first call does
    nothing, SQLite's savepoints cannot be rolled back like PostgreSQL's); the
    retry finds the refund trace and revokes."""
    referrer = _person(db_session, "referrer")
    referral = _delete_setup(db_session, request_context, referrer, created_at=IN_WINDOW)
    db_session.commit()

    class FailOnce(RecordingIdentityAdmin):
        calls = 0

        def delete_user(self, uid):
            FailOnce.calls += 1
            if FailOnce.calls == 1:
                raise RuntimeError("identity provider down")
            return super().delete_user(uid)

    real = referrals.revoke_for_referred_workspace
    seen = []

    def revoke_but_lose_the_first(*args, **kwargs):
        seen.append(1)
        return None if len(seen) == 1 else real(*args, **kwargs)

    monkeypatch.setattr(referrals, "revoke_for_referred_workspace", revoke_but_lose_the_first)
    stripe = RefundStripe()
    with pytest.raises(RuntimeError):
        _delete_with_stripe(db_session, request_context, stripe, cancel=True, admin=FailOnce())
    db_session.rollback()
    assert db_session.get(Referral, referral.id).status == "rewarded"

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True, admin=FailOnce())
    db_session.commit()
    assert result.refund.refunded is True and len(seen) == 2
    assert db_session.get(Referral, referral.id).status == "revoked"


# --- a refund made in Stripe -----------------------------------------------------------------


def _qualified_invitee(db, referrer, stripe, *, now=NOW):
    _, ws, referral = _invite(db, referrer, "friend", now=now)
    _qualify(db, referral)
    sid = _paying(db, ws, stripe, sid="sub_invitee")
    stripe.payments[sid] = [{"kind": "payment_intent", "id": "pi_9", "amount_cents": 599, "currency": "eur"}]
    referrals.process_pending_rewards(db, now=now)
    return referral, ws


def test_a_full_refund_made_in_stripe_cancels_the_reward(db_session, on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "a")
    referral, _ = _qualified_invitee(db_session, referrer, stripe)
    stripe.refunds["pi_9"] = [{"amount": 599, "status": "succeeded"}]

    summary = referral_credit.detect_refunded_invitees(db_session, stripe, now=NOW + DAY)

    assert summary["refund_revoked"] == 1
    db_session.refresh(referral)
    assert (referral.status, referral.reason) == ("revoked", "refunded")
    assert referrals.active_referral_grant(db_session, referrer[1].id, NOW + DAY) is None
    assert referral_credit.detect_refunded_invitees(db_session, stripe, now=NOW + DAY)["refund_revoked"] == 0


@pytest.mark.parametrize("refunds", [
    [],  # nothing refunded
    [{"amount": 300, "status": "succeeded"}],  # only a part
    [{"amount": 599, "status": "failed"}],  # the refund did not go through
])
def test_a_partial_or_failed_or_missing_refund_keeps_the_reward(db_session, on, refunds):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "a")
    referral, _ = _qualified_invitee(db_session, referrer, stripe)
    stripe.refunds["pi_9"] = refunds
    assert referral_credit.detect_refunded_invitees(db_session, stripe, now=NOW + DAY)["refund_revoked"] == 0
    assert db_session.get(Referral, referral.id).status == "rewarded"


def test_nothing_paid_is_not_a_refund_and_old_referrals_are_not_checked(db_session, on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "a")
    referral, _ = _qualified_invitee(db_session, referrer, stripe)
    stripe.refunds["pi_9"] = [{"amount": 599, "status": "succeeded"}]
    stripe.payments["sub_invitee"] = []
    assert referral_credit.detect_refunded_invitees(db_session, stripe, now=NOW + DAY)["refund_revoked"] == 0
    stripe.payments["sub_invitee"] = [{"kind": "payment_intent", "id": "pi_9", "amount_cents": 599}]
    calls = stripe.reads
    assert referral_credit.detect_refunded_invitees(db_session, stripe, now=NOW + 40 * DAY)["refund_checked"] == 0
    assert stripe.reads == calls  # outside the watch period nothing is even asked
    assert db_session.get(Referral, referral.id).status == "rewarded"


def test_a_stripe_outage_while_checking_refunds_is_harmless(db_session, on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "a")
    referral, _ = _qualified_invitee(db_session, referrer, stripe)
    stripe.fail_reads = StripeError("down", status=503, transient=True)
    summary = referral_credit.detect_refunded_invitees(db_session, stripe, now=NOW + DAY)
    assert summary["refund_errors"] == 0 or summary["refund_revoked"] == 0
    assert db_session.get(Referral, referral.id).status == "rewarded"


def test_the_daily_run_catches_a_refund_made_in_stripe(db_session, on):
    stripe = CreditStripe(db_session)
    referrer = _person(db_session, "a")
    referral, _ = _qualified_invitee(db_session, referrer, stripe)
    stripe.refunds["pi_9"] = [{"amount": 599, "status": "succeeded"}]
    summary = referrals.run_maintenance(db_session, now=NOW + DAY, client=stripe)
    assert summary["refund_revoked"] == 1 and summary["settled"] == 1
    assert db_session.get(Referral, referral.id).status == "revoked"
