"""The referral program (cloud edition, behind `PORTFYL_REFERRALS_ENABLED`).

A user shares `https://portfyl.com/?ref=<code>`. A person who registers through
the link gets the ordinary free trial (nothing changes for them); the code only
attributes the new account to the referrer. When that account's workspace first
pays an invoice, the referrer earns one reward:

* a referrer who does not pay gets one month (30 days) of Pro as a
  Portfyl-owned entitlement (`referral_rewards`, kind `pro_grant`, status
  `granted`), the same idea as the trial and not a Stripe coupon;
* a referrer who already pays gets their NEXT monthly invoice free (kind
  `stripe_credit`): a 100 % once-coupon, created once by the owner and named in
  `PORTFYL_REFERRAL_COUPON_ID`, is put on their Stripe subscription
  (`referral_credit.py`, only with `PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED=1`
  and the coupon id; otherwise the reward is only recorded as `earned`).

Reward life cycle (`referral_rewards.status`):

    stripe_credit:  earned -> applied -> consumed
                      |          |
                      |          +-> revoked (discount taken off again)
                      +-> revoked        consumed -> revoked_late (kept)
                      +-> (subscription ended) becomes a normal pro_grant
    pro_grant:      granted -> revoked (ends now, later grants move forward)
                      expired -> revoked_late (kept)

* at most ONE credit is on a subscription at a time: further earned credits
  wait their turn (`earned`), so a referrer never gets two invoices free at
  once; `applied` becomes `consumed` only when Stripe shows an invoice that the
  discount reduced (never from elapsed time alone);
* if the paying referrer's subscription ends before the credit is consumed,
  the reward turns into the normal 30-day `pro_grant` instead of being lost.

Revocation (`revoke_for_referred_workspace`): when the invitee gets the money
back (a withdrawal within 14 days, deleting the account inside the window, or a
full refund made in Stripe), the referral becomes `revoked` and the reward is
cancelled at once, whatever it is (see the function). The invitee's refund is
never touched. A discount already used up by an invoice is NEVER charged back to
the referrer: it is kept and recorded as `revoked_late`. A revoked referral
keeps its `rewarded_at`, so it still uses up its slot of the yearly cap (no
farming by paying, withdrawing and starting over), and it can never earn again:
only a `pending` referral qualifies, so subscribing again after a withdrawal
earns nothing. An invitee who deletes their account AFTER the 14 days without a
refund leaves the reward in place.

Rules:

* the code is opaque: derived with an HMAC from the user id and the trial
  fingerprint key (`trials.keyed_hash`), so it contains neither the e-mail nor
  the user id; only a keyed hash of it is stored (`ReferralCode.code_hash`);
* abuse guards reuse the trial fingerprints: an invitee whose canonical e-mail
  or IP matches the referrer (or the referrer's other invitees) is stored as
  `rejected` without anyone being told, and a workspace whose broker account or
  history was first seen in the referrer's workspace is rejected the same way
  (`reject_on_broker_match`, called by `trials.record_broker_marks`);
* at most `MAX_REWARDS_PER_YEAR` rewarded referrals per referrer in 365 days
  (revoked ones included);
* the referrer only ever sees counts (`referral_counts`), never who joined,
  and no count or reason reveals a rejection or a refund;
* everything here is plain synchronous code (no `async def`) and every step is
  idempotent: a referral becomes `qualified` once, and `referral_rewards` has
  one row per referral (a unique key backs the check). Stripe is only called
  from `referral_credit.py`, never inside a transaction that holds locks, and a
  Stripe failure never fails a webhook, a withdrawal or a deletion: the daily
  maintenance retries.

When the switch is off nothing is stored, qualified, rewarded or revoked.
Rewards that were already granted keep working: the switch stops earning, it
does not revoke.
"""
from __future__ import annotations

import base64
import logging
import os
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Mapping
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import trials
from audit import record_audit_event
from edition import Edition, edition_from_env
from models import Referral, ReferralCode, ReferralReward

logger = logging.getLogger(__name__)


