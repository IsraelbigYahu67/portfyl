"""Read-only operator metrics behind the cloud admin panel.

Everything here is computed from existing tables; nothing is written, nothing
leaves the process and no analytics vendor is involved.

Row-level security is NOT bypassed or weakened. Tenant tables are read the way
the background jobs read them (`jobs.py`, `billing_sync.py`):

* every active workspace is enumerated with `jobs._active_workspace_ids`
  (the SELECT-only `portfyl.job_context` policy of migration 0003);
* the session is then scoped to exactly one workspace at a time
  (`jobs._set_job_workspace_context`) and only that workspace's rows are read;
* a user's own membership is read under that user's own `portfyl.user_id`
  context, like `routers.auth._account_payload` does for the signed-in user;
* tables without RLS (`users`, `auth_sessions`, `job_runs`, `stripe_events`,
  `erasure_records`) are read directly.

The session passed in is a dedicated read-only one (`routers.admin`), never the
request session, and it is rolled back by its owner. No migration, role or
SECURITY DEFINER function is involved: if a figure cannot be had this way it is
not offered (see docs/superpowers/plans/2026-12-10-portfyl-w10-admin-panel.md).

Never returned: portfolio or transaction data, broker credentials or their
errors, full e-mail addresses, IP addresses, session tokens.
"""

from __future__ import annotations

import math
import os
import statistics
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from database import _RLS_CONTEXT_INFO_KEY, set_rls_context
from edition import Edition
from models import (
    AuditLog,
    AuthSession,
    BrokerConnection,
    BrokerSyncRun,
    ErasureRecord,
    JobRun,
    Membership,
    NotificationOutbox,
    StripeEvent,
    Subscription,
    User,
    Workspace,
)

# A hard stop for the per-workspace walk (about 15 queries per workspace); above
# it the figures say `truncated`.
MAX_WORKSPACES = 2000
# The walk's result is shared by every admin page and every admin for this long.
FACTS_CACHE_TTL_SECONDS = 60
MAX_PAGE_SIZE = 100
FIRST_VALUE_WINDOWS = (30, 90)
IMPORT_ACTION = "portfolio.import.committed"
OPEN_SYNC_STATES = ("pending", "fetching", "waiting_rate_limit", "finalizing")

FIRST_VALUE_DEFINITION = (
    "Time from workspace creation (created together with the account) to the "
    "earlier of the first committed file import and the first connected broker. "
    "Demo data does not count. Computed for workspaces created in the window; "
    "'never reached' means neither has happened yet."
)


def _utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _iso(value: datetime | None) -> str | None:
    value = _utc(value)
    return value.isoformat() if value else None


def mask_email(email: str | None) -> str:
    """First character of the local part plus the domain: `a***@example.com`."""
    if not email or "@" not in email:
        return "***"
    local, _, domain = email.rpartition("@")
    return f"{local[:1]}***@{domain}"


def _rls_enforced(db: Session) -> bool:
    return db.get_bind().dialect.name == "postgresql"


def _scope_to_user(db: Session, user_id: UUID) -> None:
    """Read one user's memberships under that user's own RLS context (no-op
    on SQLite, which has no RLS)."""
    if _rls_enforced(db):
        set_rls_context(db, user_id=user_id, workspace_id=None)


def clear_scope(db: Session) -> None:
    """Drop every RLS identity this session was given (workspace, user, job
    flag) so nothing after a walk can read under a leftover scope. The session
    is rolled back by its owner anyway; this keeps that from being the only
    thing between a scope and the next query. No-op on SQLite."""
    if not _rls_enforced(db):
        return
    db.info.pop(_RLS_CONTEXT_INFO_KEY, None)
    for key in ("portfyl.workspace_id", "portfyl.user_id", "portfyl.job_context"):
        db.execute(text("SELECT set_config(:key, '', true)"), {"key": key})


