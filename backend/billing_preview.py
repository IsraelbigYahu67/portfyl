"""What a downgrade takes away, shown to the owner before they confirm it.

Mirrors the enforcement in ``entitlements.py``: a capability is lost when the
target plan's minimum tier is above it, and a countable resource (portfolios,
watchlists, alerts, broker connections) beyond the target plan's limit becomes
read-only, oldest first staying editable (``require_writable_resource`` /
``require_writable_broker``). Nothing is deleted. Read-only: it changes nothing.
"""

from __future__ import annotations

import os
from typing import Mapping
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models import BrokerConnection, Portfolio, PriceAlert, Watchlist
from plans import MINIMUM_PLAN, PlanTier, plan_allows, plan_limits

# resource name (a PlanLimits field) -> model counted per workspace
_READ_ONLY_RESOURCES = (
    ("portfolios", Portfolio),
    ("watchlists", Watchlist),
    ("alerts", PriceAlert),
    ("broker_connections", BrokerConnection),
)

_RANK = {PlanTier.FREE: 0, PlanTier.INVESTOR: 1, PlanTier.PRO: 2}


def downgrade_preview(
    db: Session,
    *,
    workspace_id: UUID,
    current_plan: PlanTier,
    target_plan: PlanTier,
    env: Mapping[str, str] | None = None,
) -> dict:
    """Capabilities lost and resources turning read-only when the workspace
    moves from ``current_plan`` to ``target_plan``. Both lists are empty when
    the target is not lower than the current plan."""
    payload: dict = {
        "current_plan": current_plan.value,
        "target_plan": target_plan.value,
        "lost_capabilities": [],
        "read_only": [],
    }
    if _RANK[target_plan] >= _RANK[current_plan]:
        return payload

    payload["lost_capabilities"] = sorted(
        capability
        for capability in MINIMUM_PLAN
        if plan_allows(current_plan, capability) and not plan_allows(target_plan, capability)
    )
    limits = plan_limits(os.environ if env is None else env)[target_plan]
    for resource, model in _READ_ONLY_RESOURCES:
        limit = getattr(limits, resource)
        if limit is None:
            continue
        used = db.scalar(
            select(func.count()).select_from(model).where(model.workspace_id == workspace_id)
        ) or 0
        if used > limit:
            payload["read_only"].append({
                "resource": resource,
                "limit": limit,
                "used": used,
                "read_only_count": used - limit,
            })
    return payload