REFERRALS_ENABLED_ENV = "PORTFYL_REFERRALS_ENABLED"
# Applying a `stripe_credit` reward to the referrer's Stripe subscription needs
# both: the switch and the id of the coupon the owner created in Stripe.
STRIPE_CREDIT_ENABLED_ENV = "PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED"
COUPON_ID_ENV = "PORTFYL_REFERRAL_COUPON_ID"
LINK_BASE_ENV = "PORTFYL_REFERRAL_LINK_BASE"
DEFAULT_LINK_BASE = "https://portfyl.com"

REWARD_GRANT_DAYS = 30
MAX_REWARDS_PER_YEAR = 12
REWARD_WINDOW = timedelta(days=365)
IP_WINDOW = trials.IP_WINDOW
CODE_LENGTH = 12  # base32 characters, 60 bits
MAX_CODE_LENGTH = 64
BATCH = 100
_IP_REFRESH = timedelta(days=1)

PENDING = "pending"
QUALIFIED = "qualified"
REWARDED = "rewarded"
REJECTED = "rejected"
PRO_GRANT = "pro_grant"
STRIPE_CREDIT = "stripe_credit"
EARNED = "earned"
GRANTED = "granted"
APPLIED = "applied"
CONSUMED = "consumed"
REVOKED = "revoked"
REVOKED_LATE = "revoked_late"

REASON_WITHDRAWAL = "withdrawal"
REASON_ACCOUNT_DELETED = "account_deleted"
REASON_REFUNDED = "refunded"

EMAIL_MATCH = "email_match"
IP_MATCH = "ip_match"

_CODE_PATTERN = re.compile(r"^[a-z0-9]{6,64}$")


# --- configuration ---------------------------------------------------------


def referrals_enabled(env: Mapping[str, str] | None = None) -> bool:
    """True only in the cloud edition, with `PORTFYL_REFERRALS_ENABLED=1` and a
    usable fingerprint key. A missing key fails closed (the program is off), it
    never raises into a request."""
    env = os.environ if env is None else env
    if env.get(REFERRALS_ENABLED_ENV, "0").strip() != "1":
        return False
    try:
        if edition_from_env(env) is not Edition.CLOUD:
            return False
    except RuntimeError:
        return False
    return trials.fingerprint_key_available(env)


def stripe_credit_enabled(env: Mapping[str, str] | None = None) -> bool:
    """The switch for applying earned Stripe credits (default off)."""
    env = os.environ if env is None else env
    return env.get(STRIPE_CREDIT_ENABLED_ENV, "0").strip() == "1"


def referral_coupon_id(env: Mapping[str, str] | None = None) -> str | None:
    """The Stripe coupon (100 % off, duration once) the owner created, or None."""
    env = os.environ if env is None else env
    return env.get(COUPON_ID_ENV, "").strip() or None


def stripe_credit_active(env: Mapping[str, str] | None = None) -> bool:
    """Credits are applied only with the switch on AND a coupon id set; with
    either missing an earned credit just stays `earned`."""
    return stripe_credit_enabled(env) and referral_coupon_id(env) is not None


def link_for(code: str, env: Mapping[str, str] | None = None) -> str:
    env = os.environ if env is None else env
    base = env.get(LINK_BASE_ENV, "").strip().rstrip("/") or DEFAULT_LINK_BASE
    return f"{base}/?ref={code}"


# --- codes -----------------------------------------------------------------


def code_for_user(user_id: UUID, env: Mapping[str, str]) -> str:
    """The user's referral code: a keyed, one-way function of the user id."""
    digest = bytes.fromhex(trials.keyed_hash("referral_code", str(user_id), env))
    return base64.b32encode(digest).decode("ascii").rstrip("=").lower()[:CODE_LENGTH]


def code_hash(code: str, env: Mapping[str, str]) -> str:
    return trials.keyed_hash("referral_code_hash", code, env)


