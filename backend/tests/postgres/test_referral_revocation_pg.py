"""Referral revocation and the Stripe credit under real PostgreSQL (migration 0038).

Runs as the real NOBYPASSRLS `portfyl_runtime` role (like test_referrals_rls.py)
and proves: the migration (head, columns, widened CHECKs, grants), the whole
Stripe-credit life cycle across two tenants with a stateful fake Stripe client,
the revocation of an applied discount (only OUR discount goes, a foreign one
stays) and of a consumed one (kept, nothing charged back), the row locks that
serialise a revocation with the reward pass and with a second revocation (real
connections, real threads), a deleted referrer, the stacking of Pro grants,
and that nothing about the invitee reaches the referrer.

Fixture order: `matrix_tenants` must come before the runtime session in every
signature (same reason as test_referrals_rls.py)."""

from __future__ import annotations

import threading
import time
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

import referral_credit
import referrals
from billing_sync import scope_to_workspace
from database import EXPECTED_ALEMBIC_HEAD, get_db, set_rls_context
from edition import Edition
from entitlements import resolve_entitlements
from models import (
    AuditLog,
    Referral,
    ReferralReward,
    Subscription,
    User,
    Workspace,
)
from routers import referrals as referrals_router
from stripe_client import StripeError
from tenancy import RequestContextError, request_context_error_handler
from tests.postgres.conftest import BACKEND_ROOT, MatrixTenants

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
KEY = "test-only-trial-fingerprint-key-0000000001"
ALICE_SUB = "sub_alice_live"
COUPON = "coupon_test"
FOREIGN = {"id": "di_pre", "coupon": "coupon_other"}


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


@pytest.fixture
def credit_on(monkeypatch):
    monkeypatch.setenv("PORTFYL_REFERRAL_STRIPE_CREDIT_ENABLED", "1")
    monkeypatch.setenv("PORTFYL_REFERRAL_COUPON_ID", COUPON)


# --- sessions ------------------------------------------------------------------------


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


# --- a stateful fake Stripe -------------------------------------------------------------


class FakeStripe:
    """Just the calls `referral_credit` makes, with the state Stripe would keep:
    the discounts on the subscription and the invoices that used some up."""

    def __init__(self, subscription_id: str = ALICE_SUB, discounts: list[dict] | None = None):
        self.sid = subscription_id
        self.discounts: list[dict] = [dict(d) for d in (discounts or [])]
        self.invoices: list[dict] = []
        self.calls: list[tuple] = []
        self.writes: list[dict] = []
        self.fail_writes = 0           # raise a Stripe error on the next N writes
        self.during_write = None       # called inside a write, before it takes effect
        self._counter = 0

    def retrieve_subscription(self, sid):
        self.calls.append(("retrieve_subscription", sid))
        return {"id": sid, "status": "active", "cancel_at_period_end": False, "schedule": None}

    def retrieve_schedule(self, schedule_id):
        self.calls.append(("retrieve_schedule", schedule_id))
        return {"id": schedule_id, "status": "completed"}

    def list_subscription_discounts(self, sid):
        self.calls.append(("list_subscription_discounts", sid))
        return [dict(d) for d in self.discounts]

    def set_subscription_discounts(self, sid, *, keep_discount_ids, add_coupon_id, idempotency_key):
        self.calls.append(("set_subscription_discounts", sid))
        if self.fail_writes:
            self.fail_writes -= 1
            raise StripeError("boom", status=500, transient=True)
        if self.during_write is not None:
            hook, self.during_write = self.during_write, None
            hook()
        kept = [d for d in self.discounts if d["id"] in keep_discount_ids]
        if add_coupon_id:
            self._counter += 1
            kept.append({"id": f"di_{self._counter}", "coupon": add_coupon_id})
        self.discounts = kept
        self.writes.append({"keep": list(keep_discount_ids), "add": add_coupon_id, "key": idempotency_key})
        return [dict(d) for d in self.discounts]

    def list_subscription_invoices(self, sid, *, limit=12):
        self.calls.append(("list_subscription_invoices", sid))
        return [dict(i) for i in self.invoices]

    def consume(self, discount_id: str) -> None:
        """An invoice was cut with the discount: it is gone from the subscription
        and shows on the invoice."""
        self.discounts = [d for d in self.discounts if d["id"] != discount_id]
        self.invoices.append({"id": f"in_{len(self.invoices) + 1}", "created": 1, "discount_ids": [discount_id]})


# --- helpers ---------------------------------------------------------------------------------


def _alice_code(rt: Session, tenants: MatrixTenants) -> str:
    _as(rt, tenants.alice)
    code = referrals.get_or_create_code(
        rt, user_id=tenants.alice.user_id, email="alice-referrer@example.com",
        workspace_id=tenants.alice.workspace_id, client_ip="198.51.100.20", now=NOW,
    )
    rt.commit()
    return code


