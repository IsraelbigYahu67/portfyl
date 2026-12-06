"""deploy/reapply-erasures.py against real PostgreSQL: forced RLS, RESTRICT
foreign keys and the role guard cannot be proven on SQLite."""

from __future__ import annotations

import importlib.util
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from models import (
    ErasureRecord,
    Membership,
    UsageCounter,
    UsageReservation,
    User,
    Workspace,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
_SPEC = importlib.util.spec_from_file_location(
    "reapply_erasures_pg", REPO_ROOT / "deploy" / "reapply-erasures.py"
)
reapply_module = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = reapply_module
_SPEC.loader.exec_module(reapply_module)

SINCE = datetime.now(timezone.utc) - timedelta(hours=2)


@pytest.fixture
def erased_account(postgres_engine):
    """A workspace with a usage counter + reservation, a membership and a user,
    and an erasure record for both (as the old production branch would hold)."""
    user_id, workspace_id, record_id = uuid4(), uuid4(), uuid4()
    now = datetime.now(timezone.utc)
    with Session(postgres_engine) as db:
        db.add(User(id=user_id, email=f"{user_id}@example.invalid"))
        db.add(Workspace(id=workspace_id, name="erased"))
        db.flush()
        db.add(Membership(user_id=user_id, workspace_id=workspace_id))
        counter = UsageCounter(
            workspace_id=workspace_id,
            metric="m",
            period_start=now,
            period_end=now + timedelta(days=30),
            used=1,
        )
        db.add(counter)
        db.flush()
        db.add(
            UsageReservation(
                workspace_id=workspace_id,
                counter_id=counter.id,
                metric="m",
                idempotency_key="k",
                amount=1,
            )
        )
        db.add(
            ErasureRecord(
                id=record_id,
                workspace_id=workspace_id,
                user_id=user_id,
                erased_at=now,
            )
        )
        db.commit()
    try:
        yield SimpleNamespace(user_id=user_id, workspace_id=workspace_id)
    finally:
        with Session(postgres_engine) as db:
            db.execute(text("DELETE FROM erasure_records WHERE id = :id"), {"id": record_id})
            db.execute(text("DELETE FROM workspaces WHERE id = :id"), {"id": workspace_id})
            db.execute(text("DELETE FROM users WHERE id = :id"), {"id": user_id})
            db.commit()


def _remaining(postgres_engine, account) -> dict[str, int]:
    with Session(postgres_engine) as db:
        def count(model, column, value):
            return db.scalar(select(func.count()).select_from(model).where(column == value))

        return {
            "workspaces": count(Workspace, Workspace.id, account.workspace_id),
            "users": count(User, User.id, account.user_id),
            "memberships": count(Membership, Membership.workspace_id, account.workspace_id),
            "counters": count(UsageCounter, UsageCounter.workspace_id, account.workspace_id),
            "reservations": count(
                UsageReservation, UsageReservation.workspace_id, account.workspace_id
            ),
        }


def test_apply_erases_workspace_and_user_and_is_idempotent(postgres_engine, erased_account):
    with postgres_engine.connect() as source, postgres_engine.begin() as target:
        first = reapply_module.reapply_erasures(source, target, since=SINCE, apply=True)

    assert first["workspaces_deleted"] == 1
    assert first["users_deleted"] == 1
    assert _remaining(postgres_engine, erased_account) == {
        "workspaces": 0,
        "users": 0,
        "memberships": 0,
        "counters": 0,
        "reservations": 0,
    }

    with postgres_engine.connect() as source, postgres_engine.begin() as target:
        second = reapply_module.reapply_erasures(source, target, since=SINCE, apply=True)

    assert second["records"] >= 1
    assert second["workspaces_deleted"] == 0
    assert second["users_deleted"] == 0


def test_runtime_role_target_is_refused_before_any_write(postgres_engine, erased_account):
    with postgres_engine.connect() as source:
        with postgres_engine.connect() as target:
            transaction = target.begin()
            target.execute(text("SET LOCAL ROLE portfyl_runtime"))
            try:
                with pytest.raises(reapply_module.TargetRoleError) as excinfo:
                    reapply_module.reapply_erasures(
                        source, target, since=SINCE, apply=True
                    )
            finally:
                transaction.rollback()

    assert "owner" in str(excinfo.value)
    assert _remaining(postgres_engine, erased_account) == {
        "workspaces": 1,
        "users": 1,
        "memberships": 1,
        "counters": 1,
        "reservations": 1,
    }
