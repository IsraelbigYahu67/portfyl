"""The Stripe side of the referral program: the free-invoice credit and what
undoes it (see `referrals.py` for the rules and the status life cycle).

Everything here is plain synchronous code and follows four rules:

* **Stripe is never called inside a transaction that holds locks.** Each step
  reads what it needs, commits (which also ends the RLS scope), calls Stripe,
  then opens a new transaction, takes the referrer's chain locks again, re-reads
  the reward and only then writes. A reward that changed meanwhile (typically:
  revoked) is handled, not overwritten.
* **A Stripe failure never breaks the caller.** A `StripeError` leaves the
  reward where it was; the daily maintenance (`run_credit_maintenance`, driven
  by the billing reconcile job) tries again. The after-commit hooks used by the
  webhook, the withdrawal and the deletion swallow every exception.
* **Never give more than promised.** At most one credit sits on a subscription
  at a time (`earned` waits). A credit is `consumed` only when a Stripe invoice
  shows the discount; a discount that vanished with no such invoice stays
  `applied` and is logged, it is never applied a second time.
* **Never charge a referrer retroactively.** A discount that an invoice already
  used is kept when its referral is revoked (`revoked_late`).

The coupon (100 % off, duration once) is created once by the owner in Stripe;
its id is `PORTFYL_REFERRAL_COUPON_ID`. The discount goes on through
`Subscription` update `discounts` (existing discounts are kept), with the
idempotency key `referral-credit-<reward id>-<attempt>`.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Mapping
from uuid import UUID

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

import referrals
from audit import record_audit_event
from models import Referral, ReferralReward, Subscription
from stripe_client import StripeError

logger = logging.getLogger(__name__)

# The withdrawal window is 14 days; a full refund made by hand in Stripe is
# looked for a little longer than that.
REFUND_WATCH = timedelta(days=16)
_UNPAID_STATUSES = ("incomplete", "incomplete_expired")
_REFUND_COUNTS = ("succeeded", "pending")


def _scope(db: Session, workspace_id: UUID) -> None:
    from billing_sync import scope_to_workspace

    scope_to_workspace(db, workspace_id)


def _missing(exc: StripeError) -> bool:
    return exc.status == 404 or exc.code == "resource_missing"


def _audit(db: Session, referral: Referral, workspace_id: UUID, action: str, metadata: dict) -> None:
    _scope(db, workspace_id)
    record_audit_event(
        db,
        actor_user_id=referral.referrer_user_id,
        workspace_id=workspace_id,
        action=action,
        target_type="referral",
        target_id=str(referral.public_id),
        metadata=metadata,
    )


# --- applying the credit ---------------------------------------------------


def _next_credit_per_workspace(db: Session, limit: int) -> list[UUID]:
    """The oldest `earned` credit of every referrer workspace that has no credit
    on its subscription right now (`applied`, or a revoked one whose discount
    has not been taken off yet): one free invoice at a time."""
    rows = db.execute(
        select(ReferralReward.id, ReferralReward.workspace_id)
        .where(
            ReferralReward.reward_kind == referrals.STRIPE_CREDIT,
            ReferralReward.status == referrals.EARNED,
        )
        .order_by(ReferralReward.earned_at, ReferralReward.id)
    ).all()
    busy = set(db.scalars(
        select(ReferralReward.workspace_id).where(
            ReferralReward.reward_kind == referrals.STRIPE_CREDIT,
            or_(
                ReferralReward.status == referrals.APPLIED,
                and_(
                    ReferralReward.status == referrals.REVOKED,
                    ReferralReward.revocation_settled_at.is_(None),
                    ReferralReward.stripe_subscription_id.is_not(None),
                ),
            ),
        )
    ))
    picked: list[UUID] = []
    seen: set[UUID] = set()
    for reward_id, workspace_id in rows:
        if workspace_id in busy or workspace_id in seen:
            continue
        seen.add(workspace_id)
        picked.append(reward_id)
        if len(picked) >= limit:
            break
    db.commit()
    return picked


def _apply_one(db: Session, client: Any, reward_id: UUID, coupon: str, now: datetime) -> str:
    from billing_sync import _value, fetch_subscription_state, live_subscription

    reward = db.get(ReferralReward, reward_id)
    if (
        reward is None
        or reward.reward_kind != referrals.STRIPE_CREDIT
        or reward.status != referrals.EARNED
    ):
        db.commit()
        return "skipped"
    workspace_id = reward.workspace_id
    attempts = reward.apply_attempts or 0
    _scope(db, workspace_id)
    subscription = live_subscription(db, workspace_id)
    if (
        subscription is None
        or subscription.status != "active"
        or subscription.cancel_at_period_end
    ):
        db.commit()
        return "deferred"  # no live paying subscription: wait, or convert when it ended
    subscription_id = subscription.stripe_subscription_id
    db.commit()  # nothing is held across the Stripe calls below

    try:
        remote, schedule = fetch_subscription_state(client, subscription_id)
        if (
            _value(remote, "status") != "active"
            or _value(remote, "cancel_at_period_end")
            or _value(remote, "cancel_at")
            or schedule is not None
        ):
            # A booked plan change would replace the discount at its phase
            # change; a cancelling subscription has no next invoice to make free.
            return "deferred"
        discounts = client.list_subscription_discounts(subscription_id)
        ours = next((d for d in discounts if d.get("coupon") == coupon), None)
        if ours is None:
            known = {d["id"] for d in discounts}
            after = client.set_subscription_discounts(
                subscription_id,
                keep_discount_ids=[d["id"] for d in discounts],
                add_coupon_id=coupon,
                idempotency_key=f"referral-credit-{reward_id}-{attempts}",
            )
            ours = next(
                (d for d in after if d.get("coupon") == coupon and d["id"] not in known), None
            )
            if ours is None:
                # Stripe accepted it but did not echo the discount: the next run
                # finds the coupon on the subscription and adopts it.
                logger.error("referral_credit_not_echoed")
                return "error"
    except StripeError as exc:
        logger.warning(
            "referral_credit_apply_failed status=%s code=%s", exc.status, exc.code
        )
        if exc.code == "idempotency_error":
            fresh = db.get(ReferralReward, reward_id)
            if fresh is not None and fresh.status == referrals.EARNED:
                fresh.apply_attempts = (fresh.apply_attempts or 0) + 1
        return "error"

    referral = referrals._lock_chain(db, reward.referral_id)
    current = referrals._locked_reward(db, reward.referral_id) if referral is not None else None
    if referral is None or current is None:
        return "skipped"
    if current.status == referrals.EARNED:
        current.status = referrals.APPLIED
        current.applied_at = now
        current.stripe_subscription_id = subscription_id
        current.stripe_discount_id = ours["id"]
        db.flush()
        _audit(db, referral, workspace_id, "referral.credit_applied", {"reward_kind": referrals.STRIPE_CREDIT})
        return "applied"
    if current.status in (referrals.REVOKED, referrals.REVOKED_LATE):
        # Revoked while Stripe was being called: the discount is on the
        # subscription, so let the settlement take it off again.
        current.stripe_subscription_id = subscription_id
        current.stripe_discount_id = ours["id"]
        current.revocation_settled_at = None
        db.flush()
        return "revoked_meanwhile"
    return "skipped"


def apply_stripe_credits(
    db: Session,
    client: Any,
    *,
    now: datetime | None = None,
    env: Mapping[str, str] | None = None,
    limit: int = referrals.BATCH,
) -> dict[str, int]:
    """Put the next free invoice on every referrer who has an `earned` credit
    and no credit on their subscription yet. Needs the program, the switch and
    the coupon id; otherwise it does nothing and the credit stays `earned`. Own
    transaction per reward. Changes the session's RLS scope."""
    env = os.environ if env is None else env
    summary = {"credit_applied": 0, "credit_deferred": 0, "credit_errors": 0}
    coupon = referrals.referral_coupon_id(env)
    if client is None or coupon is None or not referrals.referrals_enabled(env) \
            or not referrals.stripe_credit_enabled(env):
        return summary
    now = now or datetime.now(timezone.utc)
    for reward_id in _next_credit_per_workspace(db, limit):
        try:
            result = _apply_one(db, client, reward_id, coupon, now)
            db.commit()
        except Exception as exc:
            db.rollback()
            summary["credit_errors"] += 1
            logger.warning("referral_credit_failed error=%s", type(exc).__name__)
            continue
        if result == "applied":
            summary["credit_applied"] += 1
        elif result == "deferred":
            summary["credit_deferred"] += 1
        elif result == "error":
            summary["credit_errors"] += 1
    return summary