def _alice_pays(owner: Session, tenants: MatrixTenants) -> None:
    owner.add(Subscription(
        workspace_id=tenants.alice.workspace_id, stripe_subscription_id=ALICE_SUB,
        stripe_customer_id="cus_alice", stripe_price_id="price_investor", plan="investor",
        status="active", current_period_end=NOW + timedelta(days=20)))
    owner.commit()


def _bob_qualified(rt: Session, tenants: MatrixTenants) -> UUID:
    """Alice invites Bob through her real code; Bob's workspace pays. Returns the
    referral id (state `qualified`)."""
    code = _alice_code(rt, tenants)
    referral = referrals.register_referral(
        rt, user_id=tenants.bob.user_id, email="bob-referred@example.com",
        workspace_id=tenants.bob.workspace_id, raw_code=code, client_ip="203.0.113.77", now=NOW)
    assert referral is not None and referral.status == "pending"
    referral_id = referral.id
    rt.commit()
    scope_to_workspace(rt, tenants.bob.workspace_id)  # what the Stripe webhook does
    assert referrals.mark_qualified_if_paid(
        rt, workspace_id=tenants.bob.workspace_id, subscription_status="active", now=NOW)
    rt.commit()
    return referral_id


def _referral(owner: Session, referral_id: UUID) -> Referral:
    owner.expire_all()
    return owner.get(Referral, referral_id)


def _reward(owner: Session, referral_id: UUID) -> ReferralReward | None:
    owner.expire_all()
    return owner.scalar(select(ReferralReward).where(ReferralReward.referral_id == referral_id))


def _audit_as(rt: Session, tenant, like: str) -> list[AuditLog]:
    _as(rt, tenant)
    rows = rt.scalars(select(AuditLog).where(AuditLog.action.like(like)).order_by(AuditLog.id)).all()
    rt.rollback()
    return rows


def _paying_alice_with_credit(rt, owner, tenants, fake: FakeStripe | None = None):
    """Alice pays; Bob qualifies; the reward is a Stripe credit that gets
    applied. Returns (referral_id, fake)."""
    _alice_pays(owner, tenants)
    referral_id = _bob_qualified(rt, tenants)
    assert referrals.process_pending_rewards(rt, now=NOW) == {"rewarded": 1, "capped": 0, "errors": 0}
    reward = _reward(owner, referral_id)
    assert (reward.reward_kind, reward.status) == ("stripe_credit", "earned")
    fake = fake or FakeStripe(discounts=[FOREIGN])
    summary = referral_credit.apply_stripe_credits(rt, fake, now=NOW)
    assert summary["credit_applied"] == 1, summary
    reward = _reward(owner, referral_id)
    assert reward.status == "applied" and reward.stripe_subscription_id == ALICE_SUB
    assert reward.stripe_discount_id == "di_1"
    return referral_id, fake


class _Worker(threading.Thread):
    """Runs `fn(session)` on its own runtime-role connection and commits."""

    def __init__(self, engine: Engine, fn):
        super().__init__(daemon=True)
        self.engine, self.fn = engine, fn
        self.result = None
        self.error: BaseException | None = None

    def run(self):
        session, connection = _runtime(self.engine)
        try:
            session.execute(text("SET lock_timeout = '9s'"))
            self.result = self.fn(session)
            session.commit()
        except BaseException as exc:  # noqa: BLE001 - reported to the test
            self.error = exc
            session.rollback()
        finally:
            _release(session, connection)


def _wait_for_lock_waiter(engine: Engine, timeout: float = 6.0) -> bool:
    """True once some backend is waiting on a row lock."""
    deadline = time.monotonic() + timeout
    with engine.connect() as connection:
        while time.monotonic() < deadline:
            waiting = connection.execute(text(
                "SELECT count(*) FROM pg_stat_activity "
                "WHERE datname = current_database() AND wait_event_type = 'Lock'")).scalar()
            connection.rollback()
            if waiting:
                return True
            time.sleep(0.05)
    return False


def _dump(row) -> str:
    return " ".join(str(getattr(row, c.key)) for c in row.__table__.columns)


# --- 1. migration 0038 -------------------------------------------------------------------------


def test_the_head_is_0038_and_matches_the_expected_constant():
    script = ScriptDirectory.from_config(Config(str(BACKEND_ROOT / "alembic.ini")))
    assert script.get_heads() == [EXPECTED_ALEMBIC_HEAD] == ["0038_referral_revocation"]
    assert script.get_revision("0038_referral_revocation").down_revision == "0037_transactions_finite_numbers"