def normalize_code(raw: object) -> str | None:
    """A well-formed code, lower-cased, or None. Anything that is not a short
    alphanumeric string (wrong type, too long, odd characters) is None."""
    if not isinstance(raw, str):
        return None
    value = raw.strip().lower()
    if len(value) > MAX_CODE_LENGTH or not _CODE_PATTERN.match(value):
        return None
    return value


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def get_or_create_code(
    db: Session,
    *,
    user_id: UUID,
    email: str,
    workspace_id: UUID,
    client_ip: str | None,
    now: datetime,
    env: Mapping[str, str] | None = None,
) -> str:
    """The user's code (always the same string), created on first use. The
    caller owns the transaction. Also refreshes the user's last-seen IP
    fingerprint, which the self-referral guard compares with the invitee's."""
    env = os.environ if env is None else env
    code = code_for_user(user_id, env)
    hashed = code_hash(code, env)
    ip_fp = trials.ip_fingerprint(client_ip, env) if client_ip else None

    row = db.scalar(select(ReferralCode).where(ReferralCode.user_id == user_id))
    if row is None:
        row = ReferralCode(
            user_id=user_id,
            workspace_id=workspace_id,
            code_hash=hashed,
            email_fingerprint=trials.identity_fingerprint(email, env),
            ip_fingerprint=ip_fp,
            ip_seen_at=now if ip_fp else None,
        )
        try:
            with db.begin_nested():
                db.add(row)
                db.flush()
        except IntegrityError:
            # A parallel first request created it; theirs is the same code.
            row = db.scalar(select(ReferralCode).where(ReferralCode.user_id == user_id))
            if row is None:
                raise
        return code

    if row.code_hash != hashed:
        row.code_hash = hashed  # the fingerprint key was rotated
    if ip_fp and (
        row.ip_fingerprint != ip_fp
        or row.ip_seen_at is None
        or _utc(row.ip_seen_at) < now - _IP_REFRESH
    ):
        row.ip_fingerprint = ip_fp
        row.ip_seen_at = now
    db.flush()
    return code


# --- registration ----------------------------------------------------------


def _guard_reason(
    db: Session,
    code_row: ReferralCode,
    *,
    email: str,
    ip_fp: str | None,
    now: datetime,
    env: Mapping[str, str],
) -> str | None:
    """Why the invitee must not earn the referrer anything, or None. Mirrors
    the trial guards: same canonical e-mail, same client IP."""
    if (
        code_row.email_fingerprint
        and trials.identity_fingerprint(email, env) == code_row.email_fingerprint
    ):
        return EMAIL_MATCH
    if ip_fp is not None:
        if (
            code_row.ip_fingerprint == ip_fp
            and code_row.ip_seen_at is not None
            and _utc(code_row.ip_seen_at) > now - IP_WINDOW
        ):
            return IP_MATCH
        sibling = db.scalar(
            select(Referral.id).where(
                Referral.referrer_user_id == code_row.user_id,
                Referral.ip_fingerprint == ip_fp,
                Referral.created_at > now - IP_WINDOW,
            ).limit(1)
        )
        if sibling is not None:
            return IP_MATCH
    return None


def register_referral(
    db: Session,
    *,
    user_id: UUID,
    email: str,
    workspace_id: UUID,
    raw_code: object,
    client_ip: str | None,
    now: datetime,
    env: Mapping[str, str] | None = None,
) -> Referral | None:
    """Attribute a just-created account to the owner of `raw_code`.

    Returns the stored referral (`pending`, or `rejected` when a guard fired),
    or None when the program is off, the code is malformed or unknown, or
    anything fails: registration must never fail, and nothing in the answer
    tells a caller which of these happened. The caller owns the transaction;
    the work runs in a SAVEPOINT."""
    env = os.environ if env is None else env
    if not referrals_enabled(env):
        return None
    code = normalize_code(raw_code)
    if code is None:
        return None
    try:
        with db.begin_nested():
            code_row = db.scalar(
                select(ReferralCode).where(ReferralCode.code_hash == code_hash(code, env))
            )
            if code_row is None or code_row.user_id == user_id:
                return None
            ip_fp = trials.ip_fingerprint(client_ip, env) if client_ip else None
            reason = _guard_reason(
                db, code_row, email=email, ip_fp=ip_fp, now=now, env=env
            )
            referral = Referral(
                referrer_user_id=code_row.user_id,
                referrer_workspace_id=code_row.workspace_id,
                referred_user_id=user_id,
                referred_workspace_id=workspace_id,
                status=REJECTED if reason else PENDING,
                reason=reason,
                ip_fingerprint=ip_fp,
                rejected_at=now if reason else None,
            )
            db.add(referral)
            db.flush()
            return referral
    except Exception as exc:
        logger.warning("referral_registration_failed error=%s", type(exc).__name__)
        return None


