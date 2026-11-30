"""Cloud-only referral API: the signed-in user's own link and counts.

The only route is read-only from the client's point of view. The user's code
is created on first use. The response holds counts and nothing else: never who
joined, never a rejected count or reason (see backend/referrals.py).
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

import referrals
import rate_limit
from database import get_db
from tenancy import RequestContext, get_request_context


router = APIRouter(prefix="/referrals", tags=["referrals"])


def _client_ip(request: Request) -> str | None:
    # Trusted only after the cloud API gate has validated the header; a request
    # that reaches here without one (tests, a bare harness) simply has no IP.
    try:
        return rate_limit.client_ip(request)
    except rate_limit.InvalidClientIp:
        return None


@router.get("/me")
def my_referral(
    request: Request,
    context: RequestContext = Depends(get_request_context),
    db: Session = Depends(get_db),
) -> dict:
    """`{"enabled": false}` while the program is off; otherwise the user's
    code, link, counts, rewards waiting to be applied and the yearly limit.
    Plain `def`: it runs in the threadpool, never on the event loop."""
    if not referrals.referrals_enabled():
        return {"enabled": False}
    user_id = context.user.id
    code = referrals.get_or_create_code(
        db,
        user_id=user_id,
        email=context.user.email,
        workspace_id=context.workspace.id,
        client_ip=_client_ip(request),
        now=datetime.now(timezone.utc),
    )
    payload = {
        "enabled": True,
        "code": code,
        "link": referrals.link_for(code),
        "counts": referrals.referral_counts(db, user_id),
        "pending_rewards": referrals.pending_reward_count(db, user_id),
        "limit_per_year": referrals.MAX_REWARDS_PER_YEAR,
    }
    db.commit()
    return payload
