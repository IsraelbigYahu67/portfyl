"""Migration 0039 and the `legal_evidence` table under real PostgreSQL.

Global table (like `erasure_records`): no RLS, no foreign keys, no CASCADE, so
erasing a workspace or a user can never remove the proof. The runtime role gets
SELECT/INSERT/UPDATE/DELETE; the database refuses an unknown kind.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import legal_evidence
from database import EXPECTED_ALEMBIC_HEAD
from models import LegalEvidence, Membership, User, Workspace
from tests.postgres.conftest import BACKEND_ROOT

REVISION = "0039_legal_evidence"
NOW = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
ENV = {"PORTFYL_TRIAL_FINGERPRINT_KEY": "test-only-trial-fingerprint-key-0000000001"}


def test_0039_sits_under_the_head_on_top_of_0038():
    script = ScriptDirectory.from_config(Config(str(BACKEND_ROOT / "alembic.ini")))
    assert script.get_heads() == [EXPECTED_ALEMBIC_HEAD] == [REVISION]
    assert script.get_revision(REVISION).down_revision == "0038_referral_revocation"


def test_table_has_no_row_level_security(postgres_session: Session):
    row = postgres_session.execute(text(
        "SELECT relrowsecurity, relforcerowsecurity FROM pg_class "
        "WHERE relname = 'legal_evidence' AND relkind = 'r'"
    )).one()
    assert (row[0], row[1]) == (False, False)
    assert postgres_session.scalar(text(
        "SELECT count(*) FROM pg_policies WHERE tablename = 'legal_evidence'"
    )) == 0


def test_table_has_no_foreign_keys(postgres_session: Session):
    assert postgres_session.scalar(text(
        "SELECT count(*) FROM information_schema.table_constraints "
        "WHERE table_name = 'legal_evidence' AND constraint_type = 'FOREIGN KEY'"
    )) == 0


def test_runtime_role_has_exact_grants(postgres_session: Session):
    privileges = set(postgres_session.scalars(text(
        "SELECT privilege_type FROM information_schema.role_table_grants "
        "WHERE grantee = 'portfyl_runtime' AND table_name = 'legal_evidence'"
    )).all())
    assert privileges == {"SELECT", "INSERT", "UPDATE", "DELETE"}


def test_payload_is_jsonb(postgres_session: Session):
    assert postgres_session.scalar(text(
        "SELECT data_type FROM information_schema.columns "
        "WHERE table_name = 'legal_evidence' AND column_name = 'payload'"
    )) == "jsonb"


def test_database_refuses_an_unknown_kind(postgres_session: Session):
    postgres_session.add(LegalEvidence(
        kind="other", subject_ref="x", payload={}, paid=False, created_at=NOW,
    ))
    with pytest.raises(IntegrityError):
        postgres_session.flush()


def test_erasing_the_workspace_and_user_leaves_the_evidence(postgres_session: Session):
    user_id, workspace_id = uuid4(), uuid4()
    postgres_session.add(User(id=user_id, email=f"{user_id}@example.invalid"))
    postgres_session.add(Workspace(id=workspace_id, name="erased"))
    postgres_session.flush()
    postgres_session.add(Membership(user_id=user_id, workspace_id=workspace_id))
    postgres_session.flush()
    for kind in ("terms_accepted", "withdrawal"):
        legal_evidence.record_evidence(
            postgres_session, kind=kind, user_id=user_id, paid=False,
            payload={"k": 1}, stripe_ref=None, now=NOW, env=ENV,
        )

    postgres_session.execute(text("DELETE FROM memberships WHERE user_id = :u"), {"u": user_id})
    postgres_session.execute(text("DELETE FROM workspaces WHERE id = :w"), {"w": workspace_id})
    postgres_session.execute(text("DELETE FROM users WHERE id = :u"), {"u": user_id})
    legal_evidence.start_retention_for_user(
        postgres_session, user_id=user_id, paid=False, now=NOW, env=ENV,
    )

    ref = legal_evidence.subject_ref(user_id, ENV)
    rows = postgres_session.scalars(
        select(LegalEvidence).where(LegalEvidence.subject_ref == ref)
    ).all()
    assert {r.kind for r in rows} == {"terms_accepted", "withdrawal"}
    terms = next(r for r in rows if r.kind == "terms_accepted")
    assert terms.expires_at == NOW + timedelta(days=365)
    assert legal_evidence.purge_expired_evidence(postgres_session, NOW) == 0