def reject_on_broker_match(
    db: Session,
    referred_workspace_id: UUID,
    owner_workspace_ids: set[UUID],
    *,
    reason: str,
    now: datetime,
) -> bool:
    """Silently reject a not yet rewarded referral whose invited workspace
    shares a broker account or history with the referrer's workspace. True when
    a referral was rejected. Called by `trials.record_broker_marks`."""
    if not owner_workspace_ids or not referrals_enabled():
        return False
    result = db.execute(
        update(Referral)
        .where(
            Referral.referred_workspace_id == referred_workspace_id,
            Referral.referrer_workspace_id.in_(list(owner_workspace_ids)),
            Referral.status.in_((PENDING, QUALIFIED)),
        )
        .values(status=REJECTED, reason=reason, rejected_at=now)
    )
    return bool(result.rowcount)


# --- qualification ---------------------------------------------------------


def mark_qualified_if_paid(
    db: Session,
    *,
    workspace_id: UUID,
    subscription_status: str,
    now: datetime | None = None,
    env: Mapping[str, str] | None = None,
) -> bool:
    """Called with the Stripe Subscription projection of `workspace_id`. The
    first time it is `active` (Stripe reports it only once an invoice is
    paid; `trialing`, `incomplete` and `past_due` do not count), the
    workspace's pending referral becomes `qualified`, with an audit event in
    that workspace. Idempotent (a compare-and-set on the status) and never
    raises: a referral problem must not stop billing."""
    env = os.environ if env is None else env
    if subscription_status != "active" or not referrals_enabled(env):
        return False
    now = now or datetime.now(timezone.utc)
    try:
        with db.begin_nested():
            row = db.execute(
                select(Referral.id, Referral.public_id, Referral.referred_user_id).where(
                    Referral.referred_workspace_id == workspace_id,
                    Referral.status == PENDING,
                )
            ).first()
            if row is None:
                return False
            changed = db.execute(
                update(Referral)
                .where(Referral.id == row.id, Referral.status == PENDING)
                .values(status=QUALIFIED, qualified_at=now)
            ).rowcount
            if not changed:
                return False
            if row.referred_user_id is not None:
                record_audit_event(
                    db,
                    actor_user_id=row.referred_user_id,
                    workspace_id=workspace_id,
                    action="referral.qualified",
                    target_type="referral",
                    target_id=str(row.public_id),
                )
            return True
    except Exception as exc:
        logger.warning("referral_qualification_failed error=%s", type(exc).__name__)
        return False


# --- rewards ---------------------------------------------------------------


def _rewards_in_window(db: Session, referrer_user_id: UUID, now: datetime) -> int:
    return db.scalar(
        select(func.count()).select_from(Referral).where(
            Referral.referrer_user_id == referrer_user_id,
            # A revoked referral keeps its slot: paying, withdrawing and starting
            # over must not be a way to farm more than the limit.
            Referral.status.in_((REWARDED, REVOKED)),
            Referral.rewarded_at.is_not(None),
            Referral.rewarded_at > now - REWARD_WINDOW,
        )
    ) or 0


def _grant_start(db: Session, workspace_id: UUID, now: datetime) -> datetime:
    """When a new Pro grant for `workspace_id` begins: now, or after whatever
    free Pro the workspace already has (a running trial, an earlier grant), so
    no reward day is spent while Pro is already on."""
    start = now
    trial = trials.active_trial(db, workspace_id, now)
    if trial is not None:
        start = max(start, _utc(trial.ends_at))
    latest = db.scalar(
        select(func.max(ReferralReward.grant_expires_at)).where(
            ReferralReward.workspace_id == workspace_id,
            ReferralReward.reward_kind == PRO_GRANT,
        )
    )
    if latest is not None:
        start = max(start, _utc(latest))
    return start


