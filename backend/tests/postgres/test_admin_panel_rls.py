"""Admin panel metrics (backend/admin_metrics.py) under the real, RLS-forced
`portfyl_runtime` role.

The panel adds no policy, role or function: it reads tenant tables the way the
background jobs do (workspace enumeration through `portfyl.job_context`, then
one workspace scope at a time) and tables without RLS directly. These tests pin
that: both tenants are visible to the panel one workspace at a time, the job
flag is cleared after the enumeration, and an unscoped runtime session still
sees no tenant rows.

NOTE: written in the W10 wave without a PostgreSQL container available; it was
not run there (CHECK.md item "Admin panel under real RLS")."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select, text
from sqlalchemy.orm import Session

import admin_metrics
from models import Subscription, Workspace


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
