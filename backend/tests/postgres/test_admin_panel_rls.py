"""Admin panel metrics (backend/admin_metrics.py) under the real, RLS-forced
`portfyl_runtime` role.

The panel adds no policy, role or function: it reads tenant tables the way the
background jobs do (workspace enumeration through `portfyl.job_context`, then
one workspace scope at a time) and tables without RLS directly. These tests pin
that: both tenants are visible to the panel one workspace at a time, the job
flag is cleared after the enumeration, and an unscoped runtime session still
sees no tenant rows.

NOTE: written in the W10 wave and extended in the review fix wave, both without
a PostgreSQL container available; none of it was run yet (CHECK.md item
"Admin panel under real RLS")."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

import admin_metrics
from jobs import _set_job_workspace_context
from models import NotificationOutbox, StripeEvent, Subscription, Workspace
from routers import admin as admin_router

_SCOPE_SETTINGS = ("portfyl.job_context", "portfyl.workspace_id", "portfyl.user_id")


@pytest.fixture(autouse=True)
def _fresh_facts_cache():
    # The facts cache is per process; each test must walk for itself.
    admin_metrics.clear_facts_cache()
    yield
    admin_metrics.clear_facts_cache()


def _scope_settings(db: Session) -> dict[str, str | None]:
    return {
        key: db.execute(text("SELECT current_setting(:key, true)"), {"key": key}).scalar()
        for key in _SCOPE_SETTINGS
    }


def _assert_scope_cleared(db: Session) -> None:
    assert all(value in (None, "") for value in _scope_settings(db).values()), _scope_settings(db)


def test_an_unscoped_runtime_session_sees_no_tenant_rows(matrix_tenants, runtime_session: Session):
    assert runtime_session.scalars(select(Workspace)).all() == []
    assert runtime_session.scalars(select(Subscription)).all() == []


def test_the_panel_reads_every_workspace_one_scope_at_a_time(matrix_tenants, runtime_session: Session):
    now = datetime.now(timezone.utc)
    facts, truncated = admin_metrics.collect_workspace_facts(runtime_session, now)

    assert truncated is False
    assert {f.workspace_id for f in facts} == {matrix_tenants.alice.workspace_id, matrix_tenants.bob.workspace_id}
    assert all(f.plan in {"free", "investor", "pro"} for f in facts)
    # The enumeration flag does not stay on after the walk.
    flag = runtime_session.execute(text("SELECT current_setting('portfyl.job_context', true)")).scalar()
    assert flag in (None, "")


def test_overview_counts_both_tenants_and_the_user_list_is_masked(matrix_tenants, runtime_session: Session):
    now = datetime.now(timezone.utc)

    overview = admin_metrics.overview(runtime_session, now)
    assert overview["users"]["total"] == 2
    assert overview["workspaces"]["total"] == 2
    assert sum(overview["plans"]["distribution"].values()) == 2

    page = admin_metrics.users_page(runtime_session, 1, 25, now)
    assert page["total"] == 2
    assert {item["id"] for item in page["items"]} == {
        str(matrix_tenants.alice.user_id), str(matrix_tenants.bob.user_id),
    }
    for item in page["items"]:
        assert "***@" in item["email_masked"]
        assert "matrix" not in item["email_masked"]
        assert item["plan"] in {"free", "investor", "pro"}
    # The user and workspace scopes given while building the page are dropped.
    _assert_scope_cleared(runtime_session)


def test_each_workspaces_facts_contain_only_its_own_rows(matrix_tenants, runtime_session: Session):
    """The matrix seeds exactly one open sync run and one pending outbox row per
    tenant. Under one workspace's scope the panel must see that one, never the
    other tenant's, and RLS must hide the other tenant's rows outright."""
    now = datetime.now(timezone.utc)
    alice, bob = matrix_tenants.alice, matrix_tenants.bob

    _set_job_workspace_context(runtime_session, alice.workspace_id)
    alice_facts = admin_metrics.workspace_facts(runtime_session, alice.workspace_id, now)
    assert alice_facts.workspace_id == alice.workspace_id
    assert alice_facts.open_sync_runs == 1
    assert alice_facts.outbox_pending == 1
    assert alice_facts.outbox_failed == 0
    assert alice_facts.connections_needing_attention == 0
    # Alice's scope cannot reach Bob's rows even when asked for them by id.
    assert admin_metrics._count(
        runtime_session, NotificationOutbox, NotificationOutbox.workspace_id == bob.workspace_id,
    ) == 0
    assert runtime_session.scalar(
        select(func.count()).select_from(Workspace).where(Workspace.id == bob.workspace_id)
    ) == 0

    _set_job_workspace_context(runtime_session, bob.workspace_id)
    bob_facts = admin_metrics.workspace_facts(runtime_session, bob.workspace_id, now)
    assert bob_facts.workspace_id == bob.workspace_id
    assert bob_facts.open_sync_runs == 1
    assert bob_facts.outbox_pending == 1
    assert admin_metrics._count(
        runtime_session, NotificationOutbox, NotificationOutbox.workspace_id == alice.workspace_id,
    ) == 0

    # The walk reports the same per-tenant figures, each exactly once.
    facts, truncated = admin_metrics.collect_workspace_facts(runtime_session, now)
    by_workspace = {f.workspace_id: f for f in facts}
    assert truncated is False and len(facts) == 2 == len(by_workspace)
    for tenant in (alice, bob):
        assert by_workspace[tenant.workspace_id].open_sync_runs == 1
        assert by_workspace[tenant.workspace_id].outbox_pending == 1


def test_the_walk_leaves_no_scope_behind(matrix_tenants, runtime_session: Session):
    admin_metrics.collect_workspace_facts(runtime_session, datetime.now(timezone.utc))
    _assert_scope_cleared(runtime_session)
    # With nothing left set, tenant tables are invisible again under forced RLS.
    assert runtime_session.scalars(select(Workspace)).all() == []
    assert runtime_session.scalars(select(NotificationOutbox)).all() == []


@pytest.fixture
def failed_stripe_event(postgres_engine):
    event_id = f"evt_admin_rls_{uuid4().hex}"
    with Session(postgres_engine) as owner:
        owner.add(StripeEvent(stripe_event_id=event_id, event_type="x", status="failed"))
        owner.commit()
    try:
        yield event_id
    finally:
        with Session(postgres_engine) as owner:
            owner.execute(text("DELETE FROM stripe_events WHERE stripe_event_id = :id"), {"id": event_id})
            owner.commit()


def test_health_runs_under_the_runtime_role_with_only_the_grants_it_has(
    matrix_tenants, failed_stripe_event, runtime_session: Session,
):
    """health() reads job_runs, stripe_events, erasure_records (no RLS) and, per
    workspace, notification_outbox and broker_sync_runs (RLS) with the plain
    `portfyl_runtime` credential: a missing SELECT grant fails here."""
    now = datetime.now(timezone.utc)

    body = admin_metrics.health(runtime_session, now, job_max_ages={}, turnstile=None)

    assert body["database"] == {"status": "ok"}
    backlog = body["backlog"]
    assert backlog["stripe_events"]["failed"] >= 1  # the row seeded above
    assert backlog["erasure_records_pending_stripe"] >= 0
    # One pending outbox row and one open sync run per seeded tenant.
    assert backlog["notification_outbox"] == {"pending": 2, "failed": 0}
    assert backlog["broker_sync_runs_open"] == 2
    assert backlog["broker_connections_needing_attention"] == 0
    assert backlog["truncated"] is False
    assert "error" not in str(body).lower().replace("error_type", "")
    _assert_scope_cleared(runtime_session)
    assert runtime_session.scalars(select(NotificationOutbox)).all() == []


def test_first_value_under_the_runtime_role_clears_its_scope(matrix_tenants, runtime_session: Session):
    body = admin_metrics.first_value(runtime_session, datetime.now(timezone.utc))
    assert {w["window_days"] for w in body["windows"]} == {30, 90}
    assert body["truncated"] is False
    _assert_scope_cleared(runtime_session)


def test_the_statement_timeout_is_transaction_local_on_the_runtime_role(runtime_session: Session):
    admin_router.apply_statement_timeout(runtime_session)
    assert runtime_session.execute(text("SHOW statement_timeout")).scalar() == "15s"