def _referrer_pays(db: Session, workspace_id: UUID, now: datetime) -> bool:
    from entitlements import resolve_entitlements  # entitlements imports this module

    return resolve_entitlements(
        db, edition=Edition.CLOUD, workspace_id=workspace_id, now=now
    ).source == "subscription"


def _reward_one(db: Session, referral_id: UUID, now: datetime) -> str | None:
    """Reward one qualified referral. Returns `"rewarded"`, `"capped"` or None
    (nothing to do). The caller commits."""
    from billing_sync import scope_to_workspace

    referral = db.scalar(
        select(Referral).where(Referral.id == referral_id).with_for_update(skip_locked=True)
    )
    if referral is None or referral.status != QUALIFIED:
        return None
    # Serialise the rewards of one referrer, so the yearly cap holds when two
    # of their invitees pay at the same moment.
    db.execute(
        select(ReferralCode.id).where(ReferralCode.user_id == referral.referrer_user_id)
        .with_for_update()
    )
    if db.scalar(select(ReferralReward.id).where(ReferralReward.referral_id == referral.id)):
        return None
    if _rewards_in_window(db, referral.referrer_user_id, now) >= MAX_REWARDS_PER_YEAR:
        return "capped"

    workspace_id = referral.referrer_workspace_id
    # The referrer's subscription and trial are tenant rows of THEIR workspace.
    scope_to_workspace(db, workspace_id)
    if _referrer_pays(db, workspace_id, now):
        reward = ReferralReward(
            referral_id=referral.id,
            workspace_id=workspace_id,
            reward_kind=STRIPE_CREDIT,
            status=EARNED,
            earned_at=now,
        )
    else:
        start = _grant_start(db, workspace_id, now)
        reward = ReferralReward(
            referral_id=referral.id,
            workspace_id=workspace_id,
            reward_kind=PRO_GRANT,
            status=GRANTED,
            earned_at=now,
            granted_at=now,
            grant_expires_at=start + timedelta(days=REWARD_GRANT_DAYS),
        )
    db.add(reward)
    referral.status = REWARDED
    referral.rewarded_at = now
    db.flush()
    record_audit_event(
        db,
        actor_user_id=referral.referrer_user_id,
        workspace_id=workspace_id,
        action="referral.rewarded",
        target_type="referral",
        target_id=str(referral.public_id),
        metadata={"reward_kind": reward.reward_kind},
    )
    return REWARDED


def process_pending_rewards(
    db: Session,
    *,
    now: datetime | None = None,
    env: Mapping[str, str] | None = None,
    limit: int = BATCH,
) -> dict[str, int]:
    """Reward every `qualified` referral that has no reward yet. Each referral
    is its own transaction, so one failure leaves the others untouched and the
    next run retries it. Safe to run any number of times, also concurrently.

    It changes the session's RLS scope (to the referrer's workspace), so call
    it only when the caller is done with its own workspace."""
    env = os.environ if env is None else env
    summary = {"rewarded": 0, "capped": 0, "errors": 0}
    if not referrals_enabled(env):
        return summary
    now = now or datetime.now(timezone.utc)
    ids = list(db.scalars(
        select(Referral.id)
        .outerjoin(ReferralReward, ReferralReward.referral_id == Referral.id)
        .where(Referral.status == QUALIFIED, ReferralReward.id.is_(None))
        .order_by(Referral.qualified_at, Referral.id)
        .limit(limit)
    ))
    db.commit()
    for referral_id in ids:
        try:
            outcome = _reward_one(db, referral_id, now)
            db.commit()
        except Exception as exc:
            db.rollback()
            summary["errors"] += 1
            logger.warning("referral_reward_failed error=%s", type(exc).__name__)
            continue
        if outcome in summary:
            summary[outcome] += 1
    return summary


# --- revocation ------------------------------------------------------------


