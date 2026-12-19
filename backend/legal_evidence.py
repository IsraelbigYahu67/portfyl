"""Legal evidence that outlives the account (DirectCase answer 9.1).

Portfyl has to be able to prove, after an account is erased, that the person
accepted the Terms and (for a withdrawal) that the money went back. The proof
lives in the global `legal_evidence` table: no RLS, no foreign key, no CASCADE,
no e-mail or name. A row names its person only through `subject_ref`, an HMAC
of the user id under the trial fingerprint key (`trials.keyed_hash`).

Retention, decided by the owner:

* `terms_accepted`: the clock does not run while the account exists
  (`expires_at` IS NULL). The erasure calls `start_retention_for_user`, which
  sets `expires_at` to the erasure time plus 3 years when the person ever paid,
  else plus 1 year.
* `withdrawal` and `refund`: `expires_at` is the time written plus 3 years.

`purge_expired_evidence` (run by the daily cleanup job) deletes only rows whose
`expires_at` has passed; NULL is never deleted. Functions flush but never
commit: the caller owns the transaction.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Mapping
from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

import trials
from billing_config import billing_enabled
from models import LegalEvidence

log = logging.getLogger("portfyl.legal_evidence")

KIND_TERMS_ACCEPTED = "terms_accepted"
KIND_WITHDRAWAL = "withdrawal"
KIND_REFUND = "refund"
KINDS = (KIND_TERMS_ACCEPTED, KIND_WITHDRAWAL, KIND_REFUND)

# "3 years" and "1 year" as the privacy policy counts them.
PAID_RETENTION = timedelta(days=3 * 365)
FREE_RETENTION = timedelta(days=365)

_HMAC_PURPOSE = "legal_evidence"

# Stable log event names for a skipped evidence write: monitoring can alert on
# them (a skipped write means proof is missing or its retention clock never
# started).
EVENT_WRITE_SKIPPED = "legal_evidence_write_skipped"
EVENT_RETENTION_SKIPPED = "legal_evidence_retention_skipped"


def require_fingerprint_key(env: Mapping[str, str], *, cloud: bool) -> None:
    """Fail closed at startup: the cloud edition with billing on must have a
    usable `PORTFYL_TRIAL_FINGERPRINT_KEY`, because the legal evidence of a
    terms acceptance, a withdrawal and a refund is keyed with it. (The key was
    otherwise needed only while trials or referrals are on, and
    `PORTFYL_TRIAL_DAYS=0` can switch those off while billing stays on.)
    Raises RuntimeError."""
    if cloud and billing_enabled(env) and not trials.fingerprint_key_available(env):
        raise RuntimeError(
            f"{trials.FINGERPRINT_KEY_ENV} must contain at least "
            f"{trials.MIN_KEY_LENGTH} characters when PORTFYL_BILLING_ENABLED=1 "
            "(the legal evidence of terms acceptance and withdrawals needs it)"
        )


def subject_ref(user_id: UUID, env: Mapping[str, str]) -> str:
    """HMAC of the user id. Raises RuntimeError when the fingerprint key is
    missing or too short."""
    return trials.keyed_hash(_HMAC_PURPOSE, str(user_id), env)


def _retention(paid: bool) -> timedelta:
    return PAID_RETENTION if paid else FREE_RETENTION


def record_evidence(
    db: Session,
    *,
    kind: str,
    user_id: UUID,
    paid: bool,
    payload: dict,
    stripe_ref: str | None,
    now: datetime,
    env: Mapping[str, str],
) -> UUID:
    """Add one evidence row and flush. A `terms_accepted` row starts with no
    expiry (see the module docstring); the other kinds expire in 3 years."""
    if kind not in KINDS:
        raise ValueError(f"unknown evidence kind: {kind}")
    row = LegalEvidence(
        kind=kind,
        subject_ref=subject_ref(user_id, env),
        stripe_ref=stripe_ref,
        payload=dict(payload),
        paid=paid,
        created_at=now,
        expires_at=None if kind == KIND_TERMS_ACCEPTED else now + PAID_RETENTION,
    )
    db.add(row)
    db.flush()
    return row.id


def record_evidence_best_effort(
    db: Session,
    *,
    kind: str,
    user_id: UUID,
    paid: bool,
    payload: dict,
    stripe_ref: str | None,
    now: datetime,
    env: Mapping[str, str] | None = None,
) -> UUID | None:
    """`record_evidence` inside a savepoint that never raises: a failure (for
    instance a missing fingerprint key) is logged by exception class only and
    must not stop a sign-up, a refund or a deletion. Returns None then."""
    try:
        with db.begin_nested():
            return record_evidence(
                db, kind=kind, user_id=user_id, paid=paid, payload=payload,
                stripe_ref=stripe_ref, now=now,
                env=os.environ if env is None else env,
            )
    except Exception as exc:  # noqa: BLE001 - evidence must never block the flow
        log.error("%s kind=%s error=%s", EVENT_WRITE_SKIPPED, kind, type(exc).__name__)
        return None


def start_retention_for_user(
    db: Session,
    *,
    user_id: UUID,
    paid: bool,
    now: datetime,
    env: Mapping[str, str],
) -> int:
    """Start the clock on the user's `terms_accepted` rows (those with no
    expiry yet): erasure time plus 3 years when `paid` (the person ever paid)
    or any earlier row of theirs says so, else plus 1 year. Returns the number
    of rows updated."""
    ref = subject_ref(user_id, env)
    paid = paid or _paid_marked(db, ref)
    result = db.execute(
        update(LegalEvidence)
        .where(
            LegalEvidence.subject_ref == ref,
            LegalEvidence.kind == KIND_TERMS_ACCEPTED,
            LegalEvidence.expires_at.is_(None),
        )
        .values(expires_at=now + _retention(paid), paid=paid)
    )
    return result.rowcount or 0


def mark_user_paid(db: Session, *, user_id: UUID, env: Mapping[str, str]) -> int:
    """Remember that the person has paid while their account goes on (one of
    several workspaces with a subscription was erased), so the final erasure
    keeps the evidence for 3 years. The clock is not started."""
    result = db.execute(
        update(LegalEvidence)
        .where(
            LegalEvidence.subject_ref == subject_ref(user_id, env),
            LegalEvidence.kind == KIND_TERMS_ACCEPTED,
            LegalEvidence.expires_at.is_(None),
        )
        .values(paid=True)
    )
    return result.rowcount or 0


def _paid_marked(db: Session, ref: str) -> bool:
    return db.scalar(
        select(LegalEvidence.id).where(
            LegalEvidence.subject_ref == ref, LegalEvidence.paid.is_(True)
        ).limit(1)
    ) is not None


def purge_expired_evidence(db: Session, now: datetime) -> int:
    """Delete rows whose `expires_at` has passed. Rows with no expiry (the
    account still exists) and rows that expire later are never touched."""
    result = db.execute(
        delete(LegalEvidence).where(
            LegalEvidence.expires_at.is_not(None),
            LegalEvidence.expires_at < now,
        )
    )
    return result.rowcount or 0