def test_the_new_columns_exist_with_the_right_nullability_and_default(postgres_session: Session):
    rows = postgres_session.execute(text(
        "SELECT table_name, column_name, is_nullable, column_default, data_type "
        "FROM information_schema.columns "
        "WHERE table_name IN ('referrals', 'referral_rewards')")).all()
    columns = {(r.table_name, r.column_name): r for r in rows}
    for table, column in (
        ("referrals", "revoked_at"),
        ("referral_rewards", "stripe_subscription_id"),
        ("referral_rewards", "stripe_discount_id"),
        ("referral_rewards", "consumed_at"),
        ("referral_rewards", "revoked_at"),
        ("referral_rewards", "revocation_settled_at"),
    ):
        assert columns[(table, column)].is_nullable == "YES", (table, column)
    attempts = columns[("referral_rewards", "apply_attempts")]
    assert attempts.is_nullable == "NO"
    assert attempts.data_type == "integer"
    assert str(attempts.column_default).strip("'()") == "0"
    assert columns[("referrals", "revoked_at")].data_type == "timestamp with time zone"


def test_the_widened_checks_accept_the_new_statuses_and_still_refuse_a_bogus_one(
    owner: Session, matrix_tenants: MatrixTenants
):
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    referral = Referral(referrer_user_id=alice.user_id, referrer_workspace_id=alice.workspace_id,
                        referred_user_id=bob.user_id, status="revoked")
    owner.add(referral)
    owner.flush()
    for status in ("pending", "qualified", "rewarded", "rejected", "revoked"):
        owner.execute(text("UPDATE referrals SET status = :s WHERE id = :i"),
                      {"s": status, "i": referral.id})
    with pytest.raises(IntegrityError):
        with owner.begin_nested():
            owner.execute(text("UPDATE referrals SET status = 'bogus' WHERE id = :i"), {"i": referral.id})

    reward = ReferralReward(referral_id=referral.id, workspace_id=alice.workspace_id,
                            reward_kind="stripe_credit", status="earned")
    owner.add(reward)
    owner.flush()
    assert reward.apply_attempts == 0  # the server default
    for status in ("earned", "granted", "applied", "consumed", "revoked", "revoked_late"):
        owner.execute(text("UPDATE referral_rewards SET status = :s WHERE id = :i"),
                      {"s": status, "i": reward.id})
    for bad in ("bogus", "refunded", "REVOKED"):
        with pytest.raises(IntegrityError):
            with owner.begin_nested():
                owner.execute(text("UPDATE referral_rewards SET status = :s WHERE id = :i"),
                              {"s": bad, "i": reward.id})
    owner.rollback()


