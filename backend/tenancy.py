"""Trusted request, workspace, and portfolio authorization dependencies."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from auth import (
    csrf_matches,
    csrf_matches_derived,
    resolve_session,
    session_token_from_request,
)
from database import get_db, release_connection, set_rls_context
from models import AuthSession, Membership, Portfolio, User, Workspace
from portfolio_activation import pending_portfolio


class RequestContextError(Exception):
    def __init__(self, status_code: int, code: str):
        super().__init__(code)
        self.status_code = status_code
        self.code = code


def request_context_error_handler(
    _request: Request,
    exc: RequestContextError,
) -> JSONResponse:
    return JSONResponse({"code": exc.code}, status_code=exc.status_code)


@dataclass(frozen=True)
class RequestContext:
    user: User
    workspace: Workspace
    membership: Membership
    session: AuthSession


def _load_workspace(
    db: Session,
    user_id: UUID,
    membership: Membership,
) -> Workspace | None:
    set_rls_context(
        db,
        user_id=user_id,
        workspace_id=membership.workspace_id,
    )
    return db.scalar(
        select(Workspace).where(
            Workspace.id == membership.workspace_id,
            Workspace.archived_at.is_(None),
        )
    )


def get_request_context(
    request: Request,
    db: Session = Depends(get_db),
    x_workspace_id: Annotated[
        str | None,
        Header(alias="X-Workspace-ID"),
    ] = None,
) -> RequestContext:
    auth_session = resolve_session(db, session_token_from_request(request))
    if auth_session is None:
        raise RequestContextError(401, "authentication_required")

    user = db.get(User, auth_session.user_id)
    if user is None or user.disabled_at is not None:
        raise RequestContextError(401, "authentication_required")

    set_rls_context(db, user_id=user.id, workspace_id=None)
    memberships = db.scalars(
        select(Membership)
        .where(
            Membership.user_id == user.id,
            Membership.status == "active",
        )
        .order_by(Membership.created_at, Membership.id)
    ).all()

    requested_workspace = (x_workspace_id or "").strip()
    available = []
    for membership in memberships:
        candidate = _load_workspace(
            db,
            user_id=user.id,
            membership=membership,
        )
        if candidate is not None:
            available.append((membership, candidate))

    selected_membership: Membership | None = None
    workspace: Workspace | None = None
    if requested_workspace:
        try:
            requested_public_id = UUID(requested_workspace)
        except ValueError as exc:
            raise RequestContextError(404, "resource_not_found") from exc
        for membership, candidate in available:
            if candidate.public_id == requested_public_id:
                selected_membership = membership
                workspace = candidate
                break
        if workspace is None:
            raise RequestContextError(404, "resource_not_found")
    else:
        if len(available) > 1:
            raise RequestContextError(400, "workspace_required")
        if not available:
            raise RequestContextError(404, "resource_not_found")
        selected_membership, workspace = available[0]

    set_rls_context(db, user_id=user.id, workspace_id=workspace.id)
    # Authentication is done: commit its own write (the throttled last-seen
    # touch) and hand the connection back, so the route starts with a clean
    # session that market-data calls can release again before waiting on
    # Yahoo. The RLS identity is re-applied on the route's first query.
    release_connection(db, commit_pending=True)
    return RequestContext(
        user=user,
        workspace=workspace,
        membership=selected_membership,
        session=auth_session,
    )


def require_csrf(
    request: Request,
    context: RequestContext = Depends(get_request_context),
) -> RequestContext:
    if not csrf_matches(
        context.session,
        session_token_from_request(request),
        request.headers.get("X-CSRF-Token"),
    ):
        raise RequestContextError(403, "csrf_failed")
    return context


_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def csrf_guard(request: Request, db: Session = Depends(get_db)) -> None:
    """Router-level CSRF check for every state-changing /api request.

    Safe methods and requests without a session cookie pass through (the route
    answers the latter with 401). Otherwise the X-CSRF-Token header must equal
    the token derived from the cookie; only on a mismatch is the session looked
    up, to honour a pre-deploy random token (legacy branch in csrf_matches). A
    cookie that names no live session also passes: the route's own
    authentication turns it into 401, not a misleading 403.
    """
    if request.method in _SAFE_METHODS:
        return
    raw_session_token = session_token_from_request(request)
    if not raw_session_token:
        return
    header_token = request.headers.get("X-CSRF-Token")
    if csrf_matches_derived(raw_session_token, header_token):
        return
    session = resolve_session(db, raw_session_token)
    if session is None:
        return
    if csrf_matches(session, raw_session_token, header_token):
        return
    raise RequestContextError(403, "csrf_failed")


COMBINED_PORTFOLIO_ID = "all"
"""`portfolio_id=all`: every active portfolio of the workspace, read-only."""

_UUID_ADAPTER = TypeAdapter(UUID)


def _parse_portfolio_id(raw: str | UUID | None) -> UUID | None:
    """Turn the `portfolio_id` query value into a UUID.

    The parameter is a plain string (so the sentinel `all` can reach the
    dependency), which means FastAPI no longer validates it as a UUID. Garbage
    is therefore answered here with the very same 422 that FastAPI's own
    `UUID` query validation gave before.
    """
    if raw is None or isinstance(raw, UUID):
        return raw
    try:
        return _UUID_ADAPTER.validate_python(raw)
    except ValidationError as exc:
        raise RequestValidationError([
            {**error, "loc": ("query", "portfolio_id")}
            for error in exc.errors(include_url=False)
        ]) from exc


def require_portfolio(
    portfolio_id: str | None = Query(None),
    context: RequestContext = Depends(get_request_context),
    db: Session = Depends(get_db),
) -> Portfolio:
    """The one portfolio a request acts on. Refuses the combined sentinel.

    Every write, and every read that has not been taught the combined view,
    depends on this, so a request saying `portfolio_id=all` is answered with
    400 and never silently lands in the default portfolio.
    """
    if portfolio_id == COMBINED_PORTFOLIO_ID:
        raise RequestContextError(400, "combined_view_unsupported")
    return _resolve_portfolio(db, context, _parse_portfolio_id(portfolio_id))


def _resolve_portfolio(
    db: Session,
    context: RequestContext,
    portfolio_id: UUID | None,
) -> Portfolio:
    query = select(Portfolio).where(
        Portfolio.workspace_id == context.workspace.id,
    )
    if portfolio_id is not None:
        portfolio = db.scalar(query.where(Portfolio.public_id == portfolio_id))
    else:
        portfolio = db.scalar(
            query.where(Portfolio.is_default.is_(True)).order_by(
                Portfolio.created_at,
                Portfolio.id,
            )
        )
        if portfolio is None:
            portfolio = db.scalar(query.order_by(Portfolio.created_at, Portfolio.id))
    if portfolio is None:
        raise RequestContextError(404, "resource_not_found")
    return portfolio


@dataclass(frozen=True)
class PortfolioScope:
    """The portfolios a read request covers: one, or all active ones."""

    portfolios: tuple[Portfolio, ...]
    workspace_id: UUID
    is_combined: bool

    @property
    def ids(self) -> tuple[int, ...]:
        return tuple(portfolio.id for portfolio in self.portfolios)

    @property
    def single(self) -> Portfolio | None:
        """The portfolio when the scope is one portfolio, else None."""
        if self.is_combined:
            return None
        return self.portfolios[0]


def require_portfolio_scope(
    portfolio_id: str | None = Query(None),
    context: RequestContext = Depends(get_request_context),
    db: Session = Depends(get_db),
) -> PortfolioScope:
    """Like `require_portfolio`, but `portfolio_id=all` is accepted.

    `all` means every portfolio of the caller's workspace except one still
    waiting for its first import (`portfolio_activation.pending_portfolio`).
    Only read endpoints may use this; anything that writes keeps
    `require_portfolio`. The workspace predicate is mandatory even though RLS
    is forced: it is the application layer of the two-layer isolation rule.
    """
    if portfolio_id != COMBINED_PORTFOLIO_ID:
        portfolio = _resolve_portfolio(db, context, _parse_portfolio_id(portfolio_id))
        return PortfolioScope((portfolio,), context.workspace.id, False)

    workspace_id = context.workspace.id
    portfolios = list(db.scalars(
        select(Portfolio)
        .where(Portfolio.workspace_id == workspace_id)
        .order_by(Portfolio.is_default.desc(), Portfolio.created_at, Portfolio.id)
    ))
    pending = pending_portfolio(db, workspace_id)
    if pending is not None:
        portfolios = [p for p in portfolios if p.id != pending.id]
    if not portfolios:
        raise RequestContextError(404, "resource_not_found")
    return PortfolioScope(tuple(portfolios), workspace_id, True)