@dataclass(frozen=True)
class WorkspaceFacts:
    workspace_id: UUID
    created_at: datetime | None
    plan: str
    plan_source: str
    subscription_status: str | None
    trial_active: bool
    first_import_at: datetime | None
    first_broker_at: datetime | None
    outbox_pending: int
    outbox_failed: int
    open_sync_runs: int
    connections_needing_attention: int

    @property
    def first_value_at(self) -> datetime | None:
        moments = [m for m in (_utc(self.first_import_at), _utc(self.first_broker_at)) if m is not None]
        return min(moments) if moments else None


def workspace_facts(db: Session, workspace_id: UUID, now: datetime) -> WorkspaceFacts:
    """Facts of ONE workspace. The caller has already scoped `db` to it."""
    from entitlements import resolve_entitlements

    access = resolve_entitlements(
        db, edition=Edition.CLOUD, workspace_id=workspace_id, now=now, env=os.environ,
    )
    return WorkspaceFacts(
        workspace_id=workspace_id,
        created_at=db.scalar(select(Workspace.created_at).where(Workspace.id == workspace_id)),
        plan=access.plan.value,
        plan_source=access.source,
        subscription_status=db.scalar(
            select(Subscription.status).where(
                Subscription.workspace_id == workspace_id, Subscription.ended_at.is_(None),
            )
        ),
        trial_active=access.source == "trial",
        first_import_at=db.scalar(
            select(func.min(AuditLog.created_at)).where(
                AuditLog.workspace_id == workspace_id, AuditLog.action == IMPORT_ACTION,
            )
        ),
        # An aggregate only: the credential columns are never loaded.
        first_broker_at=db.scalar(
            select(func.min(BrokerConnection.created_at)).where(BrokerConnection.workspace_id == workspace_id)
        ),
        outbox_pending=_count(db, NotificationOutbox, NotificationOutbox.workspace_id == workspace_id,
                              NotificationOutbox.status.in_(("pending", "sending"))),
        outbox_failed=_count(db, NotificationOutbox, NotificationOutbox.workspace_id == workspace_id,
                             NotificationOutbox.status == "failed"),
        open_sync_runs=_count(db, BrokerSyncRun, BrokerSyncRun.workspace_id == workspace_id,
                              BrokerSyncRun.state.in_(OPEN_SYNC_STATES)),
        connections_needing_attention=_count(
            db, BrokerConnection, BrokerConnection.workspace_id == workspace_id,
            BrokerConnection.needs_attention.is_(True),
        ),
    )


def _count(db: Session, model, *conditions) -> int:
    return int(db.scalar(select(func.count()).select_from(model).where(*conditions)) or 0)


def collect_workspace_facts(db: Session, now: datetime) -> tuple[list[WorkspaceFacts], bool]:
    """Facts of every active workspace, one workspace scope at a time, and
    whether the list was cut at `MAX_WORKSPACES`."""
    from jobs import _active_workspace_ids, _set_job_workspace_context

    ids = _active_workspace_ids(db)
    truncated = len(ids) > MAX_WORKSPACES
    facts = []
    try:
        for workspace_id in ids[:MAX_WORKSPACES]:
            _set_job_workspace_context(db, workspace_id)
            facts.append(workspace_facts(db, workspace_id, now))
    finally:
        try:
            clear_scope(db)
        except Exception:  # an aborted transaction (statement timeout) has no scope left to clear
            pass
    return facts, truncated


# One walk per process serves overview, health and first-value (the page asks
# for all three at once) and every admin for FACTS_CACHE_TTL_SECONDS. The key is
# global on purpose: the figures are the same whoever asks, and the cache holds
# aggregates only, never rows. The lock is held across the walk so concurrent
# callers wait for the one walk instead of starting their own; a failed walk is
# not cached.
_monotonic = time.monotonic
_facts_lock = threading.Lock()
_facts_cache: tuple[float, tuple[WorkspaceFacts, ...], bool] | None = None