def test_the_runtime_role_can_update_the_new_columns_but_still_cannot_delete(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    referral = Referral(referrer_user_id=alice.user_id, referrer_workspace_id=alice.workspace_id,
                        referred_user_id=bob.user_id)
    owner.add(referral)
    owner.flush()
    reward = ReferralReward(referral_id=referral.id, workspace_id=alice.workspace_id,
                            reward_kind="stripe_credit", status="earned")
    owner.add(reward)
    owner.commit()
    referral_id, reward_id = referral.id, reward.id

    for table, column in (
        ("referrals", "revoked_at"),
        ("referral_rewards", "stripe_subscription_id"),
        ("referral_rewards", "stripe_discount_id"),
        ("referral_rewards", "apply_attempts"),
        ("referral_rewards", "consumed_at"),
        ("referral_rewards", "revoked_at"),
        ("referral_rewards", "revocation_settled_at"),
    ):
        assert rt.scalar(text("SELECT has_column_privilege('portfyl_runtime', :t, :c, 'UPDATE')"),
                         {"t": table, "c": column}) is True, (table, column)

    assert rt.execute(text("UPDATE referrals SET revoked_at = now(), status = 'revoked' WHERE id = :i"),
                      {"i": referral_id}).rowcount == 1
    assert rt.execute(text(
        "UPDATE referral_rewards SET stripe_subscription_id = 'sub_x', stripe_discount_id = 'di_x', "
        "apply_attempts = 3, consumed_at = now(), revoked_at = now(), revocation_settled_at = now(), "
        "status = 'revoked_late' WHERE id = :i"), {"i": reward_id}).rowcount == 1
    rt.commit()
    stored = _reward(owner, referral_id)
    assert (stored.status, stored.apply_attempts, stored.stripe_discount_id) == ("revoked_late", 3, "di_x")
    assert stored.revocation_settled_at is not None

    for table in ("referrals", "referral_rewards"):
        with pytest.raises(DBAPIError):
            rt.execute(text(f"DELETE FROM {table}"))
        rt.rollback()
    assert rt.scalar(text("SELECT has_table_privilege('portfyl_runtime', 'referral_rewards', 'DELETE')")) is False


# --- 2. the full flow across two tenants, then a revocation ----------------------------------------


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


def test_applied_credit_is_taken_off_again_on_revocation_and_nothing_leaks_to_alice(
    postgres_engine: Engine, rt: Session, owner: Session, matrix_tenants: MatrixTenants, credit_on
):
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    referral_id, fake = _paying_alice_with_credit(rt, owner, matrix_tenants)
    # The credit went on next to the discount Alice already had; the write
    # kept the foreign one.
    assert [d["coupon"] for d in fake.discounts] == ["coupon_other", COUPON]
    assert fake.writes[0]["keep"] == ["di_pre"]
    assert fake.writes[0]["key"].startswith("referral-credit-")

    revoked_at = NOW + timedelta(days=2)
    result = referrals.revoke_for_referred_workspace(
        rt, bob.workspace_id, reason="withdrawal", now=revoked_at)
    rt.commit()
    assert result is not None and (result.outcome, result.settlement_owed) == ("cancelled", True)
    reward = _reward(owner, referral_id)
    assert (reward.status, reward.revoked_at, reward.revocation_settled_at) == ("revoked", revoked_at, None)
    referral = _referral(owner, referral_id)
    assert (referral.status, referral.reason, referral.revoked_at) == ("revoked", "withdrawal", revoked_at)
    assert referral.rewarded_at == NOW  # still uses its slot of the yearly cap
    assert [d["id"] for d in fake.discounts] == ["di_pre", "di_1"]  # Stripe not touched yet

    summary = referral_credit.settle_revocations(rt, fake, now=revoked_at)
    assert summary == {"settled": 1, "settle_deferred": 0, "settle_errors": 0}
    # Only OUR discount went; Alice's own one is still there.
    assert fake.discounts == [FOREIGN]
    assert fake.writes[-1]["keep"] == ["di_pre"] and fake.writes[-1]["add"] is None
    reward = _reward(owner, referral_id)
    assert reward.status == "revoked" and reward.revocation_settled_at == revoked_at
    # A second run has nothing left to do and does not call Stripe again.
    calls = len(fake.calls)
    assert referral_credit.settle_revocations(rt, fake, now=revoked_at)["settled"] == 0
    assert len(fake.calls) == calls

    # The event is in ALICE's workspace, she can read it, and it names nobody.
    events = _audit_as(rt, alice, "referral.revoked")
    assert len(events) == 1
    event = events[0]
    assert event.event_metadata == {"outcome": "cancelled", "reward_kind": "stripe_credit", "reason": "withdrawal"}
    assert event.workspace_id == alice.workspace_id and event.actor_user_id == alice.user_id
    assert event.target_id == str(referral.public_id)
    bob_email = owner.scalar(select(User.email).where(User.id == bob.user_id))
    bob_uid = owner.scalar(select(User.firebase_uid).where(User.id == bob.user_id))
    for secret in (str(bob.user_id), str(bob.workspace_id), str(bob.workspace_public_id), bob_email, bob_uid,
                   "bob-referred@example.com"):
        assert secret not in _dump(event)
        assert secret not in str(event.event_metadata)
    # Bob can never read it: his workspace holds only his own `referral.qualified`.
    bobs = _audit_as(rt, bob, "referral.%")
    assert {e.action for e in bobs} == {"referral.qualified"}
    assert str(alice.user_id) not in " ".join(_dump(e) for e in bobs)
    assert _audit_as(rt, bob, "referral.revoked") == []

    # What Alice may see: counts only, no sign of Bob, a refund or a revocation.
    assert referrals.referral_counts(rt, alice.user_id) == {"joined": 1, "qualified": 0, "rewarded": 0}
    rt.rollback()
    client = TestClient(_app(postgres_engine), headers={"X-Workspace-ID": str(alice.workspace_public_id)})
    client.cookies.set("portfyl_session", matrix_tenants.session_token)
    response = client.get("/api/referrals/me")
    assert response.status_code == 200
    body = response.json()
    assert body["counts"] == {"joined": 1, "qualified": 0, "rewarded": 0}
    assert body["pending_rewards"] == 0
    for leak in (str(bob.user_id), str(bob.workspace_id), str(bob.workspace_public_id), bob_email,
                 "revoked", "withdrawal", "refund", "rejected"):
        assert leak not in response.text


def test_a_failing_stripe_call_leaves_the_revocation_owed_and_the_retry_finishes_it(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants, credit_on
):
    bob = matrix_tenants.bob
    referral_id, fake = _paying_alice_with_credit(rt, owner, matrix_tenants)
    referrals.revoke_for_referred_workspace(rt, bob.workspace_id, reason="refunded", now=NOW + timedelta(days=1))
    rt.commit()

    fake.fail_writes = 1
    summary = referral_credit.settle_revocations(rt, fake, now=NOW + timedelta(days=1))
    assert summary == {"settled": 0, "settle_deferred": 0, "settle_errors": 1}
    reward = _reward(owner, referral_id)
    assert reward.status == "revoked" and reward.revocation_settled_at is None
    assert any(d["coupon"] == COUPON for d in fake.discounts)
    assert _audit_as(rt, matrix_tenants.alice, "referral.revoked") == []

    # No client at all (billing off): it waits, it does not settle.
    assert referral_credit.settle_revocations(rt, None, now=NOW)["settle_deferred"] == 1
    assert _reward(owner, referral_id).revocation_settled_at is None

    assert referral_credit.settle_revocations(rt, fake, now=NOW + timedelta(days=2))["settled"] == 1
    assert fake.discounts == [FOREIGN]
    assert [e.event_metadata["reason"] for e in _audit_as(rt, matrix_tenants.alice, "referral.revoked")] == ["refunded"]


def test_a_revocation_that_lands_while_stripe_is_being_called_still_removes_the_discount(
    postgres_engine: Engine, rt: Session, owner: Session, matrix_tenants: MatrixTenants, credit_on
):
    """The apply step holds no lock across the Stripe call. If the referral is
    revoked in that gap, the discount that then lands must be taken off again."""
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    _alice_pays(owner, matrix_tenants)
    referral_id = _bob_qualified(rt, matrix_tenants)
    referrals.process_pending_rewards(rt, now=NOW)
    fake = FakeStripe(discounts=[FOREIGN])

    def revoke_elsewhere():
        other, connection = _runtime(postgres_engine)
        try:
            assert referrals.revoke_for_referred_workspace(
                other, bob.workspace_id, reason="withdrawal", now=NOW + timedelta(hours=1)) is not None
            other.commit()
        finally:
            _release(other, connection)

    fake.during_write = revoke_elsewhere
    summary = referral_credit.apply_stripe_credits(rt, fake, now=NOW)
    assert summary["credit_applied"] == 0
    reward = _reward(owner, referral_id)
    assert reward.status == "revoked"
    assert (reward.stripe_subscription_id, reward.stripe_discount_id) == (ALICE_SUB, "di_1")
    assert reward.revocation_settled_at is None
    assert any(d["coupon"] == COUPON for d in fake.discounts)

    assert referral_credit.settle_revocations(rt, fake, now=NOW + timedelta(hours=2))["settled"] == 1
    assert fake.discounts == [FOREIGN]
    assert len(_audit_as(rt, alice, "referral.revoked")) == 1


def test_a_revoked_credit_that_was_never_applied_needs_no_stripe_call_and_is_never_applied(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants, credit_on
):
    _alice_pays(owner, matrix_tenants)
    referral_id = _bob_qualified(rt, matrix_tenants)
    referrals.process_pending_rewards(rt, now=NOW)
    assert _reward(owner, referral_id).status == "earned"
    result = referrals.revoke_for_referred_workspace(
        rt, matrix_tenants.bob.workspace_id, reason="withdrawal", now=NOW)
    rt.commit()
    assert result.outcome == "cancelled"
    fake = FakeStripe(discounts=[FOREIGN])
    assert referral_credit.apply_stripe_credits(rt, fake, now=NOW)["credit_applied"] == 0
    assert referral_credit.settle_revocations(rt, None, now=NOW)["settled"] == 1  # no client needed
    assert fake.calls == [] and fake.discounts == [FOREIGN]
    assert _reward(owner, referral_id).status == "revoked"


# --- 3. a discount that an invoice already used is kept ---------------------------------------------


def test_a_consumed_credit_is_kept_on_revocation_and_nothing_is_charged_back(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants, credit_on
):
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    referral_id, fake = _paying_alice_with_credit(rt, owner, matrix_tenants)

    fake.consume("di_1")
    summary = referral_credit.sync_applied_credits(rt, fake, now=NOW + timedelta(days=10))
    assert summary["credit_consumed"] == 1
    reward = _reward(owner, referral_id)
    assert reward.status == "consumed" and reward.consumed_at == NOW + timedelta(days=10)

    revoked_at = NOW + timedelta(days=12)
    result = referrals.revoke_for_referred_workspace(rt, bob.workspace_id, reason="refunded", now=revoked_at)
    rt.commit()
    assert result is not None and (result.outcome, result.settlement_owed) == ("too_late", True)
    reward = _reward(owner, referral_id)
    assert (reward.status, reward.revoked_at) == ("revoked_late", revoked_at)
    assert _referral(owner, referral_id).status == "revoked"

    calls, writes = list(fake.calls), list(fake.writes)
    assert referral_credit.settle_revocations(rt, fake, now=revoked_at)["settled"] == 1
    assert fake.calls == calls and fake.writes == writes  # not one Stripe request
    assert fake.discounts == [FOREIGN]
    reward = _reward(owner, referral_id)
    assert reward.status == "revoked_late" and reward.revocation_settled_at == revoked_at
    event = _audit_as(rt, alice, "referral.revoked")
    assert [e.event_metadata for e in event] == [
        {"outcome": "too_late", "reward_kind": "stripe_credit", "reason": "refunded"}]
    assert referral_credit.settle_revocations(rt, fake, now=revoked_at)["settled"] == 0


def test_a_discount_that_vanished_between_revocation_and_settlement_is_recognised_as_used(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants, credit_on
):
    """Applied, revoked, and THEN an invoice used the discount before the
    settlement ran: the settlement finds it on an invoice and keeps it."""
    referral_id, fake = _paying_alice_with_credit(rt, owner, matrix_tenants)
    referrals.revoke_for_referred_workspace(
        rt, matrix_tenants.bob.workspace_id, reason="withdrawal", now=NOW + timedelta(days=1))
    rt.commit()
    fake.consume("di_1")
    writes = len(fake.writes)
    assert referral_credit.settle_revocations(rt, fake, now=NOW + timedelta(days=2))["settled"] == 1
    assert len(fake.writes) == writes
    assert _reward(owner, referral_id).status == "revoked_late"


# --- 4. concurrency: the row locks of the referrer chain ----------------------------------------------


def test_a_reward_pass_skips_a_referral_that_is_being_revoked_and_never_rewards_it_afterwards(
    postgres_engine: Engine, rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    bob = matrix_tenants.bob
    referral_id = _bob_qualified(rt, matrix_tenants)

    # Session A revokes and keeps its transaction open.
    result = referrals.revoke_for_referred_workspace(rt, bob.workspace_id, reason="withdrawal", now=NOW)
    assert result is not None and result.settlement_owed is False  # nothing was rewarded yet

    worker = _Worker(postgres_engine, lambda s: referrals.process_pending_rewards(s, now=NOW))
    worker.start()
    worker.join(8)
    assert not worker.is_alive(), "the reward pass blocked on a row that is being revoked"
    assert worker.error is None, worker.error
    assert worker.result == {"rewarded": 0, "capped": 0, "errors": 0}  # skip_locked
    assert owner.scalar(text("SELECT count(*) FROM referral_rewards")) == 0

    rt.commit()
    again = _Worker(postgres_engine, lambda s: referrals.process_pending_rewards(s, now=NOW))
    again.start()
    again.join(8)
    assert again.error is None and again.result == {"rewarded": 0, "capped": 0, "errors": 0}
    referral = _referral(owner, referral_id)
    assert referral.status == "revoked" and referral.rewarded_at is None
    assert owner.scalar(text("SELECT count(*) FROM referral_rewards")) == 0
    assert owner.scalar(text("SELECT count(*) FROM audit_logs WHERE action = 'referral.rewarded'")) == 0


def test_a_revocation_that_waits_for_a_reward_in_flight_ends_with_a_revoked_referral_and_no_live_reward(
    postgres_engine: Engine, rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    referral_id = _bob_qualified(rt, matrix_tenants)

    # Session B is in the middle of rewarding (uncommitted: holds the row locks).
    assert referrals._reward_one(rt, referral_id, NOW) == "rewarded"

    revoke_now = NOW + timedelta(hours=1)
    worker = _Worker(postgres_engine, lambda s: referrals.revoke_for_referred_workspace(
        s, bob.workspace_id, reason="withdrawal", now=revoke_now))
    worker.start()
    assert _wait_for_lock_waiter(postgres_engine), "the revocation never reached the row lock"
    assert worker.is_alive()  # blocked behind the reward, not racing it
    rt.commit()
    worker.join(10)
    assert not worker.is_alive() and worker.error is None, worker.error

    result = worker.result
    assert result is not None and (result.outcome, result.settlement_owed) == ("cancelled", True)
    referral = _referral(owner, referral_id)
    assert referral.status == "revoked" and referral.reason == "withdrawal"
    reward = _reward(owner, referral_id)
    assert reward is not None and reward.status == "revoked"
    assert reward.grant_expires_at <= revoke_now and reward.revoked_at == revoke_now
    # No path leaves a rewarded referral with a live reward.
    assert referrals.active_referral_grant(owner, alice.workspace_id, revoke_now + timedelta(minutes=1)) is None
    _as(rt, alice)
    entitlements = resolve_entitlements(
        rt, edition=Edition.CLOUD, workspace_id=alice.workspace_id, now=revoke_now + timedelta(minutes=1))
    assert entitlements.source == "free"
    rt.rollback()


def test_two_parallel_revocations_of_one_referral_end_with_exactly_one_effective_revocation(
    postgres_engine: Engine, rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    referral_id = _bob_qualified(rt, matrix_tenants)
    assert referrals.process_pending_rewards(rt, now=NOW)["rewarded"] == 1

    first_at, second_at = NOW + timedelta(days=1), NOW + timedelta(days=2)
    first = referrals.revoke_for_referred_workspace(rt, bob.workspace_id, reason="withdrawal", now=first_at)
    assert first is not None  # uncommitted: it holds the chain locks

    worker = _Worker(postgres_engine, lambda s: referrals.revoke_for_referred_workspace(
        s, bob.workspace_id, reason="account_deleted", now=second_at))
    worker.start()
    assert _wait_for_lock_waiter(postgres_engine), "the second revocation never waited"
    assert worker.is_alive()
    rt.commit()
    worker.join(10)
    assert not worker.is_alive() and worker.error is None, worker.error
    assert worker.result is None  # it saw the first one and did nothing

    referral = _referral(owner, referral_id)
    assert (referral.status, referral.reason, referral.revoked_at) == ("revoked", "withdrawal", first_at)
    reward = _reward(owner, referral_id)
    assert (reward.status, reward.revoked_at, reward.grant_expires_at) == ("revoked", first_at, first_at)
    assert owner.scalar(text("SELECT count(*) FROM referral_rewards")) == 1

    assert referral_credit.settle_revocations(rt, None, now=second_at)["settled"] == 1
    assert referral_credit.settle_revocations(rt, None, now=second_at)["settled"] == 0
    events = _audit_as(rt, alice, "referral.revoked")
    assert [e.event_metadata for e in events] == [
        {"outcome": "cancelled", "reward_kind": "pro_grant", "reason": "withdrawal"}]
    # A third, sequential call is a no-op as well.
    assert referrals.revoke_for_referred_workspace(rt, bob.workspace_id, reason="refunded", now=second_at) is None
    rt.rollback()


# --- 5. the referrer is gone ----------------------------------------------------------------------------


def test_revoking_after_the_referrer_was_deleted_returns_none_and_does_not_raise(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    alice, bob = matrix_tenants.alice, matrix_tenants.bob
    _bob_qualified(rt, matrix_tenants)
    assert owner.scalar(text("SELECT count(*) FROM referrals")) == 1

    owner.execute(text("DELETE FROM users WHERE id = :u"), {"u": alice.user_id})
    owner.execute(text("DELETE FROM workspaces WHERE id = :w"), {"w": alice.workspace_id})
    owner.commit()
    assert owner.scalar(text("SELECT count(*) FROM referrals")) == 0  # cascaded with the referrer

    assert referrals.revoke_for_referred_workspace(rt, bob.workspace_id, reason="withdrawal", now=NOW) is None
    rt.commit()  # the caller's transaction is still usable
    assert referral_credit.settle_revocations(rt, None, now=NOW) == {
        "settled": 0, "settle_deferred": 0, "settle_errors": 0}


# --- 6. stacked Pro grants --------------------------------------------------------------------------------


def _three_stacked_grants(rt: Session, owner: Session, tenants: MatrixTenants):
    """Three invitees whose qualifying referrals are rewarded in turn: Alice (not
    paying) gets three 30-day grants stacked to NOW+30d, +60d and +90d. Returns
    [(invitee workspace id, referral id)] in that order."""
    _alice_code(rt, tenants)
    invitees = []
    for index in range(3):
        user = User(firebase_uid=f"fb-stack-{uuid4().hex}", email=f"stack-{index}-{uuid4().hex}@example.com")
        workspace = Workspace(name=f"Invitee {index}")
        owner.add_all([user, workspace])
        owner.flush()
        referral = Referral(
            referrer_user_id=tenants.alice.user_id, referrer_workspace_id=tenants.alice.workspace_id,
            referred_user_id=user.id, referred_workspace_id=workspace.id, status="qualified",
            qualified_at=NOW - timedelta(minutes=10 - index))
        owner.add(referral)
        owner.flush()
        invitees.append((workspace.id, referral.id))
    owner.commit()
    assert referrals.process_pending_rewards(rt, now=NOW) == {"rewarded": 3, "capped": 0, "errors": 0}
    ends = [_reward(owner, referral_id).grant_expires_at for _, referral_id in invitees]
    assert ends == [NOW + timedelta(days=30), NOW + timedelta(days=60), NOW + timedelta(days=90)]
    return invitees


def _source_at(rt: Session, tenants: MatrixTenants, when: datetime) -> str:
    _as(rt, tenants.alice)
    source = resolve_entitlements(
        rt, edition=Edition.CLOUD, workspace_id=tenants.alice.workspace_id, now=when).source
    rt.rollback()
    return source


def test_revoking_the_running_first_grant_pulls_the_stacked_ones_forward_by_the_unused_days(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    """Revoked 10 days in: the first grant ends at NOW+10d. The second followed it
    without a gap, so it now runs NOW+10d..+40d; the third NOW+40d..+70d."""
    invitees = _three_stacked_grants(rt, owner, matrix_tenants)
    day = lambda n: NOW + timedelta(days=n)  # noqa: E731

    result = referrals.revoke_for_referred_workspace(
        rt, invitees[0][0], reason="withdrawal", now=day(10))
    rt.commit()
    assert result is not None and result.outcome == "cancelled"
    first, second, third = (_reward(owner, referral_id) for _, referral_id in invitees)
    assert (first.status, first.grant_expires_at) == ("revoked", day(10))
    assert (second.status, second.grant_expires_at) == ("granted", day(40))
    assert (third.status, third.grant_expires_at) == ("granted", day(70))

    assert _source_at(rt, matrix_tenants, day(10) + timedelta(hours=1)) == "referral"
    assert _source_at(rt, matrix_tenants, day(39)) == "referral"
    assert _source_at(rt, matrix_tenants, day(69)) == "referral"
    assert _source_at(rt, matrix_tenants, day(71)) == "free"  # the 90-day end is gone
    assert _source_at(rt, matrix_tenants, day(75)) == "free"


def test_revoking_a_grant_that_has_not_started_yet_only_moves_the_ones_behind_it(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    invitees = _three_stacked_grants(rt, owner, matrix_tenants)
    day = lambda n: NOW + timedelta(days=n)  # noqa: E731
    assert referrals.revoke_for_referred_workspace(
        rt, invitees[1][0], reason="withdrawal", now=day(10)) is not None
    rt.commit()
    first, second, third = (_reward(owner, referral_id) for _, referral_id in invitees)
    assert (first.status, first.grant_expires_at) == ("granted", day(30))
    assert (second.status, second.grant_expires_at) == ("revoked", day(10))  # old instances see it as ended
    assert (third.status, third.grant_expires_at) == ("granted", day(60))  # 30 days after the first
    assert _source_at(rt, matrix_tenants, day(59)) == "referral"
    assert _source_at(rt, matrix_tenants, day(61)) == "free"


def test_revoking_a_grant_that_already_ran_out_keeps_it_and_moves_nothing(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    invitees = _three_stacked_grants(rt, owner, matrix_tenants)
    day = lambda n: NOW + timedelta(days=n)  # noqa: E731
    result = referrals.revoke_for_referred_workspace(rt, invitees[0][0], reason="refunded", now=day(45))
    rt.commit()
    assert result.outcome == "too_late"
    first, second, third = (_reward(owner, referral_id) for _, referral_id in invitees)
    assert (first.status, first.grant_expires_at) == ("revoked_late", day(30))
    assert (second.grant_expires_at, third.grant_expires_at) == (day(60), day(90))
    assert _source_at(rt, matrix_tenants, day(80)) == "referral"


# --- the yearly cap counts revoked referrals -------------------------------------------------------------


def test_a_revoked_rewarded_referral_still_uses_its_slot_of_the_yearly_cap(
    rt: Session, owner: Session, matrix_tenants: MatrixTenants
):
    alice = matrix_tenants.alice
    _alice_code(rt, matrix_tenants)

    def referral(status: str, *, rewarded: bool, qualified_minutes: int = 0) -> Referral:
        return Referral(
            referrer_user_id=alice.user_id, referrer_workspace_id=alice.workspace_id, status=status,
            qualified_at=NOW - timedelta(minutes=qualified_minutes),
            rewarded_at=NOW - timedelta(days=5) if rewarded else None)

    rows = [referral("rewarded", rewarded=True) for _ in range(referrals.MAX_REWARDS_PER_YEAR - 1)]
    rows.append(referral("revoked", rewarded=True))      # paid, then got the money back
    waiting = referral("qualified", rewarded=False, qualified_minutes=5)
    owner.add_all(rows + [waiting])
    owner.commit()
    assert referrals.process_pending_rewards(rt, now=NOW) == {"rewarded": 0, "capped": 1, "errors": 0}

    # A revoked referral that never earned anything does not count.
    owner.execute(text("UPDATE referrals SET rewarded_at = NULL WHERE status = 'revoked'"))
    owner.commit()
    assert referrals.process_pending_rewards(rt, now=NOW) == {"rewarded": 1, "capped": 0, "errors": 0}