# --- consumption -----------------------------------------------------------


def _sync_one(db: Session, client: Any, reward_id: UUID, coupon: str | None, now: datetime) -> str:
    from billing_sync import live_subscription

    reward = db.get(ReferralReward, reward_id)
    if reward is None or reward.status != referrals.APPLIED:
        db.commit()
        return "skipped"
    subscription_id = reward.stripe_subscription_id
    discount_id = reward.stripe_discount_id
    db.commit()

    present = False
    evidence = False
    try:
        try:
            discounts = client.list_subscription_discounts(subscription_id)
        except StripeError as exc:
            if not _missing(exc):
                raise
            discounts = []
        present = any(
            d["id"] == discount_id or (coupon and d.get("coupon") == coupon) for d in discounts
        )
        if not present and discount_id:
            try:
                invoices = client.list_subscription_invoices(subscription_id)
            except StripeError as exc:
                if not _missing(exc):
                    raise
                invoices = []
            evidence = any(discount_id in invoice["discount_ids"] for invoice in invoices)
    except StripeError as exc:
        logger.warning("referral_credit_sync_failed status=%s code=%s", exc.status, exc.code)
        return "error"

    referral = referrals._lock_chain(db, reward.referral_id)
    current = referrals._locked_reward(db, reward.referral_id) if referral is not None else None
    if referral is None or current is None or current.status != referrals.APPLIED:
        return "skipped"  # revoked (or gone) meanwhile
    workspace_id = current.workspace_id
    if evidence and not present:
        current.status = referrals.CONSUMED
        current.consumed_at = now
        db.flush()
        _audit(db, referral, workspace_id, "referral.credit_consumed", {"reward_kind": referrals.STRIPE_CREDIT})
        return "consumed"
    _scope(db, workspace_id)
    if live_subscription(db, workspace_id) is None:
        # The subscription ended without the discount being used.
        db.flush()
        return "converted" if referrals.convert_credit_to_grant(db, current.id, now) else "skipped"
    if present:
        return "pending"
    logger.error("referral_credit_unconfirmed")  # gone, and no invoice shows it
    return "unconfirmed"


