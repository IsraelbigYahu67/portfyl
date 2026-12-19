"""Time limits for three kinds of rows that used to live forever.

* `stripe_events`: the webhook receipt log. It only has to outlive Stripe's own
  redelivery window (3 days live, 30 days by CLI resend), so every row goes
  after 90 days, whatever its status. A `received`, `failed` or `quarantined`
  row that old can no longer be redelivered or retried, so deleting it cannot
  break webhook processing; younger ones are still kept.
* `audit_logs` User-Agent: new rows already store only a coarse
  "Chrome 131 / Windows" (`session_devices.audit_user_agent`); this pass removes
  that field from rows older than 90 days, which also takes care of the full
  header that rows written before the change still carry.
* `beta_invites`: a finished invitation (revoked, expired unused, or accepted by
  a person whose account no longer exists) is deleted 30 days after it ended.
  An open invitation, and the invitation of a person who still has an account,
  is never touched: the cloud login checks it on every sign-in.

All functions are plain synchronous code, stage their changes and never
commit: the caller (a job pass) owns the transaction. All are bounded by
`max_rows` so one run cannot lock a table for long; a backlog is worked off over
successive runs.

Database grants (migrations 0013 and 0034): `DELETE` on `stripe_events` and
`beta_invites`, and column-level `UPDATE` on `audit_logs`.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import and_, case, delete, exists, func, or_, select, text, true
from sqlalchemy.orm import Session

from account_deletion import _active_workspace_ids, _rls_enforced
from models import AuditLog, BetaInvite, StripeEvent, User

logger = logging.getLogger(__name__)

STRIPE_EVENT_RETENTION = timedelta(days=90)
AUDIT_USER_AGENT_RETENTION = timedelta(days=90)
BETA_INVITE_RETENTION = timedelta(days=30)
DEFAULT_MAX_ROWS = 10_000

# Audit metadata keys that carry a User-Agent, and the actions that write them.
# A new audit action that stores a UA must be added here.
AUDIT_USER_AGENT_KEYS = ("user_agent",)
AUDIT_USER_AGENT_ACTIONS = ("auth.session.created",)

_USER_PAGE = 500


def _check_bounds(max_rows: int) -> None:
    if max_rows <= 0:
        raise ValueError("max_rows must be positive")


def purge_stripe_events(
    db: Session,
    *,
    now: datetime,
    older_than: timedelta = STRIPE_EVENT_RETENTION,
    max_rows: int = DEFAULT_MAX_ROWS,
) -> int:
    """Delete `stripe_events` rows older than `older_than`, in any status.

    Age is `processed_at`, or `received_at` for a row that has no
    `processed_at`. Stripe redelivers an event for 3 days (30 by CLI resend), so
    a `received`, `failed` or `quarantined` row past the 90-day cutoff can no
    longer be retried and is deleted like a finished one. At most `max_rows`
    rows go per call (oldest first). Returns the number staged for deletion;
    the caller commits.
    """
    _check_bounds(max_rows)
    cutoff = now - older_than
    age = func.coalesce(StripeEvent.processed_at, StripeEvent.received_at)
    ids = list(db.scalars(
        select(StripeEvent.id)
        .where(age < cutoff)
        .order_by(age, StripeEvent.id)
        .limit(max_rows)
    ).all())
    if not ids:
        return 0
    db.execute(delete(StripeEvent).where(StripeEvent.id.in_(ids)))
    logger.info("stripe_events_purge deleted=%d", len(ids))
    return len(ids)


def _set_audit_context(
    db: Session,
    *,
    workspace_id: UUID | None = None,
    user_id: UUID | None = None,
) -> None:
    """Point the transaction-local RLS context at one audit scope (or none)."""
    for name, value in (
        ("portfyl.workspace_id", workspace_id),
        ("portfyl.user_id", user_id),
    ):
        db.execute(
            text("SELECT set_config(:name, :value, true)"),
            {"name": name, "value": "" if value is None else str(value)},
        )


def _user_agent_filter():
    """SQL condition: the row carries at least one non-empty UA field."""
    return or_(*(
        AuditLog.event_metadata[key].as_string().is_not(None)
        for key in AUDIT_USER_AGENT_KEYS
    ))


def _strip_user_agents(
    db: Session, scope, cutoff: datetime, limit: int
) -> int:
    rows = list(db.scalars(
        select(AuditLog)
        .where(
            scope,
            AuditLog.action.in_(AUDIT_USER_AGENT_ACTIONS),
            AuditLog.created_at < cutoff,
            _user_agent_filter(),
        )
        .order_by(AuditLog.created_at, AuditLog.id)
        .limit(limit)
    ).all())
    for row in rows:
        metadata: dict[str, Any] = dict(row.event_metadata or {})
        for key in AUDIT_USER_AGENT_KEYS:
            metadata.pop(key, None)
        # A new dict, so the JSON column registers the change.
        row.event_metadata = metadata
    if rows:
        db.flush()
    return len(rows)


def purge_audit_user_agents(
    db: Session,
    *,
    now: datetime,
    older_than: timedelta = AUDIT_USER_AGENT_RETENTION,
    max_rows: int = DEFAULT_MAX_ROWS,
) -> int:
    """Remove the User-Agent from audit rows older than `older_than`.

    Only the UA key is removed from the row's metadata; the audit event itself
    (who, what, when) stays. Rows are never deleted. At most `max_rows` rows are
    changed per call. Returns that count; the caller commits.

    `audit_logs` is under forced row-level security: a workspace row is visible
    only with `portfyl.workspace_id` set and a personal row (no workspace, which
    is where session events live) only with `portfyl.user_id` set. On
    PostgreSQL this therefore walks every user and every active workspace and
    sets that context one at a time, like the other passes in
    `data_retention.py`; it resets the context before returning. Without RLS
    (the SQLite unit tests) a single unscoped query is used.
    """
    _check_bounds(max_rows)
    cutoff = now - older_than
    remaining = max_rows
    changed = 0

    if not _rls_enforced(db):
        changed = _strip_user_agents(db, true(), cutoff, remaining)
    else:
        try:
            # Workspace rows first: enumerate through the job-only policy.
            for workspace_id in _active_workspace_ids(db):
                if remaining <= 0:
                    break
                _set_audit_context(db, workspace_id=workspace_id)
                done = _strip_user_agents(
                    db, AuditLog.workspace_id == workspace_id, cutoff, remaining
                )
                changed += done
                remaining -= done
            # Personal rows: `users` has no RLS, so page through it by id.
            last_id: UUID | None = None
            while remaining > 0:
                query = select(User.id).order_by(User.id).limit(_USER_PAGE)
                if last_id is not None:
                    query = query.where(User.id > last_id)
                _set_audit_context(db)
                user_ids = list(db.scalars(query).all())
                if not user_ids:
                    break
                last_id = user_ids[-1]
                for user_id in user_ids:
                    if remaining <= 0:
                        break
                    _set_audit_context(db, user_id=user_id)
                    done = _strip_user_agents(
                        db,
                        (AuditLog.workspace_id.is_(None))
                        & (AuditLog.actor_user_id == user_id),
                        cutoff,
                        remaining,
                    )
                    changed += done
                    remaining -= done
        finally:
            _set_audit_context(db)

    if changed:
        logger.info("audit_user_agent_purge changed=%d", changed)
    return changed


def purge_beta_invites(
    db: Session,
    *,
    now: datetime,
    older_than: timedelta = BETA_INVITE_RETENTION,
    max_rows: int = DEFAULT_MAX_ROWS,
) -> int:
    """Delete `beta_invites` rows that ended more than `older_than` ago.

    When an invitation "ended" is read from the columns that already exist, so
    no migration is needed:

    * revoked (`status = 'revoked'` or `revoked_at` set, which the login treats
      the same): `revoked_at`, else `updated_at`;
    * expired unused (`status = 'invited'` with `expires_at` set): `expires_at`
      itself, the moment it stopped admitting anyone;
    * accepted (`status = 'accepted'`): `accepted_at`, else `updated_at`, and
      only when no user with that e-mail exists any more.

    An `invited` row that has not expired (or never expires) is never deleted.
    The accepted case has the extra condition because the cloud login
    (`beta_access.require_active_invite`) looks the invitation up on every
    sign-in: deleting the row of a person who still has an account would lock
    them out 30 days after their first login. Deleting a revoked or expired row
    changes nothing for the login, which denies a missing invitation too. An
    account deletion removes the invitation with the last workspace anyway
    (`account_deletion`), so this only sweeps rows that path did not reach.

    Oldest first, at most `max_rows` per call. Returns the number staged for
    deletion; the caller commits. `beta_invites` is a global table without RLS.
    """
    _check_bounds(max_rows)
    cutoff = now - older_than
    revoked = or_(BetaInvite.status == "revoked", BetaInvite.revoked_at.is_not(None))
    not_revoked = and_(BetaInvite.status != "revoked", BetaInvite.revoked_at.is_(None))
    has_account = exists().where(User.email == BetaInvite.email)

    age = case(
        (revoked, func.coalesce(BetaInvite.revoked_at, BetaInvite.updated_at)),
        (
            BetaInvite.status == "accepted",
            func.coalesce(BetaInvite.accepted_at, BetaInvite.updated_at),
        ),
        (
            and_(BetaInvite.status == "invited", BetaInvite.expires_at.is_not(None)),
            BetaInvite.expires_at,
        ),
        else_=None,
    )
    ended = or_(
        revoked,
        and_(not_revoked, BetaInvite.status == "accepted", ~has_account),
        and_(
            not_revoked,
            BetaInvite.status == "invited",
            BetaInvite.expires_at.is_not(None),
        ),
    )
    ids = list(db.scalars(
        select(BetaInvite.id)
        .where(ended, age < cutoff)
        .order_by(age, BetaInvite.id)
        .limit(max_rows)
    ).all())
    if not ids:
        return 0
    db.execute(delete(BetaInvite).where(BetaInvite.id.in_(ids)))
    logger.info("beta_invites_purge deleted=%d", len(ids))
    return len(ids)
