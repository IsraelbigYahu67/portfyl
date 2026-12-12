"""Regression: Trading 212 auto-sync must survive the commit inside the real
`routers.broker.sync_transactions`.

`broker_autosync_pass` calls that route function directly, on a plain job
session. The job's RLS context (`portfyl.workspace_id`) is transaction-local,
and `sync_transactions` commits mid-function and then reads `history_run`
again. Before the fix the commit dropped the context, the refresh of the
expired `history_run` ran in a new transaction with no workspace, forced RLS
returned zero rows, and SQLAlchemy raised ObjectDeletedError. The pass stored
that text in `conn.last_error` and, after five failures, switched auto-sync
off. The older isolation tests replace `sync_transactions` with a fake, so
nothing exercised this path.

Only the outbound Trading 212 HTTP calls are mocked here; the route function,
the commit and the RLS-forced `portfyl_runtime` role are real.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from unittest.mock import patch

from sqlalchemy import Engine, select, text
from sqlalchemy.orm import Session

import t212_sync
from jobs import (
    _set_job_workspace_context,
    autosync_all_workspaces,
    broker_autosync_pass,
)
from models import BrokerConnection, BrokerSyncRun, Portfolio
from tests.postgres.test_job_workspace_isolation import (  # noqa: F401  (fixtures)
    _owner_session,
    runtime_job_session,
    single_workspace,
    workspace_pair,
)


def _snapshot() -> t212_sync.SnapshotResult:
    return t212_sync.SnapshotResult(
        summary={
            "id": 4242,
            "cash": {"availableToTrade": 10, "inPies": 0, "reservedForOrders": 0},
            "currency": "CZK",
            "investments": {},
            "totalValue": 10,
        },
        summary_error=None,
        positions=[],
        positions_error=None,
    )


def _seed_connection(postgres_engine: Engine, ws, pf) -> int:
    with _owner_session(postgres_engine) as db:
        conn = BrokerConnection(
            workspace_id=ws.id, portfolio_id=pf.id, broker="trading212",
            api_key="k" * 20, api_secret="", environment="live", auto_sync=True,
        )
        db.add(conn)
        db.commit()
        return conn.id


def test_t212_autosync_runs_the_real_sync_route_under_forced_rls(
    postgres_engine: Engine, single_workspace, runtime_job_session: Session,
):
    ws, pf = single_workspace
    conn_id = _seed_connection(postgres_engine, ws, pf)

    # The *_all_workspaces entry points scope the session to the workspace
    # before handing it to the pass; do the same here.
    _set_job_workspace_context(runtime_job_session, ws.id)
    with patch("t212_sync.fetch_snapshot", return_value=_snapshot()):
        results = asyncio.run(broker_autosync_pass(runtime_job_session, ws.id))

    assert [(r["broker"], r["ok"]) for r in results] == [("trading212", True)], results

    with _owner_session(postgres_engine) as db:
        conn = db.get(BrokerConnection, conn_id)
        assert conn.consecutive_failures == 0
        assert conn.last_error is None
        assert conn.needs_attention is False
        assert conn.auto_sync is True
        runs = db.scalars(
            select(BrokerSyncRun).where(BrokerSyncRun.connection_id == conn_id)
        ).all()
        assert len(runs) == 1


def test_t212_autosync_tick_over_all_workspaces_does_not_fail_the_connection(
    postgres_engine: Engine, single_workspace, runtime_job_session: Session,
):
    """Same path through the entry point the Cloud Scheduler job drives."""
    ws, pf = single_workspace
    conn_id = _seed_connection(postgres_engine, ws, pf)

    with patch("t212_sync.fetch_snapshot", return_value=_snapshot()):
        asyncio.run(autosync_all_workspaces(
            runtime_job_session, now=datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc),
        ))

    with _owner_session(postgres_engine) as db:
        conn = db.get(BrokerConnection, conn_id)
        assert conn.consecutive_failures == 0
        assert conn.last_error is None
        assert db.scalars(
            select(BrokerSyncRun).where(BrokerSyncRun.connection_id == conn_id)
        ).all()


# ---------------------------------------------------------------------------
# Isolation: remembering the workspace across commits must not leak it.
# ---------------------------------------------------------------------------


def _visible_portfolio_ids(db: Session) -> set[int]:
    return set(db.scalars(select(Portfolio.id)).all())


def test_job_context_survives_a_commit_but_is_replaced_by_the_next_workspace(
    workspace_pair, runtime_job_session: Session,
):
    (ws_a, pf_a), (ws_b, pf_b) = workspace_pair
    db = runtime_job_session

    _set_job_workspace_context(db, ws_a.id)
    assert _visible_portfolio_ids(db) == {pf_a.id}
    db.commit()  # transaction boundary: the context must come back by itself
    assert _visible_portfolio_ids(db) == {pf_a.id}

    # Moving on to the next workspace replaces the remembered one: after
    # another real transaction boundary only B is visible, never A.
    _set_job_workspace_context(db, ws_b.id)
    assert _visible_portfolio_ids(db) == {pf_b.id}
    db.commit()
    assert _visible_portfolio_ids(db) == {pf_b.id}
    db.rollback()
    assert _visible_portfolio_ids(db) == {pf_b.id}


def test_job_context_is_gone_once_the_pass_clears_it(
    workspace_pair, runtime_job_session: Session,
):
    from jobs import clear_job_workspace_context

    (ws_a, pf_a), _ = workspace_pair
    db = runtime_job_session

    _set_job_workspace_context(db, ws_a.id)
    assert _visible_portfolio_ids(db) == {pf_a.id}

    clear_job_workspace_context(db)
    db.commit()
    # No remembered workspace: the next transaction sees no tenant rows at all.
    assert _visible_portfolio_ids(db) == set()
    assert db.execute(
        text("SELECT current_setting('portfyl.workspace_id', true)")
    ).scalar() in (None, "")
    # The job context only ever carries a workspace, never a user.
    assert db.execute(
        text("SELECT current_setting('portfyl.user_id', true)")
    ).scalar() in (None, "")