def sync_applied_credits(
    db: Session,
    client: Any,
    *,
    now: datetime | None = None,
    env: Mapping[str, str] | None = None,
    limit: int = referrals.BATCH,
) -> dict[str, int]:
    """Move `applied` credits on: `consumed` when a Stripe invoice shows the
    discount, a normal Pro grant when the referrer's subscription ended first.
    Time alone never decides. Own transaction per reward."""
    env = os.environ if env is None else env
    summary = {"credit_consumed": 0, "credit_converted": 0, "credit_unconfirmed": 0, "sync_errors": 0}
    if client is None or not referrals.referrals_enabled(env):
        return summary
    now = now or datetime.now(timezone.utc)
    coupon = referrals.referral_coupon_id(env)
    ids = list(db.scalars(
        select(ReferralReward.id)
        .where(
            ReferralReward.reward_kind == referrals.STRIPE_CREDIT,
            ReferralReward.status == referrals.APPLIED,
        )
        .order_by(ReferralReward.applied_at, ReferralReward.id)
        .limit(limit)
    ))
    db.commit()
    for reward_id in ids:
        try:
            result = _sync_one(db, client, reward_id, coupon, now)
            db.commit()
        except Exception as exc:
            db.rollback()
            summary["sync_errors"] += 1
            logger.warning("referral_credit_sync_error error=%s", type(exc).__name__)
            continue
        key = {
            "consumed": "credit_consumed", "converted": "credit_converted",
            "unconfirmed": "credit_unconfirmed", "error": "sync_errors",
        }.get(result)
        if key:
            summary[key] += 1
    return summary


# --- revocation: the referrer's side ----------------------------------------


def _take_discount_off(
    client: Any, subscription_id: str, discount_id: str | None, coupon: str | None, reward_id: UUID
) -> bool:
    """Remove OUR discount from the subscription and nothing else. True when it
    was already used up by an invoice (nothing to remove, nothing charged
    back); False when it was removed now or is gone. Raises StripeError."""
    try:
        discounts = client.list_subscription_discounts(subscription_id)
    except StripeError as exc:
        if _missing(exc):
            return False  # the subscription is gone with its discounts
        raise
    ours = [
        d for d in discounts
        if (discount_id and d["id"] == discount_id) or (coupon and d.get("coupon") == coupon)
    ]
    if ours:
        keep = [d["id"] for d in discounts if d not in ours]
        client.set_subscription_discounts(
            subscription_id,
            keep_discount_ids=keep,
            add_coupon_id=None,
            idempotency_key=f"referral-revoke-{reward_id}-{len(keep)}",
        )
        return False
    if discount_id:
        try:
            invoices = client.list_subscription_invoices(subscription_id)
        except StripeError as exc:
            if _missing(exc):
                return False
            raise
        return any(discount_id in invoice["discount_ids"] for invoice in invoices)
    return False


