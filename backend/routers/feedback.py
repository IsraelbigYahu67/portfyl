"""In-app feedback (roadmap W10, item 185): `POST /api/feedback`.

Write-only for tenants. A user sends a category, a message and, optionally, the
page they were on; one `feedback_messages` row is stored for the caller's own
workspace and user and the answer is only `{ok, public_id}`. Nothing here reads
feedback back: the operator reads and triages it elsewhere, and only the operator
changes `status` (a tenant can neither send nor edit it).

The message is untrusted plain text. It is length-limited and stripped of control
characters here, stored as it is, never rendered as HTML anywhere, and kept out
of the audit log (which records only the category and the new row's public id).
"""

from __future__ import annotations

import unicodedata
from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, field_validator
from sqlalchemy.orm import Session

import rate_limit
from audit import record_audit_event
from database import get_db
from edition import Edition
from models import (
    FEEDBACK_MESSAGE_MAX_LENGTH,
    FEEDBACK_PAGE_PATH_MAX_LENGTH,
    FeedbackMessage,
)
from rate_limit import RateLimitRule
from tenancy import RequestContext, require_csrf

router = APIRouter(prefix="/feedback", tags=["feedback"])

# A code default, deliberately not in rate_limit's mandatory env table: the
# cloud image must not need a new variable for this. Per user, not per
# workspace, so one member cannot use up another's allowance.
FEEDBACK_RATE_LIMIT = RateLimitRule(name="feedback", limit=5, window_seconds=3600)

# Text the user types may contain line breaks and tabs; every other control
# character (NUL, escape, DEL, ...) is refused.
_ALLOWED_CONTROL = frozenset("\n\r\t")


def _has_control_characters(text: str, *, allowed: frozenset[str] = frozenset()) -> bool:
    return any(
        unicodedata.category(char) == "Cc" and char not in allowed for char in text
    )


class FeedbackPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: Literal["bug", "idea", "question", "other"]
    message: str
    page_path: str | None = None

    @field_validator("message")
    @classmethod
    def _message(cls, value: str) -> str:
        if _has_control_characters(value, allowed=_ALLOWED_CONTROL):
            raise ValueError("message contains control characters")
        value = value.replace("\r\n", "\n").replace("\r", "\n").strip()
        if not value:
            raise ValueError("message must not be empty")
        if len(value) > FEEDBACK_MESSAGE_MAX_LENGTH:
            raise ValueError(f"message must be at most {FEEDBACK_MESSAGE_MAX_LENGTH} characters")
        return value

    @field_validator("page_path")
    @classmethod
    def _page_path(cls, value: str | None) -> str | None:
        if value is None:
            return None
        # An in-app path only: must start with one "/" (a "//" would be a
        # scheme-relative URL), no control characters.
        if not value.startswith("/") or value.startswith("//"):
            raise ValueError("page_path must be an in-app path starting with /")
        if len(value) > FEEDBACK_PAGE_PATH_MAX_LENGTH:
            raise ValueError(
                f"page_path must be at most {FEEDBACK_PAGE_PATH_MAX_LENGTH} characters"
            )
        if _has_control_characters(value):
            raise ValueError("page_path contains control characters")
        return value


def feedback_rate_limit(
    request: Request,
    context: RequestContext = Depends(require_csrf),
) -> RequestContext:
    """At most FEEDBACK_RATE_LIMIT submissions per user and window. Depends on
    `require_csrf`, so a request that fails CSRF never uses up the allowance.
    Like every limiter rule it only runs in the cloud edition (the local
    edition has no limiter key) and uses the shared fixed-window buckets."""
    if request.app.state.portfyl_edition is Edition.CLOUD:
        rate_limit.consume_rate_limit(
            rule=FEEDBACK_RATE_LIMIT, identity=f"user:{context.user.id}"
        )
    return context


@router.post("", status_code=201)
def create_feedback(
    body: FeedbackPayload,
    db: Session = Depends(get_db),
    context: RequestContext = Depends(feedback_rate_limit),
) -> dict:
    # Read once: the commit below expires the context's ORM objects.
    workspace_id = context.workspace.id
    user_id = context.user.id

    row = FeedbackMessage(
        workspace_id=workspace_id,
        user_id=user_id,
        category=body.category,
        message=body.message,
        page_path=body.page_path,
        status="new",
    )
    db.add(row)
    db.flush()
    public_id = str(row.public_id)
    record_audit_event(
        db,
        actor_user_id=user_id,
        workspace_id=workspace_id,
        action="feedback.created",
        target_type="feedback",
        target_id=public_id,
        metadata={"category": body.category},
    )
    db.commit()
    return {"ok": True, "public_id": public_id}
