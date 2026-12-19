"""Migration 0036 under real PostgreSQL: `feedback_messages` (tenant table, forced
RLS), `email_preferences` and `lifecycle_email_log` (user-level, no RLS), their
grants, constraints, cascades, and the erasure of all of it with the account.

`matrix_tenants` must be listed before `runtime_session` in every signature
(see test_runtime_role.py's fixture-order note).
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, func, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError, ProgrammingError
from sqlalchemy.orm import Session

from database import EXPECTED_ALEMBIC_HEAD, set_rls_context
from models import (
    EmailPreference,
    FeedbackMessage,
    LifecycleEmailLog,
    Membership,
    User,
    Workspace,
)
from tests.postgres.conftest import BACKEND_ROOT, MatrixTenants

REVISION = "0036_w10_notifications_feedback"
NEW_TABLES = ("email_preferences", "feedback_messages", "lifecycle_email_log")


def _as(session: Session, tenant) -> None:
    set_rls_context(session, tenant.user_id, tenant.workspace_id)


def _grants(session: Session, table: str) -> set[str]:
    return set(session.scalars(text(
        "SELECT privilege_type FROM information_schema.role_table_grants "
        "WHERE grantee = 'portfyl_runtime' AND table_schema = 'public' "
        "AND table_name = :table"
    ), {"table": table}).all())


def _tenant(session: Session, label: str) -> tuple[User, Workspace]:
    user = User(firebase_uid=f"w10-{label}-{uuid4().hex}", email=f"w10-{label}-{uuid4().hex}@example.com")
    workspace = Workspace(name=f"W10 {label}")
    session.add_all([user, workspace])
    session.flush()
    session.add(Membership(user_id=user.id, workspace_id=workspace.id))
    return user, workspace


def _feedback(workspace_id, user_id, **overrides) -> FeedbackMessage:
    values = dict(
        workspace_id=workspace_id, user_id=user_id, category="bug",
        message="The dividend chart is empty.", page_path="/dividends",
    )
    values.update(overrides)
    return FeedbackMessage(**values)


# --- migration, grants, row-level security -------------------------------------------


def test_there_is_exactly_one_head_and_0036_sits_on_0035():
    script = ScriptDirectory.from_config(Config(str(BACKEND_ROOT / "alembic.ini")))

    assert script.get_heads() == [EXPECTED_ALEMBIC_HEAD]
    # 0036 stays on its place in the chain whatever has been added after it.
    assert REVISION in {r.revision for r in script.walk_revisions()}
    assert script.get_revision(REVISION).down_revision == "0035_money_numeric_shadow"


def test_runtime_role_has_exact_grants_on_the_three_tables(postgres_session: Session):
    assert _grants(postgres_session, "email_preferences") == {"SELECT", "INSERT", "UPDATE", "DELETE"}
    assert _grants(postgres_session, "feedback_messages") == {"SELECT", "INSERT", "UPDATE", "DELETE"}
    # Append-only log: no UPDATE.
    assert _grants(postgres_session, "lifecycle_email_log") == {"SELECT", "INSERT", "DELETE"}


def test_feedback_is_tenant_scoped_and_the_user_level_tables_are_not(postgres_engine: Engine):
    with postgres_engine.connect() as conn:
        rls = dict(conn.execute(text(
            "SELECT relname, relrowsecurity AND relforcerowsecurity FROM pg_class "
            "WHERE relname = ANY(:names)"
        ), {"names": list(NEW_TABLES)}).all())
        columns = {
            table: set(conn.execute(text(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = 'public' AND table_name = :t"
            ), {"t": table}).scalars())
            for table in NEW_TABLES
        }

    assert rls == {"feedback_messages": True, "email_preferences": False, "lifecycle_email_log": False}
    assert "workspace_id" in columns["feedback_messages"]
    assert "workspace_id" not in columns["email_preferences"]
    assert "workspace_id" not in columns["lifecycle_email_log"]


def test_every_foreign_key_of_the_new_tables_cascades(postgres_session: Session):
    """deploy/reapply-erasures.py deletes only `workspaces` and `users` and
    relies on every other foreign key being ON DELETE CASCADE."""
    rows = postgres_session.execute(text("""
        SELECT conrelid::regclass::text, confrelid::regclass::text, confdeltype
        FROM pg_constraint
        WHERE contype = 'f' AND conrelid::regclass::text = ANY(:tables)
    """), {"tables": list(NEW_TABLES)}).all()

    assert sorted((table, target) for table, target, _ in rows) == [
        ("email_preferences", "users"),
        ("feedback_messages", "users"),
        ("feedback_messages", "workspaces"),
        ("lifecycle_email_log", "users"),
    ]
    assert {kind for _, _, kind in rows} == {"c"}


def test_alice_sees_only_her_own_feedback(matrix_tenants: MatrixTenants, runtime_session: Session):
    _as(runtime_session, matrix_tenants.alice)

    visible = runtime_session.scalars(select(FeedbackMessage)).all()

    assert [row.message for row in visible] == ["Alice seeded feedback"]
    assert runtime_session.execute(
        text("SELECT count(*) FROM feedback_messages WHERE workspace_id = :w"),
        {"w": matrix_tenants.bob.workspace_id},
    ).scalar_one() == 0


def test_a_runtime_session_without_context_sees_no_feedback(
    matrix_tenants: MatrixTenants, runtime_session: Session,
):
    assert runtime_session.scalars(select(FeedbackMessage)).all() == []


def test_alice_cannot_write_feedback_into_bobs_workspace(
    matrix_tenants: MatrixTenants, runtime_session: Session,
):
    _as(runtime_session, matrix_tenants.alice)
    runtime_session.add(_feedback(matrix_tenants.bob.workspace_id, matrix_tenants.alice.user_id))

    with pytest.raises(DBAPIError):
        runtime_session.flush()


def test_alice_cannot_update_or_delete_bobs_feedback(
    matrix_tenants: MatrixTenants, runtime_session: Session,
):
    _as(runtime_session, matrix_tenants.alice)

    updated = runtime_session.execute(
        text("UPDATE feedback_messages SET status = 'done' WHERE workspace_id = :w"),
        {"w": matrix_tenants.bob.workspace_id},
    ).rowcount
    deleted = runtime_session.execute(
        text("DELETE FROM feedback_messages WHERE workspace_id = :w"),
        {"w": matrix_tenants.bob.workspace_id},
    ).rowcount

    assert (updated, deleted) == (0, 0)


def test_alice_can_write_and_read_her_own_feedback(
    matrix_tenants: MatrixTenants, runtime_session: Session,
):
    _as(runtime_session, matrix_tenants.alice)
    runtime_session.add(_feedback(matrix_tenants.alice.workspace_id, matrix_tenants.alice.user_id))
    runtime_session.flush()

    rows = runtime_session.scalars(
        select(FeedbackMessage).order_by(FeedbackMessage.id)
    ).all()

    assert len(rows) == 2
    assert rows[-1].status == "new"
    assert rows[-1].public_id is not None


# --- constraints ------------------------------------------------------------------------


@pytest.mark.parametrize("overrides", [
    {"category": "praise"},
    {"message": ""},
    {"message": "x" * 2001},
    {"status": "archived"},
    {"page_path": "/" + "a" * 200},
])
def test_the_database_refuses_invalid_feedback(postgres_session: Session, overrides):
    user, workspace = _tenant(postgres_session, "bad")

    with pytest.raises((IntegrityError, DBAPIError)):
        with postgres_session.begin_nested():
            postgres_session.add(_feedback(workspace.id, user.id, **overrides))
            postgres_session.flush()


def test_the_database_accepts_the_boundary_message_length(postgres_session: Session):
    user, workspace = _tenant(postgres_session, "edge")
    postgres_session.add_all([
        _feedback(workspace.id, user.id, message="x"),
        _feedback(workspace.id, user.id, message="y" * 2000, page_path="/" + "a" * 199),
    ])

    postgres_session.flush()


def test_one_email_preferences_row_per_user_defaulting_to_off(postgres_session: Session):
    user, _ = _tenant(postgres_session, "prefs")
    postgres_session.add(EmailPreference(user_id=user.id))
    postgres_session.flush()
    row = postgres_session.scalars(select(EmailPreference)).one()
    assert (row.lifecycle_emails, row.product_updates) == (False, False)

    with pytest.raises(IntegrityError):
        with postgres_session.begin_nested():
            postgres_session.add(EmailPreference(user_id=user.id, lifecycle_emails=True))
            postgres_session.flush()


def test_lifecycle_log_is_unique_per_user_kind_and_period(postgres_session: Session):
    user, _ = _tenant(postgres_session, "log")
    postgres_session.add(LifecycleEmailLog(user_id=user.id, kind="welcome", period_key="once"))
    postgres_session.flush()
    # A different period or kind is a different e-mail.
    postgres_session.add_all([
        LifecycleEmailLog(user_id=user.id, kind="welcome", period_key="2026-12"),
        LifecycleEmailLog(user_id=user.id, kind="trial_ending", period_key="once"),
    ])
    postgres_session.flush()

    with pytest.raises(IntegrityError):
        with postgres_session.begin_nested():
            postgres_session.add(LifecycleEmailLog(user_id=user.id, kind="welcome", period_key="once"))
            postgres_session.flush()


def test_the_runtime_role_can_claim_a_lifecycle_e_mail_exactly_once(
    matrix_tenants: MatrixTenants, runtime_session: Session,
):
    claim = text(
        "INSERT INTO lifecycle_email_log (id, user_id, kind, period_key) "
        "VALUES (:id, :user, 'welcome', 'once') "
        "ON CONFLICT (user_id, kind, period_key) DO NOTHING"
    )

    first = runtime_session.execute(
        claim, {"id": uuid4(), "user": matrix_tenants.alice.user_id}
    ).rowcount
    second = runtime_session.execute(
        claim, {"id": uuid4(), "user": matrix_tenants.alice.user_id}
    ).rowcount

    assert (first, second) == (1, 0)
    # The failed-send path deletes its claim again.
    assert runtime_session.execute(
        text("DELETE FROM lifecycle_email_log WHERE user_id = :u"),
        {"u": matrix_tenants.alice.user_id},
    ).rowcount == 1


def test_the_runtime_role_cannot_rewrite_the_lifecycle_log(
    matrix_tenants: MatrixTenants, runtime_session: Session,
):
    with pytest.raises((ProgrammingError, DBAPIError)):
        runtime_session.execute(text("UPDATE lifecycle_email_log SET kind = 'other'"))


# --- cascades ---------------------------------------------------------------------------


def test_deleting_a_user_removes_their_preferences_log_and_feedback(postgres_session: Session):
    user, workspace = _tenant(postgres_session, "gone")
    keeper, keeper_workspace = _tenant(postgres_session, "stays")
    for owner, space in ((user, workspace), (keeper, keeper_workspace)):
        postgres_session.add_all([
            EmailPreference(user_id=owner.id, lifecycle_emails=True),
            LifecycleEmailLog(user_id=owner.id, kind="welcome", period_key="once"),
            _feedback(space.id, owner.id),
        ])
    postgres_session.flush()

    postgres_session.execute(text("DELETE FROM users WHERE id = :id"), {"id": user.id})

    for model, column in ((EmailPreference, "user_id"), (LifecycleEmailLog, "user_id"),
                          (FeedbackMessage, "user_id")):
        assert postgres_session.scalars(
            select(getattr(model, column))
        ).all() == [keeper.id], model.__name__


def test_deleting_a_workspace_removes_its_feedback_but_not_the_user_level_rows(
    postgres_session: Session,
):
    user, workspace = _tenant(postgres_session, "ws")
    postgres_session.add_all([
        EmailPreference(user_id=user.id),
        LifecycleEmailLog(user_id=user.id, kind="welcome", period_key="once"),
        _feedback(workspace.id, user.id),
    ])
    postgres_session.flush()

    postgres_session.execute(text("DELETE FROM workspaces WHERE id = :id"), {"id": workspace.id})

    assert postgres_session.scalar(select(func.count()).select_from(FeedbackMessage)) == 0
    assert postgres_session.scalar(select(func.count()).select_from(EmailPreference)) == 1
    assert postgres_session.scalar(select(func.count()).select_from(LifecycleEmailLog)) == 1


# --- account deletion through the API, under forced RLS ----------------------------------


def test_account_deletion_erases_alices_feedback_and_user_level_rows_and_leaves_bob(
    matrix_client,
    matrix_tenants: MatrixTenants,
    postgres_engine: Engine,
):
    from firebase_identity import VerifiedIdentity
    from routers.auth import get_identity_verifier
    from tests.postgres.test_account_privacy import _age_fixture_subscriptions

    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    with Session(postgres_engine) as db:
        for tenant in (alice, bob):
            db.add_all([
                EmailPreference(user_id=tenant.user_id, lifecycle_emails=True, product_updates=True),
                LifecycleEmailLog(user_id=tenant.user_id, kind="welcome", period_key="once"),
            ])
        db.commit()
        user = db.get(User, alice.user_id)
        uid, email = user.firebase_uid, user.email
        name = db.get(Workspace, alice.workspace_id).name
        assert db.scalar(select(func.count()).select_from(FeedbackMessage).where(
            FeedbackMessage.workspace_id == alice.workspace_id)) == 1

    class Verifier:
        def verify_id_token(self, token):
            return VerifiedIdentity(
                uid=uid, email=email, email_verified=True, display_name=None,
                authenticated_at=datetime.now(timezone.utc),
            )

        def delete_user(self, firebase_uid):
            pass

    _age_fixture_subscriptions(postgres_engine, alice.workspace_id)
    matrix_client.app.dependency_overrides[get_identity_verifier] = lambda: Verifier()

    response = matrix_client.post(
        "/api/settings/account/deletion",
        json={"reauth_id_token": "t", "confirmation": name},
    )

    assert response.status_code == 200, response.text
    assert response.json()["account_deleted"] is True
    with Session(postgres_engine) as db:
        def count(model, **where):
            return db.scalar(select(func.count()).select_from(model).filter_by(**where))

        assert count(FeedbackMessage, workspace_id=alice.workspace_id) == 0
        assert count(FeedbackMessage, user_id=alice.user_id) == 0
        assert count(EmailPreference, user_id=alice.user_id) == 0
        assert count(LifecycleEmailLog, user_id=alice.user_id) == 0
        # Bob is untouched.
        assert count(FeedbackMessage, workspace_id=bob.workspace_id) == 1
        assert count(EmailPreference, user_id=bob.user_id) == 1
        assert count(LifecycleEmailLog, user_id=bob.user_id) == 1