def _settle_one(db: Session, client: Any, reward_id: UUID, coupon: str | None, now: datetime) -> str:
    reward = db.get(ReferralReward, reward_id)
    if reward is None or reward.revoked_at is None or reward.revocation_settled_at is not None:
        db.commit()
        return "skipped"
    needs_stripe = bool(
        reward.reward_kind == referrals.STRIPE_CREDIT
        and reward.stripe_subscription_id
        and reward.status == referrals.REVOKED
    )
    too_late = False
    if needs_stripe:
        if client is None:
            db.commit()
            return "deferred"
        subscription_id, discount_id = reward.stripe_subscription_id, reward.stripe_discount_id
        db.commit()
        try:
            too_late = _take_discount_off(client, subscription_id, discount_id, coupon, reward_id)
        except StripeError as exc:
            logger.warning("referral_discount_removal_failed status=%s code=%s", exc.status, exc.code)
            return "error"
    referral = referrals._lock_chain(db, reward.referral_id)
    current = referrals._locked_reward(db, reward.referral_id) if referral is not None else None
    if referral is None or current is None or current.revocation_settled_at is not None:
        return "skipped"
    if too_late and current.status == referrals.REVOKED:
        current.status = referrals.REVOKED_LATE
        logger.warning("referral_revoked_too_late reward_kind=%s", current.reward_kind)
    current.revocation_settled_at = now
    db.flush()
    _audit(
        db, referral, current.workspace_id, "referral.revoked",
        {
            "outcome": "too_late" if current.status == referrals.REVOKED_LATE else "cancelled",
            "reward_kind": current.reward_kind,
            "reason": referral.reason,
        },
    )
    return "settled"


def settle_revocations(
    db: Session,
    client: Any = None,
    *,
    now: datetime | None = None,
    env: Mapping[str, str] | None = None,
    limit: int = referrals.BATCH,
) -> dict[str, int]:
    """Finish what `referrals.revoke_for_referred_workspace` started on the
    referrer's side: take an applied discount off their subscription (retried
    until Stripe agrees; with no client it waits) and write the audit event in
    their workspace. Own transaction per reward. Changes the RLS scope."""
    env = os.environ if env is None else env
    summary = {"settled": 0, "settle_deferred": 0, "settle_errors": 0}
    if not referrals.referrals_enabled(env):
        return summary
    now = now or datetime.now(timezone.utc)
    coupon = referrals.referral_coupon_id(env)
    ids = list(db.scalars(
        select(ReferralReward.id)
        .where(ReferralReward.revoked_at.is_not(None), ReferralReward.revocation_settled_at.is_(None))
        .order_by(ReferralReward.revoked_at, ReferralReward.id)
        .limit(limit)
    ))
    db.commit()
    for reward_id in ids:
        try:
            result = _settle_one(db, client, reward_id, coupon, now)
            db.commit()
        except Exception as exc:
            db.rollback()
            summary["settle_errors"] += 1
            logger.warning("referral_settlement_failed error=%s", type(exc).__name__)
            continue
        if result == "settled":
            summary["settled"] += 1
        elif result == "deferred":
            summary["settle_deferred"] += 1
        elif result == "error":
            summary["settle_errors"] += 1
    return summary


def settle_after_commit(
    db: Session,
    *,
    client: Any = None,
    client_factory: Callable[[], Any] | None = None,
) -> None:
    """Best effort, right after a withdrawal or a deletion committed: finish the
    referrer-side bookkeeping at once instead of waiting for the daily run.
    `client` is borrowed (not closed); a client made by `client_factory` is
    closed. Never raises. Changes the session's RLS scope, so call it only when
    the caller is done with its own workspace."""
    if not referrals.referrals_enabled():
        return
    owned = None
    try:
        if client is None and client_factory is not None:
            try:
                owned = client = client_factory()
            except Exception:  # noqa: BLE001 - billing off or not buildable
                client = None
        settle_revocations(db, client)
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        logger.warning("referral_settle_after_commit_failed error=%s", type(exc).__name__)
    finally:
        close = getattr(owned, "close", None)
        if callable(close):
            try:
                close()
            except Exception:  # noqa: BLE001
                pass


# --- a refund made in Stripe -------------------------------------------------


