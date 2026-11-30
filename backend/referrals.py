"""The referral program (cloud edition, behind `PORTFYL_REFERRALS_ENABLED`).

A user shares `https://portfyl.com/?ref=<code>`. A person who registers through
the link gets the ordinary free trial (nothing changes for them); the code only
attributes the new account to the referrer. When that account's workspace first
pays an invoice, the referrer earns one reward:

* a referrer who does not pay gets one month (30 days) of Pro as a
  Portfyl-owned entitlement (`referral_rewards`, kind `pro_grant`), the same
  idea as the trial and not a Stripe coupon;
* a referrer who already pays would gain nothing from such a grant (Stripe still
  charges them), so the reward is only recorded (`stripe_credit`, status
  `earned`). Applying it to Stripe is a later step behind
  `PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED`; nothing in this module talks to
  Stripe and that switch is only a constant until the Managed Payments credit
  question is tested in the sandbox.

Rules:

* the code is opaque: derived with an HMAC from the user id and the trial
  fingerprint key (`trials.keyed_hash`), so it contains neither the e-mail nor
  the user id; only a keyed hash of it is stored (`ReferralCode.code_hash`);
* abuse guards reuse the trial fingerprints: an invitee whose canonical e-mail
  or IP matches the referrer (or the referrer's other invitees) is stored as
  `rejected` without anyone being told, and a workspace whose broker account or
  history was first seen in the referrer's workspace is rejected the same way
  (`reject_on_broker_match`, called by `trials.record_broker_marks`);
* at most `MAX_REWARDS_PER_YEAR` rewarded referrals per referrer in 365 days;
* the referrer only ever sees counts (`referral_counts`), never who joined,
  and no count or reason reveals a rejection;
* everything here is plain synchronous code (no `async def`) and every step is
  idempotent: a referral becomes `qualified` once, and `referral_rewards` has
  one row per referral (a unique key backs the check).

When the switch is off nothing is stored, qualified or rewarded. Rewards that
were already granted keep working: the switch stops earning, it does not revoke.
"""

from __future__ import annotations

import base64
import logging
import os
import re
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
# Defined for the documentation and the "does nothing" test only: applying a
# `stripe_credit` reward to Stripe has no implementation yet.
STRIPE_CREDIT_ENABLED_ENV = "PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED"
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
    """The switch for applying earned Stripe credits (default off). Nothing
    reads it yet: that step does not exist in this version."""
    env = os.environ if env is None else env
    return env.get(STRIPE_CREDIT_ENABLED_ENV, "0").strip() == "1"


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
            Referral.status == REWARDED,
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
    db: Session, *, now: datetime | None = None, env: Mapping[str, str] | None = None
) -> dict[str, int]:
    """Daily housekeeping: reward qualified referrals, then purge old IP
    fingerprints. A no-op while the program is off."""
    env = os.environ if env is None else env
    if not referrals_enabled(env):
        return {}
    now = now or datetime.now(timezone.utc)
    summary = process_pending_rewards(db, now=now, env=env)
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
