"""Cloud-only, read-only operator panel (`/api/admin/*`).

Rules, all enforced here:

* GET (and its HEAD twin) only. The routes are registered with exactly the
  methods the SPA catch-all of main.py has, so any other method answers 405 with
  the same `Allow: GET, HEAD` an unknown /api path gets, for everyone, and the
  panel's existence cannot be told apart by method.
* Only identities in `PORTFYL_ADMIN_USER_IDS` (backend/admin_access.py) whose
  session was created in the last 12 hours. Every other caller, signed in or
  not, whatever the reason, gets the same 404 as an unknown address, never 403,
  so the panel does not advertise itself.
* An admin is rate limited per user (`ADMIN_RATE_RULE`, no env var), the
  cross-workspace walk is shared for 60 s (admin_metrics.cached_workspace_facts)
  and the data session has a PostgreSQL statement timeout.
* Every view writes one `admin.view.<page>` audit row (actor and the admin's own
  workspace, metadata = page number and size only) and commits it before any
  data is read.
* The data comes from backend/admin_metrics.py on a dedicated read-only session
  with the job mechanism for cross-workspace reads; RLS is untouched.

The route resolves the request context itself (it calls
`tenancy.get_request_context`) because a missing or invalid session must also
answer 404 here instead of the 401 every other route gives; tests/
test_auth_coverage.py lists the routes for that reason. All handlers are plain
`def` (they run in the threadpool, never on the event loop).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

import admin_access
import admin_metrics
import rate_limit
from audit import record_audit_event
from database import SessionLocal, get_db
from rate_limit import RateLimitRule
from tenancy import RequestContext, RequestContextError, get_request_context

def _operation_id(route) -> str:
    # One route answers GET and HEAD; FastAPI's default id would repeat per method.
    return f"{route.name}_{'_'.join(sorted(m.lower() for m in route.methods))}"


router = APIRouter(prefix="/admin", tags=["admin"], generate_unique_id_function=_operation_id)

# A page load asks for up to four endpoints; 30 a minute leaves room for a few
# reloads and nothing for a loop. Built here, not in rate_limit's env-driven
# rule table, so the panel needs no new mandatory environment variable.
ADMIN_RATE_RULE = RateLimitRule(name="admin", limit=30, window_seconds=60)
# Longest any single statement of the cross-workspace walk may run (PostgreSQL).
ADMIN_STATEMENT_TIMEOUT_MS = 15_000

# GET and HEAD, like the SPA catch-all that answers unknown /api paths.
_READ_METHODS = ["GET", "HEAD"]


def require_admin(
    request: Request,
    db: Session = Depends(get_db),
    x_workspace_id: Annotated[str | None, Header(alias="X-Workspace-ID")] = None,
) -> RequestContext:
    try:
        context = get_request_context(request, db, x_workspace_id)
    except RequestContextError:
        raise HTTPException(status_code=404) from None
    if not admin_access.is_admin(context.user):
        raise HTTPException(status_code=404)
    if not admin_access.session_is_recent(context.session, _now()):
        raise HTTPException(status_code=404)
    # Only a real admin reaches this, so a stranger can neither burn the limit
    # nor tell from a 429 that the panel exists.
    rate_limit.consume_rate_limit(rule=ADMIN_RATE_RULE, identity=f"admin:{context.user.id}")
    return context


def apply_statement_timeout(db: Session) -> None:
    """`SET LOCAL statement_timeout` for this transaction. The data session never
    commits, so the whole walk runs inside it. A no-op off PostgreSQL."""
    if db.get_bind().dialect.name != "postgresql":
        return
    db.execute(text(f"SET LOCAL statement_timeout = {int(ADMIN_STATEMENT_TIMEOUT_MS)}"))


def get_admin_data_db():
    """A session of its own for the cross-workspace reads. It never writes: it
    is rolled back, not committed, when the request ends."""
    db = SessionLocal()
    try:
        apply_statement_timeout(db)
        yield db
    finally:
        db.rollback()
        db.close()


def _audit_view(db: Session, context: RequestContext, page: str, metadata: dict | None = None) -> None:
    record_audit_event(
        db,
        actor_user_id=context.user.id,
        workspace_id=context.workspace.id,
        action=f"admin.view.{page}",
        metadata=metadata or {},
    )
    db.commit()


def _now() -> datetime:
    return datetime.now(timezone.utc)


@router.api_route("/overview", methods=_READ_METHODS)
def admin_overview(
    context: RequestContext = Depends(require_admin),
    db: Session = Depends(get_db),
    data_db: Session = Depends(get_admin_data_db),
) -> dict:
    _audit_view(db, context, "overview")
    return admin_metrics.overview(data_db, _now())


@router.api_route("/users", methods=_READ_METHODS)
def admin_users(
    page: Annotated[int, Query(ge=1, le=100_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=admin_metrics.MAX_PAGE_SIZE)] = 25,
    context: RequestContext = Depends(require_admin),
    db: Session = Depends(get_db),
    data_db: Session = Depends(get_admin_data_db),
) -> dict:
    _audit_view(db, context, "users", {"page": page, "page_size": page_size})
    return admin_metrics.users_page(data_db, page, page_size, _now())


@router.api_route("/health", methods=_READ_METHODS)
def admin_health(
    request: Request,
    context: RequestContext = Depends(require_admin),
    db: Session = Depends(get_db),
    data_db: Session = Depends(get_admin_data_db),
) -> dict:
    _audit_view(db, context, "health")
    import turnstile

    config = getattr(request.app.state, "turnstile_config", None)
    return admin_metrics.health(
        data_db,
        _now(),
        job_max_ages=dict(getattr(request.app.state, "job_max_ages", {}) or {}),
        turnstile=turnstile.health_check(config) if config is not None else None,
    )


@router.api_route("/first-value", methods=_READ_METHODS)
def admin_first_value(
    context: RequestContext = Depends(require_admin),
    db: Session = Depends(get_db),
    data_db: Session = Depends(get_admin_data_db),
) -> dict:
    _audit_view(db, context, "first-value")
    return admin_metrics.first_value(data_db, _now())