def _fully_refunded(client: Any, payment: Mapping[str, Any]) -> bool:
    refunds = client.list_refunds(**{payment["kind"]: payment["id"]})
    returned = sum(
        int(item.get("amount") or 0) for item in refunds if item.get("status") in _REFUND_COUNTS
    )
    return returned >= int(payment.get("amount_cents") or 0) > 0


def detect_refunded_invitees(
    db: Session,
    client: Any,
    *,
    now: datetime | None = None,
    env: Mapping[str, str] | None = None,
    limit: int = referrals.BATCH,
) -> dict[str, int]:
    """Catch a FULL refund of the invitee's payments that was made in Stripe or
    Link, outside Portfyl (support, the dashboard): for referrals that
    qualified in the last `REFUND_WATCH` days, ask Stripe whether every payment
    of the invitee's first subscription went back in full and revoke if so.
    The withdrawal endpoint and the deletion revoke on their own; this is the
    safety net for everything else. Cheap: a handful of referrals, a few reads
    each. Own transaction per referral. Changes the session's RLS scope."""
    env = os.environ if env is None else env
    summary = {"refund_checked": 0, "refund_revoked": 0, "refund_errors": 0}
    if client is None or not referrals.referrals_enabled(env):
        return summary
    now = now or datetime.now(timezone.utc)
    rows = db.execute(
        select(Referral.id, Referral.referred_workspace_id)
        .where(
            Referral.status.in_((referrals.QUALIFIED, referrals.REWARDED)),
            Referral.referred_workspace_id.is_not(None),
            Referral.qualified_at.is_not(None),
            Referral.qualified_at > now - REFUND_WATCH,
        )
        .order_by(Referral.qualified_at, Referral.id)
        .limit(limit)
    ).all()
    db.commit()
    for _referral_id, workspace_id in rows:
        try:
            _scope(db, workspace_id)
            subscription_id = db.scalar(
                select(Subscription.stripe_subscription_id)
                .where(
                    Subscription.workspace_id == workspace_id,
                    Subscription.status.not_in(_UNPAID_STATUSES),
                )
                .order_by(Subscription.created_at, Subscription.id)
                .limit(1)
            )
            db.commit()
            if subscription_id is None:
                continue
            summary["refund_checked"] += 1
            payments = client.list_paid_payments(subscription_id)
            if not payments or not all(_fully_refunded(client, p) for p in payments):
                continue
            revoked = referrals.revoke_for_referred_workspace(
                db, workspace_id, reason=referrals.REASON_REFUNDED, now=now, env=env
            )
            db.commit()
            if revoked is not None:
                summary["refund_revoked"] += 1
        except StripeError as exc:
            db.rollback()
            summary["refund_errors"] += 1
            logger.warning("referral_refund_check_failed status=%s code=%s", exc.status, exc.code)
        except Exception as exc:
            db.rollback()
            summary["refund_errors"] += 1
            logger.warning("referral_refund_check_error error=%s", type(exc).__name__)
    return summary


# --- the daily run -----------------------------------------------------------


def run_credit_maintenance(
    db: Session,
    client: Any,
    *,
    now: datetime,
    env: Mapping[str, str],
) -> dict[str, int]:
    """The daily steps after rewards were created, in an order where each one
    can rely on the one before: look for refunds made in Stripe, finish
    revocations, move applied credits on, turn orphaned credits into Pro
    grants, apply the next credits. With no `client` (billing off) only the
    steps that need no Stripe run. A failing step is logged and does not stop
    the others."""
    summary: dict[str, int] = {}
    steps: list[tuple[str, Callable[[], dict[str, int]]]] = []
    if client is not None:
        steps.append(("refunds", lambda: detect_refunded_invitees(db, client, now=now, env=env)))
    steps.append(("settle", lambda: settle_revocations(db, client, now=now, env=env)))
    if client is not None:
        steps.append(("sync", lambda: sync_applied_credits(db, client, now=now, env=env)))
    steps.append(("convert", lambda: referrals.convert_orphaned_credits(db, now=now)))
    if client is not None and referrals.stripe_credit_active(env):
        steps.append(("apply", lambda: apply_stripe_credits(db, client, now=now, env=env)))
    for name, run in steps:
        try:
            summary.update(run())
        except Exception as exc:  # noqa: BLE001 - one step must not stop the rest
            db.rollback()
            summary[f"{name}_failed"] = 1
            logger.warning("referral_credit_step_failed step=%s error=%s", name, type(exc).__name__)
    return summary
