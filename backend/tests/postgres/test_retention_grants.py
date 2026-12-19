"""Migration 0034: the runtime role can run the two retention passes, no more.

Every statement runs as the real `portfyl_runtime` role (NOBYPASSRLS, not the
table owner) against forced row-level security, which SQLite cannot prove:

* `DELETE` on `stripe_events` (global table) lets `retention.purge_stripe_events`
  remove receipts (any status) older than 90 days;
* `UPDATE (metadata)` on `audit_logs` lets `retention.purge_audit_user_agents`
  strip the User-Agent from old audit rows, through the forced policy, for
  workspace rows and personal (no workspace) rows alike;
* the grant is column-level: the role still cannot rewrite who/what/when of an
  audit event or delete an audit row.

Fixture-ordering note: `matrix_tenants` must come before `runtime_session` in
every signature (see test_runtime_role.py).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

import retention
from database import set_rls_context
from models import AuditLog, StripeEvent
from tests.postgres.conftest import MatrixTenants, TenantContext

NOW = datetime(2026, 12, 6, 3, 0, tzinfo=timezone.utc)
OLD = NOW - timedelta(days=200)
UA = "Chrome 131 / Windows"


def _stripe_ids(session: Session) -> set[str]:
    return set(session.scalars(select(StripeEvent.stripe_event_id)).all())


def test_runtime_role_can_purge_old_finished_stripe_events(
    matrix_tenants: MatrixTenants, runtime_session: Session,
):
    runtime_session.add_all([
        StripeEvent(
            stripe_event_id="evt_old_done", event_type="invoice.paid",
            status="processed", received_at=OLD, processed_at=OLD,
        ),
        StripeEvent(
            stripe_event_id="evt_old_ignored", event_type="ping",
            status="ignored", received_at=OLD,
        ),
        StripeEvent(
            stripe_event_id="evt_recent_done", event_type="invoice.paid",
            status="processed", received_at=NOW, processed_at=NOW,
        ),
        StripeEvent(
            stripe_event_id="evt_old_failed", event_type="invoice.paid",
            status="failed", received_at=OLD,
        ),
        StripeEvent(
            stripe_event_id="evt_young_failed", event_type="invoice.paid",
            status="failed", received_at=NOW - timedelta(days=30),
        ),
    ])
    runtime_session.flush()

    deleted = retention.purge_stripe_events(runtime_session, now=NOW)

    # Every status goes once it is past 90 days; a younger failed row stays.
    assert deleted == 3
    assert _stripe_ids(runtime_session) == {"evt_recent_done", "evt_young_failed"}


def _add_audit(
    session: Session, tenant: TenantContext, *, personal: bool, created_at: datetime,
    action: str = "auth.session.created",
) -> None:
    """Insert one row as the runtime role, through the forced policy."""
    set_rls_context(
        session, tenant.user_id, None if personal else tenant.workspace_id
    )
    session.add(AuditLog(
        actor_user_id=tenant.user_id,
        workspace_id=None if personal else tenant.workspace_id,
        action=action,
        event_metadata={"user_agent": UA, "auth_provider": "password"},
        created_at=created_at,
    ))
    session.flush()


def _metadata_of(
    session: Session, tenant: TenantContext, *, personal: bool, created_at: datetime,
) -> dict:
    set_rls_context(
        session, tenant.user_id, None if personal else tenant.workspace_id
    )
    return session.execute(
        text(
            "SELECT metadata FROM audit_logs "
            "WHERE actor_user_id = :user AND created_at = :at "
            "AND (workspace_id IS NULL) = :personal"
        ),
        {"user": tenant.user_id, "at": created_at, "personal": personal},
    ).scalar_one()


def test_runtime_role_strips_user_agents_under_forced_rls(
    matrix_tenants: MatrixTenants, runtime_session: Session,
):
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    recent = NOW - timedelta(days=5)
    _add_audit(runtime_session, alice, personal=True, created_at=OLD)
    _add_audit(runtime_session, alice, personal=False, created_at=OLD)
    _add_audit(runtime_session, bob, personal=False, created_at=OLD)
    _add_audit(runtime_session, alice, personal=True, created_at=recent)

    changed = retention.purge_audit_user_agents(runtime_session, now=NOW)

    assert changed == 3
    # The row survives and keeps every other key; only the UA is gone.
    for tenant, personal in ((alice, True), (alice, False), (bob, False)):
        metadata = _metadata_of(
            runtime_session, tenant, personal=personal, created_at=OLD
        )
        assert metadata == {"auth_provider": "password"}
    # A row inside the 90 days is untouched.
    assert _metadata_of(
        runtime_session, alice, personal=True, created_at=recent
    ) == {"user_agent": UA, "auth_provider": "password"}


def test_runtime_role_still_cannot_rewrite_or_delete_audit_rows(
    matrix_tenants: MatrixTenants, runtime_session: Session,
):
    alice = matrix_tenants.alice
    _add_audit(runtime_session, alice, personal=False, created_at=OLD)
    set_rls_context(runtime_session, alice.user_id, alice.workspace_id)

    # The grant is on the `metadata` column only.
    with pytest.raises(DBAPIError, match="permission denied"):
        with runtime_session.begin_nested():
            runtime_session.execute(
                text("UPDATE audit_logs SET action = 'tampered' WHERE actor_user_id = :u"),
                {"u": alice.user_id},
            )
    with pytest.raises(DBAPIError, match="permission denied"):
        with runtime_session.begin_nested():
            runtime_session.execute(
                text("UPDATE audit_logs SET created_at = now() WHERE actor_user_id = :u"),
                {"u": alice.user_id},
            )
    with pytest.raises(DBAPIError, match="permission denied"):
        with runtime_session.begin_nested():
            runtime_session.execute(
                text("DELETE FROM audit_logs WHERE actor_user_id = :u"),
                {"u": alice.user_id},
            )


def test_runtime_role_cannot_update_another_workspaces_audit_metadata(
    matrix_tenants: MatrixTenants, runtime_session: Session,
):
    """The column grant does not widen the row policy: with Alice's context a
    metadata UPDATE reaches none of Bob's rows."""
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    _add_audit(runtime_session, bob, personal=False, created_at=OLD)
    set_rls_context(runtime_session, alice.user_id, alice.workspace_id)

    result = runtime_session.execute(
        text("UPDATE audit_logs SET metadata = '{}'::json WHERE actor_user_id = :u"),
        {"u": bob.user_id},
    )

    assert result.rowcount == 0
    assert _metadata_of(
        runtime_session, bob, personal=False, created_at=OLD
    ) == {"user_agent": UA, "auth_provider": "password"}