def _lock_chain(db: Session, referral_id: UUID) -> Referral | None:
    """Lock a referral and then its referrer's code row, always in this order.
    The code row is the referrer's mutex: rewards (the yearly cap, the stacking
    of Pro grants), revocations and credit changes of ONE referrer take it, so
    they never interleave. Returns the freshly read referral, or None."""
    referral = db.scalar(
        select(Referral).where(Referral.id == referral_id)
        .with_for_update().execution_options(populate_existing=True)
    )
    if referral is None:
        return None
    db.execute(
        select(ReferralCode.id).where(ReferralCode.user_id == referral.referrer_user_id)
        .with_for_update()
    )
    return referral


def _locked_reward(db: Session, referral_id: UUID) -> ReferralReward | None:
    return db.scalar(
        select(ReferralReward).where(ReferralReward.referral_id == referral_id)
        .with_for_update().execution_options(populate_existing=True)
    )


@dataclass(frozen=True)
class Revocation:
    """What `revoke_for_referred_workspace` did. `outcome` is `cancelled` (the
    benefit was taken back, or never given) or `too_late` (it was already used
    up and is kept). `settlement_owed`: a reward exists, so the referrer-side
    bookkeeping (taking a Stripe discount off, the audit event) is still to be
    done by `referral_credit.settle_revocations`."""

    referral_public_id: UUID
    outcome: str
    settlement_owed: bool


def _revoke_reward(db: Session, reward: ReferralReward, now: datetime) -> str:
    """Cancel one reward in place (the caller holds the chain locks) and say
    whether it was `cancelled` or `too_late`. Idempotent."""
    if reward.status in (REVOKED, REVOKED_LATE):
        return "cancelled" if reward.status == REVOKED else "too_late"
    if reward.reward_kind == PRO_GRANT:
        end = _utc(reward.grant_expires_at)
        if end <= now:
            reward.status = REVOKED_LATE  # the month was used up already
            return "too_late"
        _pull_later_grants_forward(db, reward, end, now)
        reward.status = REVOKED
        # An old instance only reads `grant_expires_at`: it must see the grant
        # as ended, whether it was running or had not started yet.
        reward.grant_expires_at = now
        return "cancelled"
    # stripe_credit
    if reward.status == CONSUMED:
        logger.warning("referral_revoked_too_late reward_kind=%s", reward.reward_kind)
        reward.status = REVOKED_LATE  # never charged back to the referrer
        return "too_late"
    # earned: nothing was given. applied: the discount is still on the
    # subscription and is taken off by the settlement (status stays `revoked`).
    reward.status = REVOKED
    return "cancelled"


def _pull_later_grants_forward(
    db: Session, revoked: ReferralReward, end: datetime, now: datetime
) -> None:
    """A revoked grant that was running (or had not started) leaves a hole in
    the chain of stacked grants of its workspace. Later grants that followed it
    without a gap move forward so each still gets exactly 30 days and none of
    them starts before the revoked one would have (no extra days, none lost).
    A grant that started after a gap (it waited for a trial to end) keeps its
    place: the trial is still what holds it back."""
    span = timedelta(days=REWARD_GRANT_DAYS)
    previous_old = end
    previous_new = max(end - span, now)  # where the revoked grant effectively ends
    later = db.scalars(
        select(ReferralReward).where(
            ReferralReward.workspace_id == revoked.workspace_id,
            ReferralReward.reward_kind == PRO_GRANT,
            ReferralReward.status == GRANTED,
            ReferralReward.id != revoked.id,
            ReferralReward.grant_expires_at > end,
        ).order_by(ReferralReward.grant_expires_at)
    ).all()
    for grant in later:
        old_end = _utc(grant.grant_expires_at)
        new_end = previous_new + span if old_end - span <= previous_old else old_end
        grant.grant_expires_at = new_end
        previous_old, previous_new = old_end, new_end


