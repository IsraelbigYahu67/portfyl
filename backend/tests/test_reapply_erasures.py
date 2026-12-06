from __future__ import annotations

import importlib.util
import json
import sys
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event, false, func, select
from sqlalchemy import delete as sa_delete
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from models import (
    Base,
    ErasureRecord,
    Membership,
    Portfolio,
    Transaction,
    UsageCounter,
    UsageReservation,
    User,
    UserSetting,
    Workspace,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location(
    "reapply_erasures", REPO_ROOT / "deploy" / "reapply-erasures.py"
)
reapply_module = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = reapply_module
_SPEC.loader.exec_module(reapply_module)

reapply_erasures = reapply_module.reapply_erasures
main = reapply_module.main

SINCE = datetime(2026, 12, 6, 10, 0, tzinfo=timezone.utc)
AFTER = SINCE + timedelta(hours=1)
BEFORE = SINCE - timedelta(hours=1)
# Older than the script's one-hour safety margin before --since.
LONG_BEFORE = SINCE - timedelta(hours=3)


def _engine():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    return engine


@pytest.fixture()
def source():
    engine = _engine()
    yield engine
    engine.dispose()


@pytest.fixture()
def target():
    engine = _engine()
    yield engine
    engine.dispose()


def _seed_account(engine, *, workspaces: int = 1, with_children: bool = True):
    """One user owning `workspaces` workspaces; returns (user_id, [workspace_id])."""
    user_id = uuid.uuid4()
    workspace_ids = []
    with Session(engine) as db:
        db.add(User(id=user_id, email=f"{user_id}@example.invalid"))
        for index in range(workspaces):
            workspace_id = uuid.uuid4()
            workspace_ids.append(workspace_id)
            db.add(Workspace(id=workspace_id, name=f"ws{index}"))
            db.flush()
            db.add(Membership(user_id=user_id, workspace_id=workspace_id))
            if with_children:
                portfolio = Portfolio(workspace_id=workspace_id, name="main")
                db.add(portfolio)
                db.flush()
                db.add(
                    Transaction(
                        workspace_id=workspace_id,
                        portfolio_id=portfolio.id,
                        ticker="AAPL",
                        type="buy",
                        shares=1.0,
                        price=1.0,
                        date=date(2026, 1, 2),
                    )
                )
                counter = UsageCounter(
                    workspace_id=workspace_id,
                    metric="m",
                    period_start=BEFORE,
                    period_end=AFTER,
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
        db.add(UserSetting(user_id=user_id, key="lang", value="cs"))
        db.commit()
    return user_id, workspace_ids


def _record(
    engine,
    *,
    workspace_id,
    user_id=None,
    erased_at=AFTER,
    stripe_customer_id=None,
):
    record_id = uuid.uuid4()
    with Session(engine) as db:
        db.add(
            ErasureRecord(
                id=record_id,
                workspace_id=workspace_id,
                user_id=user_id,
                stripe_customer_id=stripe_customer_id,
                erased_at=erased_at,
            )
        )
        db.commit()
    return record_id


def _run(source_engine, target_engine, *, apply: bool, since: datetime = SINCE):
    with source_engine.connect() as src, target_engine.begin() as dst:
        return reapply_erasures(src, dst, since=since, apply=apply)


def _count(engine, model) -> int:
    with Session(engine) as db:
        return db.scalar(select(func.count()).select_from(model))


def test_reapply_deletes_workspace_and_user_erased_after_since(source, target):
    user_id, (workspace_id,) = _seed_account(target)
    _record(source, workspace_id=workspace_id, user_id=user_id)

    result = _run(source, target, apply=True)

    assert result == {
        "apply": True,
        "records": 1,
        "workspaces_deleted": 1,
        "users_deleted": 1,
    }
    for model in (
        Workspace,
        User,
        Membership,
        Portfolio,
        Transaction,
        UsageCounter,
        UsageReservation,
        UserSetting,
    ):
        assert _count(target, model) == 0, model.__name__


def test_reapply_deletes_only_workspace_when_user_id_null(source, target):
    user_id, (erased, kept) = _seed_account(target, workspaces=2)
    _record(source, workspace_id=erased, user_id=None)

    result = _run(source, target, apply=True)

    assert result["workspaces_deleted"] == 1
    assert result["users_deleted"] == 0
    with Session(target) as db:
        assert db.get(User, user_id) is not None
        assert db.get(Workspace, erased) is None
        assert db.get(Workspace, kept) is not None
        assert db.scalar(select(func.count()).select_from(Portfolio)) == 1


def test_reapply_ignores_records_before_since(source, target):
    user_id, (workspace_id,) = _seed_account(target)
    _record(source, workspace_id=workspace_id, user_id=user_id, erased_at=LONG_BEFORE)

    result = _run(source, target, apply=True)

    assert result["records"] == 0
    assert result["workspaces_deleted"] == 0
    assert result["users_deleted"] == 0
    assert _count(target, Workspace) == 1
    assert _count(target, User) == 1
    assert _count(target, ErasureRecord) == 0


def test_reapply_includes_records_within_margin_before_since(source, target):
    # A deletion that started 20 minutes before the restore point can have been
    # committed after it, so it exists in the restored branch.
    user_id, (workspace_id,) = _seed_account(target)
    _record(
        source,
        workspace_id=workspace_id,
        user_id=user_id,
        erased_at=SINCE - timedelta(minutes=20),
    )

    result = _run(source, target, apply=True)

    assert result["records"] == 1
    assert result["workspaces_deleted"] == 1
    assert result["users_deleted"] == 1
    assert _count(target, Workspace) == 0
    assert _count(target, User) == 0


def test_reapply_fails_and_rolls_back_when_rows_survive(source, target, monkeypatch):
    user_id, (workspace_id,) = _seed_account(target)
    _record(source, workspace_id=workspace_id, user_id=user_id)
    # Simulate a role that cannot see/delete the rows: every DELETE is a no-op.
    monkeypatch.setattr(
        reapply_module, "delete", lambda table: sa_delete(table).where(false())
    )

    with pytest.raises(reapply_module.ErasureIncompleteError):
        _run(source, target, apply=True)

    assert _count(target, Workspace) == 1
    assert _count(target, User) == 1
    assert _count(target, Portfolio) == 1
    # The record copy was part of the same transaction and is rolled back too.
    assert _count(target, ErasureRecord) == 0


def test_cli_reports_incomplete_erasure_with_exit_1(tmp_path, monkeypatch, capsys):
    source_file = tmp_path / "source.db"
    target_file = tmp_path / "target.db"
    for path in (source_file, target_file):
        engine = create_engine(f"sqlite:///{path.as_posix()}")
        Base.metadata.create_all(engine)
        engine.dispose()
    target_engine = create_engine(f"sqlite:///{target_file.as_posix()}")
    user_id, (workspace_id,) = _seed_account(target_engine)
    target_engine.dispose()
    source_engine = create_engine(f"sqlite:///{source_file.as_posix()}")
    _record(source_engine, workspace_id=workspace_id, user_id=user_id)
    source_engine.dispose()
    monkeypatch.setenv("OLD_PROD_URL", f"sqlite:///{source_file.as_posix()}")
    monkeypatch.setenv("RESTORE_DATABASE_URL", f"sqlite:///{target_file.as_posix()}")
    monkeypatch.setattr(
        reapply_module, "delete", lambda table: sa_delete(table).where(false())
    )

    code = main(
        [
            "--source-url-env", "OLD_PROD_URL",
            "--target-url-env", "RESTORE_DATABASE_URL",
            "--since", SINCE.isoformat(),
            "--apply",
        ]
    )

    captured = capsys.readouterr()
    assert code == 1
    assert captured.out == ""
    assert "rolled back" in captured.err
    check = create_engine(f"sqlite:///{target_file.as_posix()}")
    assert _count(check, Workspace) == 1
    check.dispose()


def test_reapply_dry_run_changes_nothing(source, target):
    user_id, (workspace_id,) = _seed_account(target)
    _record(source, workspace_id=workspace_id, user_id=user_id)

    result = _run(source, target, apply=False)

    assert result == {
        "apply": False,
        "records": 1,
        "workspaces_deleted": 1,
        "users_deleted": 1,
    }
    assert _count(target, Workspace) == 1
    assert _count(target, User) == 1
    assert _count(target, Portfolio) == 1
    assert _count(target, ErasureRecord) == 0


def test_reapply_is_idempotent(source, target):
    user_id, (workspace_id,) = _seed_account(target)
    _record(source, workspace_id=workspace_id, user_id=user_id)

    first = _run(source, target, apply=True)
    second = _run(source, target, apply=True)

    assert first["workspaces_deleted"] == 1
    assert second == {
        "apply": True,
        "records": 1,
        "workspaces_deleted": 0,
        "users_deleted": 0,
    }
    assert _count(target, ErasureRecord) == 1


def test_reapply_copies_pending_stripe_record_into_target(source, target):
    user_id, (workspace_id,) = _seed_account(target)
    record_id = _record(
        source,
        workspace_id=workspace_id,
        user_id=user_id,
        stripe_customer_id="cus_pending",
    )

    _run(source, target, apply=True)

    with Session(target) as db:
        copied = db.get(ErasureRecord, record_id)
        assert copied is not None
        assert copied.workspace_id == workspace_id
        assert copied.user_id == user_id
        assert copied.stripe_customer_id == "cus_pending"
        assert copied.stripe_customer_deleted_at is None
        assert copied.stripe_attempts == 0


def test_reapply_matches_by_id_not_email(source, target):
    # A different account that happens to be a fresh sign-up with the same
    # e-mail in the target must not be touched: only the UUIDs count.
    user_id, (workspace_id,) = _seed_account(target)
    other_user = uuid.uuid4()
    other_workspace = uuid.uuid4()
    _record(source, workspace_id=other_workspace, user_id=other_user)

    result = _run(source, target, apply=True)

    assert result["workspaces_deleted"] == 0
    assert result["users_deleted"] == 0
    assert _count(target, User) == 1
    assert _count(target, Workspace) == 1


def test_cli_rejects_naive_since(tmp_path, monkeypatch, capsys):
    # Two different URLs, so only the time-zone check can produce exit code 2.
    monkeypatch.setenv("OLD_PROD_URL", "sqlite://")
    monkeypatch.setenv("RESTORE_DATABASE_URL", f"sqlite:///{(tmp_path / 'target.db').as_posix()}")

    code = main(
        [
            "--source-url-env", "OLD_PROD_URL",
            "--target-url-env", "RESTORE_DATABASE_URL",
            "--since", "2026-12-06T10:00:00",
        ]
    )

    assert code == 2
    assert "time zone" in capsys.readouterr().err


def test_cli_dry_run_prints_one_json_line_without_personal_data(tmp_path, monkeypatch, capsys):
    source_file = tmp_path / "source.db"
    target_file = tmp_path / "target.db"
    for path in (source_file, target_file):
        engine = create_engine(f"sqlite:///{path.as_posix()}")
        Base.metadata.create_all(engine)
        engine.dispose()
    target_engine = create_engine(f"sqlite:///{target_file.as_posix()}")
    user_id, (workspace_id,) = _seed_account(target_engine)
    target_engine.dispose()
    source_engine = create_engine(f"sqlite:///{source_file.as_posix()}")
    _record(source_engine, workspace_id=workspace_id, user_id=user_id)
    source_engine.dispose()
    monkeypatch.setenv("OLD_PROD_URL", f"sqlite:///{source_file.as_posix()}")
    monkeypatch.setenv("RESTORE_DATABASE_URL", f"sqlite:///{target_file.as_posix()}")

    code = main(
        [
            "--source-url-env", "OLD_PROD_URL",
            "--target-url-env", "RESTORE_DATABASE_URL",
            "--since", SINCE.isoformat(),
        ]
    )

    out = capsys.readouterr().out
    assert code == 0
    assert len(out.strip().splitlines()) == 1
    assert json.loads(out) == {
        "apply": False,
        "records": 1,
        "since_margin_seconds": 3600,
        "workspaces_deleted": 1,
        "users_deleted": 1,
    }
    assert "example.invalid" not in out
