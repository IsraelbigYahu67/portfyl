"""POST /api/feedback under real PostgreSQL: forced RLS and the Alice/Bob matrix
(roadmap W10, item 185). The table itself (grants, policy, cascades) is covered
by test_w10_notifications_feedback.py; this file proves the endpoint writes only
into the caller's workspace. `matrix_tenants` must be listed before
`runtime_session` (see test_runtime_role.py's fixture-order note)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from auth import create_session
from database import set_rls_context
from models import FeedbackMessage
from tests.postgres.conftest import MatrixTenants, _matrix_app


def _as(session: Session, tenant) -> None:
    set_rls_context(session, tenant.user_id, tenant.workspace_id)


def _client(postgres_engine, tenant, session_token, csrf_token) -> TestClient:
    from routers import feedback

    app = _matrix_app(postgres_engine)
    app.include_router(feedback.router, prefix="/api")
    client = TestClient(
        app,
        headers={
            "X-Workspace-ID": str(tenant.workspace_public_id),
            "X-CSRF-Token": csrf_token,
        },
    )
    client.cookies.set("portfyl_session", session_token)
    return client


@pytest.fixture
def alice_client(postgres_engine, matrix_tenants: MatrixTenants):
    with _client(
        postgres_engine, matrix_tenants.alice,
        matrix_tenants.session_token, matrix_tenants.csrf_token,
    ) as client:
        yield client


@pytest.fixture
def bob_client(postgres_engine, matrix_tenants: MatrixTenants):
    with Session(postgres_engine) as db:
        issued = create_session(db, matrix_tenants.bob.user_id)
        db.commit()
    with _client(postgres_engine, matrix_tenants.bob, issued.raw_token, issued.csrf_token) as client:
        yield client


def _owner_rows(postgres_engine, workspace_id):
    # The engine owner is not subject to RLS here, so this sees every row.
    with Session(postgres_engine) as owner:
        return owner.execute(
            text(
                "SELECT message, user_id, status FROM feedback_messages "
                "WHERE workspace_id = :w ORDER BY id"
            ),
            {"w": workspace_id},
        ).all()


def test_alices_feedback_lands_in_her_workspace_only(
    matrix_tenants: MatrixTenants, alice_client: TestClient, postgres_engine,
):
    response = alice_client.post(
        "/api/feedback", json={"category": "bug", "message": "Alice says hello", "page_path": "/help"},
    )
    assert response.status_code == 201
    assert set(response.json()) == {"ok", "public_id"}

    alice_rows = _owner_rows(postgres_engine, matrix_tenants.alice.workspace_id)
    assert [(r.message, r.user_id, r.status) for r in alice_rows][-1] == (
        "Alice says hello", matrix_tenants.alice.user_id, "new",
    )
    # Bob has only his seeded row.
    assert [r.message for r in _owner_rows(postgres_engine, matrix_tenants.bob.workspace_id)] == [
        "Bob seeded feedback",
    ]


def test_each_tenant_sees_only_their_own_rows_under_rls(
    matrix_tenants: MatrixTenants, alice_client: TestClient, bob_client: TestClient,
    runtime_session: Session,
):
    assert alice_client.post("/api/feedback", json={"category": "idea", "message": "from Alice"}).status_code == 201
    assert bob_client.post("/api/feedback", json={"category": "idea", "message": "from Bob"}).status_code == 201

    _as(runtime_session, matrix_tenants.bob)
    assert sorted(r.message for r in runtime_session.scalars(select(FeedbackMessage))) == [
        "Bob seeded feedback", "from Bob",
    ]
    # No rollback here: it would also drop the fixture's SET LOCAL ROLE.
    _as(runtime_session, matrix_tenants.alice)
    assert sorted(r.message for r in runtime_session.scalars(select(FeedbackMessage))) == [
        "Alice seeded feedback", "from Alice",
    ]


def test_the_body_cannot_choose_the_workspace_or_user(
    matrix_tenants: MatrixTenants, alice_client: TestClient, postgres_engine,
):
    for extra in (
        {"workspace_id": str(matrix_tenants.bob.workspace_public_id)},
        {"user_id": str(matrix_tenants.bob.user_id)},
        {"status": "done"},
    ):
        response = alice_client.post(
            "/api/feedback", json={"category": "bug", "message": "smuggled", **extra},
        )
        assert response.status_code == 422
    for workspace in (matrix_tenants.alice.workspace_id, matrix_tenants.bob.workspace_id):
        assert all(r.message != "smuggled" for r in _owner_rows(postgres_engine, workspace))


def test_a_workspace_header_for_another_tenant_is_refused(
    matrix_tenants: MatrixTenants, postgres_engine,
):
    """Alice's session with Bob's workspace id: 404, and nothing is stored."""
    from routers import feedback

    app = _matrix_app(postgres_engine)
    app.include_router(feedback.router, prefix="/api")
    with TestClient(
        app,
        headers={
            "X-Workspace-ID": str(matrix_tenants.bob.workspace_public_id),
            "X-CSRF-Token": matrix_tenants.csrf_token,
        },
    ) as client:
        client.cookies.set("portfyl_session", matrix_tenants.session_token)
        response = client.post("/api/feedback", json={"category": "bug", "message": "wrong workspace"})
    assert response.status_code == 404
    assert all(r.message != "wrong workspace" for r in _owner_rows(postgres_engine, matrix_tenants.bob.workspace_id))


def test_the_audit_row_has_no_message_text(
    matrix_tenants: MatrixTenants, alice_client: TestClient, postgres_engine,
):
    assert alice_client.post(
        "/api/feedback", json={"category": "question", "message": "needle-in-the-audit-haystack"},
    ).status_code == 201
    with Session(postgres_engine) as owner:
        rows = owner.execute(
            text("SELECT action, metadata::text, target_id FROM audit_logs WHERE action = 'feedback.created'"),
        ).all()
    assert rows, "feedback.created was not audited"
    assert all("needle-in-the-audit-haystack" not in " ".join(map(str, row)) for row in rows)


def test_an_anonymous_caller_is_refused(postgres_engine):
    from routers import feedback

    app = _matrix_app(postgres_engine)
    app.include_router(feedback.router, prefix="/api")
    with TestClient(app) as client:
        assert client.post("/api/feedback", json={"category": "bug", "message": "x"}).status_code == 401