def revoke_for_referred_workspace(
    db: Session,
    workspace_id: UUID,
    *,
    reason: str,
    now: datetime | None = None,
    env: Mapping[str, str] | None = None,
) -> Revocation | None:
    """The invitee of `workspace_id` got their money back: cancel the referral.

    Called by the withdrawal endpoint and by the deletion inside the withdrawal
    window (BEFORE the erasure, while `referred_workspace_id` is still set), and
    by the daily check for a full refund made in Stripe. Works on the global
    referral tables only (no tenant scope change, no Stripe call), flushes and
    never commits: the caller's transaction owns it. One idempotent function:

    * pending or qualified, not yet rewarded: becomes `revoked`, so it can never
      be rewarded later (the reward pass only takes `qualified` rows);
    * rewarded, a running `pro_grant`: ends now and the grants stacked behind it
      move forward; one that has not started yet is dropped the same way; one
      that already ran out is kept (`revoked_late`);
    * rewarded, an `earned` credit: cancelled; an `applied` one: cancelled and
      its discount is taken off the subscription by the settlement (retried
      until Stripe agrees); a `consumed` one: kept, recorded as `revoked_late`,
      never charged back.

    Returns None when there is nothing to do (program off, no referral, already
    revoked, rejected) or when anything fails (logged without personal data; a
    savepoint keeps the caller's transaction usable): a referral problem must
    not stop a withdrawal or an erasure."""
    env = os.environ if env is None else env
    if not referrals_enabled(env):
        return None
    now = now or datetime.now(timezone.utc)
    try:
        with db.begin_nested():
            referral_id = db.scalar(
                select(Referral.id).where(
                    Referral.referred_workspace_id == workspace_id,
                    Referral.status.in_((PENDING, QUALIFIED, REWARDED)),
                )
            )
            if referral_id is None:
                return None
            referral = _lock_chain(db, referral_id)
            if referral is None or referral.status not in (PENDING, QUALIFIED, REWARDED):
                return None
            reward = _locked_reward(db, referral.id)
            referral.status = REVOKED
            referral.revoked_at = now
            referral.reason = reason
            outcome = "cancelled"
            if reward is not None:
                outcome = _revoke_reward(db, reward, now)
                reward.revoked_at = now
            db.flush()
            return Revocation(referral.public_id, outcome, reward is not None)
    except Exception as exc:
        logger.error("referral_revocation_failed error=%s", type(exc).__name__)
        return None


def convert_credit_to_grant(db: Session, reward_id: UUID, now: datetime) -> bool:
    """The referrer's paid subscription ended before their Stripe credit was
    used: turn the reward into the normal 30-day `pro_grant` (it starts after a
    running trial or earlier grant, like every grant). True when converted.
    Does nothing if the referrer subscribes again meanwhile or the reward is no
    longer `earned`/`applied`. The caller commits; it changes the session's RLS
    scope to the referrer's workspace."""
    from billing_sync import live_subscription, scope_to_workspace

    reward = db.get(ReferralReward, reward_id)
    if reward is None:
        return False
    referral = _lock_chain(db, reward.referral_id)
    if referral is None:
        return False
    reward = _locked_reward(db, referral.id)
    if (
        reward is None
        or reward.reward_kind != STRIPE_CREDIT
        or reward.status not in (EARNED, APPLIED)
    ):
        return False
    workspace_id = reward.workspace_id
    scope_to_workspace(db, workspace_id)
    if live_subscription(db, workspace_id) is not None:
        return False
    start = _grant_start(db, workspace_id, now)
    reward.reward_kind = PRO_GRANT
    reward.status = GRANTED
    reward.granted_at = now
    reward.grant_expires_at = start + timedelta(days=REWARD_GRANT_DAYS)
    db.flush()
    record_audit_event(
        db,
        actor_user_id=referral.referrer_user_id,
        workspace_id=workspace_id,
        action="referral.credit_converted",
        target_type="referral",
        target_id=str(referral.public_id),
        metadata={"reward_kind": PRO_GRANT},
    )
    return True