def clear_facts_cache() -> None:
    global _facts_cache
    with _facts_lock:
        _facts_cache = None


def cached_workspace_facts(db: Session, now: datetime) -> tuple[list[WorkspaceFacts], bool]:
    global _facts_cache
    with _facts_lock:
        cached = _facts_cache
        if cached is not None and _monotonic() - cached[0] < FACTS_CACHE_TTL_SECONDS:
            return list(cached[1]), cached[2]
        facts, truncated = collect_workspace_facts(db, now)
        _facts_cache = (_monotonic(), tuple(facts), truncated)
        return list(facts), truncated


# --- overview ------------------------------------------------------------------

def overview(db: Session, now: datetime) -> dict:
    facts, truncated = cached_workspace_facts(db, now)
    distribution = {"free": 0, "investor": 0, "pro": 0}
    sources: dict[str, int] = {}
    statuses: dict[str, int] = {}
    for fact in facts:
        distribution[fact.plan] = distribution.get(fact.plan, 0) + 1
        sources[fact.plan_source] = sources.get(fact.plan_source, 0) + 1
        if fact.subscription_status:
            statuses[fact.subscription_status] = statuses.get(fact.subscription_status, 0) + 1

    def users_since(days: int) -> int:
        return int(db.scalar(
            select(func.count()).select_from(User).where(User.created_at >= now - timedelta(days=days))
        ) or 0)

    return {
        "generated_at": now.isoformat(),
        "users": {
            "total": _count(db, User),
            "new_7d": users_since(7),
            "new_30d": users_since(30),
            "disabled": _count(db, User, User.disabled_at.is_not(None)),
        },
        "workspaces": {"total": len(facts), "truncated": truncated},
        "plans": {"distribution": distribution, "sources": sources, "subscription_status": statuses},
        "trials": {"active": sum(1 for f in facts if f.trial_active)},
    }


# --- users ---------------------------------------------------------------------

