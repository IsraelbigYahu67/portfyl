"""Cloud-only, read-only operator panel (`/api/admin/*`).

Rules, all enforced here:

* GET only. No other method is routed, so any other method is 405.
* Only identities in `PORTFYL_ADMIN_USER_IDS` (backend/admin_access.py). Every
  other caller, signed in or not, whatever the reason, gets the same 404 as an
  unknown address, never 403, so the panel does not advertise itself.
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
from sqlalchemy.orm import Session

import admin_access
import admin_metrics
from audit import record_audit_event
from database import SessionLocal, get_db
from tenancy import RequestContext, RequestContextError, get_request_context

router = APIRouter(prefix="/admin", tags=["admin"])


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
    return context


def get_admin_data_db():
    """A session of its own for the cross-workspace reads. It never writes: it
    is rolled back, not committed, when the request ends."""
    db = SessionLocal()
    try:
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


@router.get("/overview")
def admin_overview(
    context: RequestContext = Depends(require_admin),
    db: Session = Depends(get_db),
    data_db: Session = Depends(get_admin_data_db),
) -> dict:
    _audit_view(db, context, "overview")
    return admin_metrics.overview(data_db, _now())


@router.get("/users")
def admin_users(
    page: Annotated[int, Query(ge=1, le=100_000)] = 1,
    page_size: Annotated[int, Query(ge=1, le=admin_metrics.MAX_PAGE_SIZE)] = 25,
    context: RequestContext = Depends(require_admin),
    db: Session = Depends(get_db),
    data_db: Session = Depends(get_admin_data_db),
) -> dict:
    _audit_view(db, context, "users", {"page": page, "page_size": page_size})
    return admin_metrics.users_page(data_db, page, page_size, _now())


@router.get("/health")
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


@router.get("/first-value")
def admin_first_value(
    context: RequestContext = Depends(require_admin),
    db: Session = Depends(get_db),
    data_db: Session = Depends(get_admin_data_db),
) -> dict:
    _audit_view(db, context, "first-value")
    return admin_metrics.first_value(data_db, _now())