def convert_orphaned_credits(
    db: Session, *, now: datetime | None = None, limit: int = BATCH
) -> dict[str, int]:
    """Earned credits whose referrer no longer has a live subscription become
    Pro grants (the `applied` ones are handled by `referral_credit`, which has
    to ask Stripe whether the discount was used first). Own transaction per
    reward; changes the session's RLS scope."""
    now = now or datetime.now(timezone.utc)
    summary = {"converted": 0, "convert_errors": 0}
    ids = list(db.scalars(
        select(ReferralReward.id)
        .where(ReferralReward.reward_kind == STRIPE_CREDIT, ReferralReward.status == EARNED)
        .order_by(ReferralReward.earned_at, ReferralReward.id)
        .limit(limit)
    ))
    db.commit()
    for reward_id in ids:
        try:
            if convert_credit_to_grant(db, reward_id, now):
                summary["converted"] += 1
            db.commit()
        except Exception as exc:
            db.rollback()
            summary["convert_errors"] += 1
            logger.warning("referral_conversion_failed error=%s", type(exc).__name__)
    return summary


def purge_stale_fingerprints(db: Session, now: datetime) -> int:
    """Drop IP fingerprints older than the 30-day guard window. The caller commits."""
    cutoff = now - IP_WINDOW
    codes = db.execute(
        update(ReferralCode)
        .where(ReferralCode.ip_seen_at < cutoff, ReferralCode.ip_fingerprint.is_not(None))
        .values(ip_fingerprint=None)
        .execution_options(synchronize_session=False)
    ).rowcount or 0
    referrals = db.execute(
        update(Referral)
        .where(Referral.created_at < cutoff, Referral.ip_fingerprint.is_not(None))
        .values(ip_fingerprint=None)
        .execution_options(synchronize_session=False)
    ).rowcount or 0
    return codes + referrals


def run_maintenance(
    db: Session,
    *,
    now: datetime | None = None,
    env: Mapping[str, str] | None = None,
    client=None,
) -> dict[str, int]:
    """Daily housekeeping: reward qualified referrals, the Stripe-side steps of
    `referral_credit.run_credit_maintenance` (`client` is the Stripe client, or
    None when billing is off: only the steps that need no Stripe run), then
    purge old IP fingerprints. A no-op while the program is off."""
    import referral_credit  # it imports this module

    env = os.environ if env is None else env
    if not referrals_enabled(env):
        return {}
    now = now or datetime.now(timezone.utc)
    summary = process_pending_rewards(db, now=now, env=env)
    summary.update(referral_credit.run_credit_maintenance(db, client, now=now, env=env))
    summary["purged"] = purge_stale_fingerprints(db, now)
    db.commit()
    return summary


# --- reads -----------------------------------------------------------------


def active_referral_grant(
    db: Session, workspace_id: UUID, now: datetime
) -> ReferralReward | None:
    """The Pro grant of `workspace_id` that runs the longest and has not ended."""
    return db.scalar(
        select(ReferralReward)
        .where(
            ReferralReward.workspace_id == workspace_id,
            ReferralReward.reward_kind == PRO_GRANT,
            ReferralReward.grant_expires_at > now,
        )
        .order_by(ReferralReward.grant_expires_at.desc())
        .limit(1)
    )


def referral_counts(db: Session, referrer_user_id: UUID) -> dict[str, int]:
    """What the referrer may see. `joined` counts every invited account, also
    the ones silently rejected, so no number reveals a rejection; `qualified`
    includes the rewarded ones."""
    by_status = dict(db.execute(
        select(Referral.status, func.count())
        .where(Referral.referrer_user_id == referrer_user_id)
        .group_by(Referral.status)
    ).all())
    rewarded = by_status.get(REWARDED, 0)
    return {
        "joined": sum(by_status.values()),
        "qualified": by_status.get(QUALIFIED, 0) + rewarded,
        "rewarded": rewarded,
    }


def pending_reward_count(db: Session, referrer_user_id: UUID) -> int:
    """Rewards earned but not yet applied (Stripe credits waiting for the
    separate, switched-off application step)."""
    return db.scalar(
        select(func.count())
        .select_from(ReferralReward)
        .join(Referral, Referral.id == ReferralReward.referral_id)
        .where(Referral.referrer_user_id == referrer_user_id, ReferralReward.status == EARNED)
    ) or 0
