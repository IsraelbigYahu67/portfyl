"""The referral program under real PostgreSQL (migration 0030).

`referral_codes`, `referrals` and `referral_rewards` are global, non-tenant
tables (like the trial guards): no RLS, the narrowest grants that work, one read
route that filters on the signed-in user. These tests run as the real
NOBYPASSRLS `portfyl_runtime` role and prove: the grants, the constraints, the
cascades, the whole registration -> qualification -> reward flow across two
tenants, the reward being created exactly once, the entitlement it gives, and
that Alice never sees Bob's code, counts or audit events (and an invited user
never sees their referrer).

Fixture order: `matrix_tenants` must come before the runtime session in every
signature (same reason as test_job_workspace_isolation.py)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session, sessionmaker

import referrals
from auth import create_session
from billing_sync import scope_to_workspace
from database import EXPECTED_ALEMBIC_HEAD, get_db, set_rls_context
from edition import Edition
from entitlements import resolve_entitlements
from firebase_identity import VerifiedIdentity
from models import (
    AuditLog,
    Referral,
    ReferralCode,
    ReferralReward,
    Subscription,
    User,
)
from routers import referrals as referrals_router
from routers.auth import _provision_identity
from tenancy import RequestContextError, request_context_error_handler
from tests.postgres.conftest import BACKEND_ROOT, MatrixTenants

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
TABLES = ("referral_codes", "referrals", "referral_rewards")
KEY = "test-only-trial-fingerprint-key-0000000001"


@pytest.fixture(autouse=True)
def _program_on(monkeypatch):
    # Not PORTFYL_EDITION=cloud: the process-wide secret cipher would then want
    # a KMS key while the matrix fixtures seed encrypted broker credentials.
    monkeypatch.setattr(referrals, "edition_from_env", lambda env: Edition.CLOUD)
    monkeypatch.setenv("PORTFYL_REFERRALS_ENABLED", "1")
    monkeypatch.setenv("PORTFYL_TRIAL_FINGERPRINT_KEY", KEY)
    monkeypatch.delenv("PORTFYL_BILLING_ENABLED", raising=False)


@pytest.fixture(autouse=True)
def _clean_committed_guard_rows(postgres_engine: Engine):
    """These tests commit (registration creates trial guard rows, a global
    table); other files count those rows, so remove them afterwards. Referral
    rows go with the users and workspaces the matrix fixture deletes."""
    yield
    with postgres_engine.begin() as connection:
        for table in ("trial_identities", "trial_ip_marks", "trial_broker_marks"):
            connection.execute(text(f"DELETE FROM {table}"))


def _runtime(engine: Engine) -> tuple[Session, object]:
    """A committing session on the real runtime role (session-level SET ROLE)."""
    connection = engine.connect()
    connection.execute(text("SET ROLE portfyl_runtime"))
    connection.commit()
    return sessionmaker(autocommit=False, autoflush=False, bind=connection)(), connection


def _release(session: Session, connection) -> None:
    session.close()
    try:
        connection.execute(text("RESET ROLE"))
        connection.commit()
    finally:
        connection.close()


@pytest.fixture
def rt(postgres_engine: Engine, matrix_tenants: MatrixTenants) -> Session:
    session, connection = _runtime(postgres_engine)
    try:
        yield session
    finally:
        _release(session, connection)


@pytest.fixture
def owner(postgres_engine: Engine, matrix_tenants: MatrixTenants) -> Session:
    with Session(postgres_engine) as session:
        yield session


def _as(session: Session, tenant) -> None:
    set_rls_context(session, tenant.user_id, tenant.workspace_id)


def _alice_code(rt: Session, tenants: MatrixTenants) -> str:
    _as(rt, tenants.alice)
    code = referrals.get_or_create_code(
        rt, user_id=tenants.alice.user_id, email="alice-referrer@example.com",
        workspace_id=tenants.alice.workspace_id, client_ip="198.51.100.20", now=NOW,
    )
    rt.commit()
    return code


def _register_new_person(rt: Session, code: str, label: str):
    identity = VerifiedIdentity(
        uid=f"fb-ref-{label}", email=f"ref.{label}@example.com",
        email_verified=True, display_name=None,
    )
    user, created = _provision_identity(
        rt, identity, grant_trial=True, client_ip="203.0.113.44", referral_code=code,
    )
    assert created
    workspace_id = UUID(rt.scalar(text("SELECT current_setting('portfyl.workspace_id')")))
    rt.commit()
    return user, workspace_id


def _full_flow(rt: Session, tenants: MatrixTenants, label="friend"):
    code = _alice_code(rt, tenants)
    invited, invited_ws = _register_new_person(rt, code, label)
    referral_id = rt.scalar(select(Referral.id).where(Referral.referred_user_id == invited.id))
    scope_to_workspace(rt, invited_ws)  # what the Stripe webhook does
    assert referrals.mark_qualified_if_paid(
        rt, workspace_id=invited_ws, subscription_status="active", now=NOW)
    rt.commit()
    return code, invited, invited_ws, referral_id


# --- migration, grants, constraints ----------------------------------------------


def test_there_is_one_head_and_0030_sits_under_it():
    script = ScriptDirectory.from_config(Config(str(BACKEND_ROOT / "alembic.ini")))
    assert script.get_heads() == [EXPECTED_ALEMBIC_HEAD] == ["0037_transactions_finite_numbers"]
    assert script.get_revision("0030_referrals").down_revision == "0029_terms_acceptances"


@pytest.mark.parametrize("table", TABLES)
def test_runtime_role_has_exactly_select_insert_update(postgres_session: Session, table: str):
    privileges = set(postgres_session.scalars(text(
        "SELECT privilege_type FROM information_schema.role_table_grants "
        "WHERE grantee = 'portfyl_runtime' AND table_name = :t"), {"t": table}).all())
    assert privileges == {"SELECT", "INSERT", "UPDATE"}


@pytest.mark.parametrize("table", TABLES)
def test_the_referral_tables_are_global_not_row_level_secured(postgres_session: Session, table: str):
    """The recorded RLS decision (see the migration docstring): no policy."""
    row = postgres_session.execute(text(
        "SELECT relrowsecurity, relforcerowsecurity FROM pg_class WHERE relname = :t"),
        {"t": table}).one()
    assert (row.relrowsecurity, row.relforcerowsecurity) == (False, False)
    assert postgres_session.scalar(text(
        "SELECT count(*) FROM pg_policies WHERE tablename = :t"), {"t": table}) == 0


@pytest.mark.parametrize("table", TABLES)
def test_the_runtime_role_cannot_delete_referral_rows(rt: Session, table: str):
    with pytest.raises(DBAPIError):
        rt.execute(text(f"DELETE FROM {table}"))
    rt.rollback()


def test_the_database_refuses_bad_rows(owner: Session, matrix_tenants: MatrixTenants):
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    base = dict(referrer_user_id=alice.user_id, referrer_workspace_id=alice.workspace_id)
    for bad in (
        Referral(**base, status="paid"),                                   # unknown status
        Referral(**base, referred_user_id=alice.user_id),                  # self-referral
    ):
        with pytest.raises(IntegrityError):
            owner.add(bad)
            owner.flush()
        owner.rollback()

    referral = Referral(**base, referred_user_id=bob.user_id, referred_workspace_id=bob.workspace_id)
    owner.add(referral)
    owner.flush()
    owner.begin_nested()
    owner.add(Referral(**base, referred_user_id=bob.user_id))              # one referral per invitee
    with pytest.raises(IntegrityError):
        owner.flush()
    owner.rollback()

    referral = Referral(**base, referred_user_id=bob.user_id)
    owner.add(referral)
    owner.flush()
    for bad in (
        ReferralReward(referral_id=referral.id, workspace_id=alice.workspace_id,
                       reward_kind="cash", status="earned"),               # unknown kind
        ReferralReward(referral_id=referral.id, workspace_id=alice.workspace_id,
                       reward_kind="pro_grant", status="granted"),         # a grant needs an end
    ):
        with pytest.raises(IntegrityError):
            owner.add(bad)
            owner.flush()
        owner.rollback()
        referral = owner.get(Referral, referral.id) or referral
    owner.rollback()


def test_a_referral_has_at_most_one_reward_and_a_user_one_code(owner: Session, matrix_tenants: MatrixTenants):
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    referral = Referral(referrer_user_id=alice.user_id, referrer_workspace_id=alice.workspace_id,
                        referred_user_id=bob.user_id)
    owner.add(referral)
    owner.flush()
    owner.add(ReferralReward(referral_id=referral.id, workspace_id=alice.workspace_id,
                             reward_kind="stripe_credit", status="earned"))
    owner.flush()
    owner.add(ReferralReward(referral_id=referral.id, workspace_id=alice.workspace_id,
                             reward_kind="stripe_credit", status="earned"))
    with pytest.raises(IntegrityError):
        owner.flush()
    owner.rollback()

    owner.add(ReferralCode(user_id=alice.user_id, workspace_id=alice.workspace_id, code_hash="a" * 64))
    owner.flush()
    owner.add(ReferralCode(user_id=alice.user_id, workspace_id=alice.workspace_id, code_hash="b" * 64))
    with pytest.raises(IntegrityError):
        owner.flush()
    owner.rollback()


def test_cascades_deleting_a_referrer_removes_everything_deleting_an_invitee_keeps_the_row(
    owner: Session, matrix_tenants: MatrixTenants
):
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    owner.add(ReferralCode(user_id=alice.user_id, workspace_id=alice.workspace_id, code_hash="c" * 64))
    referral = Referral(referrer_user_id=alice.user_id, referrer_workspace_id=alice.workspace_id,
                        referred_user_id=bob.user_id, referred_workspace_id=bob.workspace_id)
    owner.add(referral)
    owner.flush()
    owner.add(ReferralReward(referral_id=referral.id, workspace_id=alice.workspace_id,
                             reward_kind="stripe_credit", status="earned"))
    owner.commit()

    owner.execute(text("DELETE FROM users WHERE id = :u"), {"u": bob.user_id})
    owner.execute(text("DELETE FROM workspaces WHERE id = :w"), {"w": bob.workspace_id})
    owner.commit()
    kept = owner.execute(text(
        "SELECT referred_user_id, referred_workspace_id FROM referrals")).one()
    assert (kept.referred_user_id, kept.referred_workspace_id) == (None, None)

    owner.execute(text("DELETE FROM users WHERE id = :u"), {"u": alice.user_id})
    owner.commit()
    for table in TABLES:
        assert owner.scalar(text(f"SELECT count(*) FROM {table}")) == 0


# --- the flow across two tenants ---------------------------------------------------------


def test_registration_stores_a_pending_referral_for_the_referrer_only(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    code = _alice_code(rt, matrix_tenants)
    invited, _ = _register_new_person(rt, code, "one")
    row = owner.scalar(select(Referral).where(Referral.referred_user_id == invited.id))
    assert row.status == "pending" and row.referrer_user_id == matrix_tenants.alice.user_id
    stored = owner.scalars(select(ReferralCode)).all()
    assert [c.user_id for c in stored] == [matrix_tenants.alice.user_id]
    assert all(code != c.code_hash and code not in str(c.email_fingerprint) for c in stored)


def test_a_bad_code_leaves_registration_untouched_under_real_rls(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    user, workspace_id = _register_new_person(rt, "nosuchcode123", "bad")
    assert owner.scalar(select(User.id).where(User.id == user.id)) == user.id
    assert owner.scalar(text("SELECT count(*) FROM referrals")) == 0


def test_qualification_reward_and_entitlement_across_tenants(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    code, invited, invited_ws, referral_id = _full_flow(rt, matrix_tenants)
    assert owner.get(Referral, referral_id).status == "qualified"

    result = referrals.process_pending_rewards(rt, now=NOW)
    assert result == {"rewarded": 1, "capped": 0, "errors": 0}
    owner.expire_all()
    reward = owner.scalar(select(ReferralReward))
    assert owner.get(Referral, referral_id).status == "rewarded"
    assert (reward.reward_kind, reward.status, reward.workspace_id) == (
        "pro_grant", "granted", alice.workspace_id)
    assert reward.grant_expires_at == NOW + timedelta(days=30)

    # Alice's workspace is Pro through the grant, Bob's is still Free.
    _as(rt, alice)
    alice_plan = resolve_entitlements(
        rt, edition=Edition.CLOUD, workspace_id=alice.workspace_id, now=NOW + timedelta(days=1))
    assert (alice_plan.plan.value, alice_plan.source) == ("pro", "referral")
    _as(rt, bob)
    bob_plan = resolve_entitlements(
        rt, edition=Edition.CLOUD, workspace_id=bob.workspace_id, now=NOW + timedelta(days=1))
    assert (bob_plan.plan.value, bob_plan.source) == ("free", "free")
    # After 30 days the grant is simply over.
    _as(rt, alice)
    over = resolve_entitlements(
        rt, edition=Edition.CLOUD, workspace_id=alice.workspace_id, now=NOW + timedelta(days=31))
    assert over.source == "free"

    # Audit events live in the right workspace only, with no personal data.
    _as(rt, alice)
    rewarded = rt.scalars(select(AuditLog).where(AuditLog.action == "referral.rewarded")).all()
    assert len(rewarded) == 1 and rewarded[0].event_metadata == {"reward_kind": "pro_grant"}
    assert rt.scalars(select(AuditLog).where(AuditLog.action == "referral.qualified")).all() == []
    _as(rt, bob)
    assert rt.scalars(select(AuditLog).where(AuditLog.action.like("referral.%"))).all() == []
    set_rls_context(rt, invited.id, invited_ws)
    qualified = rt.scalars(select(AuditLog).where(AuditLog.action.like("referral.%"))).all()
    assert [e.action for e in qualified] == ["referral.qualified"]
    assert str(alice.user_id) not in str(qualified[0].event_metadata)


def test_a_paying_referrer_gets_a_recorded_credit_and_no_grant(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    alice = matrix_tenants.alice
    owner.add(Subscription(
        workspace_id=alice.workspace_id, stripe_subscription_id=f"sub_live_{uuid4().hex}",
        stripe_customer_id="cus_alice", stripe_price_id="price_investor", plan="investor",
        status="active", current_period_end=NOW + timedelta(days=20)))
    owner.commit()
    _full_flow(rt, matrix_tenants)
    assert referrals.process_pending_rewards(rt, now=NOW)["rewarded"] == 1
    owner.expire_all()
    reward = owner.scalar(select(ReferralReward))
    assert (reward.reward_kind, reward.status) == ("stripe_credit", "earned")
    assert reward.grant_expires_at is None
    _as(rt, alice)
    assert resolve_entitlements(
        rt, edition=Edition.CLOUD, workspace_id=alice.workspace_id, now=NOW).source == "subscription"


def test_two_runners_cannot_reward_the_same_referral_twice(
    postgres_engine: Engine, rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    _, _, _, referral_id = _full_flow(rt, matrix_tenants)
    other, other_connection = _runtime(postgres_engine)
    try:
        # Runner 1 holds the referral row (uncommitted); runner 2 skips it.
        assert referrals._reward_one(rt, referral_id, NOW) == "rewarded"
        assert referrals._reward_one(other, referral_id, NOW) is None
        other.rollback()
        rt.commit()
        # Once committed, a later run sees it is done.
        assert referrals._reward_one(other, referral_id, NOW) is None
        other.rollback()
    finally:
        _release(other, other_connection)
    assert owner.scalar(text("SELECT count(*) FROM referral_rewards")) == 1
    assert owner.scalar(text(
        "SELECT count(*) FROM audit_logs WHERE action = 'referral.rewarded'")) == 1


# --- the API under isolation ------------------------------------------------------------------


def _app(postgres_engine: Engine) -> FastAPI:
    app = FastAPI()
    app.state.portfyl_edition = Edition.CLOUD
    app.add_exception_handler(RequestContextError, request_context_error_handler)
    app.include_router(referrals_router.router, prefix="/api")

    def override_get_db():
        session, connection = _runtime(postgres_engine)
        try:
            yield session
        finally:
            _release(session, connection)

    app.dependency_overrides[get_db] = override_get_db
    return app


def _client(postgres_engine: Engine, token: str, workspace_public_id) -> TestClient:
    client = TestClient(_app(postgres_engine), headers={"X-Workspace-ID": str(workspace_public_id)})
    client.cookies.set("portfyl_session", token)
    return client


def test_alice_never_sees_bobs_code_or_counts(
    postgres_engine: Engine, owner: Session, matrix_tenants: MatrixTenants
):
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    # Bob has a code, one invited friend and a recorded reward.
    bob_code = referrals.get_or_create_code(
        owner, user_id=bob.user_id, email="bob-matrix@example.com",
        workspace_id=bob.workspace_id, client_ip=None, now=NOW)
    friend = User(firebase_uid=f"fb-{uuid4().hex}", email=f"friend-{uuid4().hex}@example.com")
    owner.add(friend)
    owner.flush()
    referral = Referral(referrer_user_id=bob.user_id, referrer_workspace_id=bob.workspace_id,
                        referred_user_id=friend.id, status="rewarded", rewarded_at=NOW)
    owner.add(referral)
    owner.flush()
    owner.add(ReferralReward(referral_id=referral.id, workspace_id=bob.workspace_id,
                             reward_kind="stripe_credit", status="earned"))
    owner.commit()

    alice_client = _client(
        postgres_engine, matrix_tenants.session_token, alice.workspace_public_id)
    view = alice_client.get("/api/referrals/me")
    assert view.status_code == 200
    body = view.json()
    assert body["enabled"] is True and body["code"] != bob_code
    assert body["counts"] == {"joined": 0, "qualified": 0, "rewarded": 0}
    assert body["pending_rewards"] == 0
    assert bob_code not in view.text and str(friend.id) not in view.text

    # Naming Bob's workspace does not get Alice anywhere: she is no member.
    probe = _client(postgres_engine, matrix_tenants.session_token, bob.workspace_public_id)
    denied = probe.get("/api/referrals/me")
    assert denied.status_code == 404 and bob_code not in denied.text
    # And the unauthenticated call is refused.
    assert TestClient(_app(postgres_engine)).get("/api/referrals/me").status_code == 401


def test_the_invited_user_sees_nothing_about_the_referrer_and_the_referrer_only_counts(
    postgres_engine: Engine, rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    code, invited, invited_ws, _ = _full_flow(rt, matrix_tenants)
    referrals.process_pending_rewards(rt, now=NOW)
    invited_session = create_session(owner, invited.id)
    owner.commit()
    public_id = owner.scalar(text("SELECT public_id FROM workspaces WHERE id = :w"), {"w": invited_ws})

    invited_view = _client(postgres_engine, invited_session.raw_token, public_id).get(
        "/api/referrals/me").json()
    assert invited_view["counts"] == {"joined": 0, "qualified": 0, "rewarded": 0}
    text_ = str(invited_view)
    assert code not in text_ and str(matrix_tenants.alice.user_id) not in text_
    assert invited_view["code"] != code

    alice_view = _client(
        postgres_engine, matrix_tenants.session_token, matrix_tenants.alice.workspace_public_id,
    ).get("/api/referrals/me").json()
    assert alice_view["counts"] == {"joined": 1, "qualified": 1, "rewarded": 1}
    assert alice_view["code"] == code
    assert str(invited.id) not in str(alice_view) and "ref.friend" not in str(alice_view)


def test_the_switch_off_answers_disabled_under_real_rls(
    postgres_engine: Engine, matrix_tenants: MatrixTenants, monkeypatch
):
    monkeypatch.setenv("PORTFYL_REFERRALS_ENABLED", "0")
    client = _client(
        postgres_engine, matrix_tenants.session_token, matrix_tenants.alice.workspace_public_id)
    response = client.get("/api/referrals/me")
    assert response.status_code == 200 and response.json() == {"enabled": False}