def users_page(db: Session, page: int, page_size: int, now: datetime) -> dict:
    page_size = max(1, min(page_size, MAX_PAGE_SIZE))
    page = max(1, page)
    total = _count(db, User)
    users = db.execute(
        select(User.id, User.email, User.email_verified_at, User.created_at, User.disabled_at)
        .order_by(User.created_at.desc(), User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    ids = [row.id for row in users]
    last_seen = dict(db.execute(
        select(AuthSession.user_id, func.max(AuthSession.last_seen_at))
        .where(AuthSession.user_id.in_(ids))
        .group_by(AuthSession.user_id)
    ).all()) if ids else {}

    from jobs import _set_job_workspace_context

    items = []
    for row in users:
        workspace_ids: list[UUID] = []
        _scope_to_user(db, row.id)
        workspace_ids = list(db.scalars(
            select(Membership.workspace_id)
            .where(Membership.user_id == row.id, Membership.status == "active")
            .order_by(Membership.created_at, Membership.id)
        ).all())
        plan = plan_source = None
        if workspace_ids:
            _set_job_workspace_context(db, workspace_ids[0])
            from entitlements import resolve_entitlements

            access = resolve_entitlements(
                db, edition=Edition.CLOUD, workspace_id=workspace_ids[0], now=now, env=os.environ,
            )
            plan, plan_source = access.plan.value, access.source
        items.append({
            "id": str(row.id),
            "email_masked": mask_email(row.email),
            "email_verified": row.email_verified_at is not None,
            "created_at": _iso(row.created_at),
            "disabled": row.disabled_at is not None,
            "plan": plan,
            "plan_source": plan_source,
            "last_seen_at": _iso(last_seen.get(row.id)),
        })
    clear_scope(db)
    return {"page": page, "page_size": page_size, "total": total, "items": items}


# --- health --------------------------------------------------------------------

def health(db: Session, now: datetime, *, job_max_ages: dict[str, timedelta], turnstile: dict | None) -> dict:
    """Subsystems, scheduled jobs and backlogs. The job freshness rule is the
    one `/health` uses (`main._JOB_MAX_AGES`, handed in by the router)."""
    import provider_health

    try:
        db.execute(text("SELECT 1"))
        database = {"status": "ok"}
    except Exception as exc:  # pragma: no cover - the database is what we ask
        return {"database": {"status": "error", "error_type": type(exc).__name__}}

    rows = {row.job_name: row for row in db.scalars(select(JobRun)).all()}
    jobs: dict[str, dict] = {}
    scheduler_ok = True
    for name in sorted(set(job_max_ages) | set(rows)):
        row = rows.get(name)
        max_age = job_max_ages.get(name)
        if row is None:
            jobs[name] = {"status": "missing", "last_success_at": None}
            scheduler_ok = scheduler_ok and max_age is None
            continue
        last = _utc(row.last_success_at)
        if max_age is None:
            status = "ok"
        else:
            status = "ok" if now - last <= max_age else "stale"
            scheduler_ok = scheduler_ok and status == "ok"
        jobs[name] = {
            "status": status,
            "last_success_at": last.isoformat(),
            "age_seconds": int((now - last).total_seconds()),
            "max_age_seconds": int(max_age.total_seconds()) if max_age else None,
        }

    facts, truncated = cached_workspace_facts(db, now)
    event_counts = dict(db.execute(
        select(StripeEvent.status, func.count()).group_by(StripeEvent.status)
    ).all())
    return {
        "generated_at": now.isoformat(),
        "database": database,
        "scheduler": {"status": "ok" if scheduler_ok else "degraded", "jobs": jobs},
        "providers": {name: provider_health.snapshot(name) for name in provider_health.PROVIDERS},
        "providers_note": "Recorded by the instance that answered; a fresh instance starts at unknown.",
        "turnstile": turnstile,
        "backlog": {
            "stripe_events": {
                key: int(event_counts.get(key, 0)) for key in ("received", "failed", "quarantined")
            },
            "erasure_records_pending_stripe": _count(
                db, ErasureRecord,
                ErasureRecord.stripe_customer_id.is_not(None),
                ErasureRecord.stripe_customer_deleted_at.is_(None),
            ),
            "notification_outbox": {
                "pending": sum(f.outbox_pending for f in facts),
                "failed": sum(f.outbox_failed for f in facts),
            },
            "broker_sync_runs_open": sum(f.open_sync_runs for f in facts),
            "broker_connections_needing_attention": sum(f.connections_needing_attention for f in facts),
            "truncated": truncated,
        },
    }


# --- time to first value (item 160) ----------------------------------------------

def _p90(sorted_values: list[float]) -> float:
    """Nearest-rank 90th percentile of an ascending list."""
    return sorted_values[max(0, math.ceil(0.9 * len(sorted_values)) - 1)]


def first_value_windows(facts: list[WorkspaceFacts], now: datetime) -> list[dict]:
    windows = []
    for days in FIRST_VALUE_WINDOWS:
        since = now - timedelta(days=days)
        cohort = [f for f in facts if f.created_at is not None and _utc(f.created_at) >= since]
        hours: list[float] = []
        for fact in cohort:
            reached = fact.first_value_at
            if reached is not None:
                hours.append(max(0.0, (reached - _utc(fact.created_at)).total_seconds() / 3600))
        hours.sort()
        windows.append({
            "window_days": days,
            "cohort": len(cohort),
            "reached": len(hours),
            "never_reached": len(cohort) - len(hours),
            "median_hours": round(statistics.median(hours), 1) if hours else None,
            "p90_hours": round(_p90(hours), 1) if hours else None,
        })
    return windows


def first_value(db: Session, now: datetime) -> dict:
    facts, truncated = cached_workspace_facts(db, now)
    return {
        "generated_at": now.isoformat(),
        "definition": FIRST_VALUE_DEFINITION,
        "windows": first_value_windows(facts, now),
        "truncated": truncated,
    }
