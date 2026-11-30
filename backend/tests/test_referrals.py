"""The referral program (backend/referrals.py): switch, codes, registration
guards, qualification, rewards, the yearly cap, entitlement order and the
`/api/referrals/me` route. Stripe is never involved: the program records
rewards and never calls it."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select

import referrals
import trials
from app_settings import set_workspace_setting
from database import get_db
from edition import Edition
from entitlements import PRIVATE_TEST_PLAN_SETTING_KEY, resolve_entitlements
from firebase_identity import VerifiedIdentity
from models import (
    AuditLog,
    Membership,
    Referral,
    ReferralCode,
    ReferralReward,
    Subscription,
    TrialGrant,
    User,
    Workspace,
)
from plans import PlanTier
from routers import auth as auth_router
from routers import referrals as referrals_router
from tenancy import RequestContext, get_request_context

NOW = datetime(2026, 11, 29, 12, 0, tzinfo=timezone.utc)
KEY = "test-only-trial-fingerprint-key-0000000001"
ENV = {
    "PORTFYL_EDITION": "cloud",
    "PORTFYL_REFERRALS_ENABLED": "1",
    "PORTFYL_TRIAL_FINGERPRINT_KEY": KEY,
}


@pytest.fixture
def on(monkeypatch):
    for name, value in ENV.items():
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("PORTFYL_BILLING_ENABLED", raising=False)


def _person(db, name: str, *, email: str | None = None) -> tuple[User, Workspace]:
    user = User(id=uuid4(), firebase_uid=f"fb-{name}", email=email or f"{name}@example.com")
    workspace = Workspace(id=uuid4(), name=f"{name} workspace")
    db.add_all([user, workspace])
    db.flush()
    db.add(Membership(user_id=user.id, workspace_id=workspace.id, role="owner", status="active"))
    db.flush()
    return user, workspace


def _code(db, user, workspace, *, ip: str | None = None, now=NOW) -> str:
    return referrals.get_or_create_code(
        db, user_id=user.id, email=user.email, workspace_id=workspace.id,
        client_ip=ip, now=now,
    )


def _register(db, referred, workspace, code, *, ip: str | None = None, now=NOW):
    return referrals.register_referral(
        db, user_id=referred.id, email=referred.email, workspace_id=workspace.id,
        raw_code=code, client_ip=ip, now=now,
    )


def _invite(db, referrer_ws_user, name, *, ip=None, now=NOW):
    """Referrer invites a new, clean person; returns (referred, ws, referral)."""
    referrer, referrer_ws = referrer_ws_user
    code = _code(db, referrer, referrer_ws)
    referred, ws = _person(db, name)
    return referred, ws, _register(db, referred, ws, code, ip=ip, now=now)


def _live_subscription(db, workspace, plan="investor", status="active"):
    db.add(Subscription(
        workspace_id=workspace.id, stripe_subscription_id=f"sub_{uuid4().hex[:8]}",
        stripe_customer_id="cus_x", stripe_price_id="price_x", plan=plan, status=status,
        current_period_end=NOW + timedelta(days=20),
    ))
    db.flush()


def _count(db, model) -> int:
    return db.scalar(select(func.count()).select_from(model))


def _qualify(db, referral):
    assert referrals.mark_qualified_if_paid(
        db, workspace_id=referral.referred_workspace_id, subscription_status="active", now=NOW,
    )


# --- the switch ---------------------------------------------------------------


def test_off_by_default_nothing_is_stored_or_rewarded(db_session, monkeypatch):
    monkeypatch.setenv("PORTFYL_EDITION", "cloud")
    monkeypatch.delenv("PORTFYL_REFERRALS_ENABLED", raising=False)
    referrer = _person(db_session, "a")
    referred, ws = _person(db_session, "b")
    assert not referrals.referrals_enabled()
    assert _register(db_session, referred, ws, "abcdefghijkl") is None
    assert not referrals.mark_qualified_if_paid(
        db_session, workspace_id=ws.id, subscription_status="active", now=NOW)
    assert referrals.process_pending_rewards(db_session, now=NOW) == {
        "rewarded": 0, "capped": 0, "errors": 0}
    assert referrals.run_maintenance(db_session, now=NOW) == {}
    assert _count(db_session, Referral) == 0
    assert referrer


def test_local_edition_and_missing_key_keep_it_off(monkeypatch):
    monkeypatch.setenv("PORTFYL_REFERRALS_ENABLED", "1")
    monkeypatch.setenv("PORTFYL_EDITION", "local")
    assert not referrals.referrals_enabled()
    monkeypatch.setenv("PORTFYL_EDITION", "cloud")
    assert referrals.referrals_enabled()
    monkeypatch.setenv("PORTFYL_TRIAL_FINGERPRINT_KEY", "short")
    assert not referrals.referrals_enabled()
    assert not referrals.referrals_enabled({"PORTFYL_REFERRALS_ENABLED": "1"})  # no edition


def test_the_stripe_credit_switch_is_off_and_changes_nothing(db_session, on, monkeypatch):
    assert referrals.stripe_credit_enabled() is False
    monkeypatch.setenv(referrals.STRIPE_CREDIT_ENABLED_ENV, "1")
    assert referrals.stripe_credit_enabled() is True
    payer = _person(db_session, "payer")
    _live_subscription(db_session, payer[1])
    _, _, referral = _invite(db_session, payer, "friend")
    _qualify(db_session, referral)
    referrals.process_pending_rewards(db_session, now=NOW)
    reward = db_session.scalar(select(ReferralReward))
    # Still only recorded: nothing applies it, switch on or off.
    assert (reward.reward_kind, reward.status, reward.applied_at) == ("stripe_credit", "earned", None)


# --- codes --------------------------------------------------------------------


def test_the_code_is_stable_opaque_and_only_its_hash_is_stored(db_session, on):
    user, ws = _person(db_session, "alice", email="alice.secret@example.com")
    first = _code(db_session, user, ws)
    second = _code(db_session, user, ws)
    assert first == second and len(first) == referrals.CODE_LENGTH
    assert first.isalnum() and first == first.lower()
    assert str(user.id).replace("-", "")[:8] not in first and "alice" not in first
    row = db_session.scalar(select(ReferralCode))
    assert _count(db_session, ReferralCode) == 1
    assert row.code_hash != first and first not in (row.email_fingerprint or "", row.code_hash)
    assert "alice" not in (row.email_fingerprint or "")
    other, other_ws = _person(db_session, "bob")
    assert _code(db_session, other, other_ws) != first


def test_the_link_uses_the_configured_base(monkeypatch):
    assert referrals.link_for("abc123") == "https://portfyl.com/?ref=abc123"
    monkeypatch.setenv(referrals.LINK_BASE_ENV, "https://example.test/")
    assert referrals.link_for("abc123") == "https://example.test/?ref=abc123"


@pytest.mark.parametrize("raw", [None, 5, ["x"], {"a": 1}, "", "  ", "ab", "x" * 65, "has space1", "bad/code1", "ünïcode12"])
def test_malformed_codes_normalise_to_none(raw):
    assert referrals.normalize_code(raw) is None


def test_a_well_formed_code_is_lowercased():
    assert referrals.normalize_code("  ABCDEF1234  ") == "abcdef1234"


# --- registration and the abuse guards ------------------------------------------


def test_registration_through_a_code_records_a_pending_referral(db_session, on):
    referrer = _person(db_session, "referrer")
    referred, ws, referral = _invite(db_session, referrer, "friend", ip="203.0.113.5")
    assert referral.status == "pending" and referral.reason is None
    assert referral.referrer_user_id == referrer[0].id
    assert referral.referred_user_id == referred.id and referral.referred_workspace_id == ws.id
    assert referral.ip_fingerprint and "203.0.113.5" not in referral.ip_fingerprint


@pytest.mark.parametrize("raw", [None, 5, "", "nosuchcode123", "x" * 80, {"a": 1}])
def test_a_bad_or_unknown_code_is_ignored_without_error(db_session, on, raw):
    _code(db_session, *_person(db_session, "referrer"))
    referred, ws = _person(db_session, "friend")
    assert _register(db_session, referred, ws, raw) is None
    assert _count(db_session, Referral) == 0


def test_a_user_cannot_refer_themselves(db_session, on):
    user, ws = _person(db_session, "solo")
    code = _code(db_session, user, ws)
    assert _register(db_session, user, ws, code) is None
    assert _count(db_session, Referral) == 0


def test_the_same_mailbox_under_another_alias_is_rejected_silently(db_session, on):
    referrer = _person(db_session, "a", email="first.last@gmail.com")
    code = _code(db_session, *referrer)
    twin, ws = _person(db_session, "twin", email="firstlast+promo@googlemail.com")
    referral = _register(db_session, twin, ws, code)
    assert referral is not None
    assert (referral.status, referral.reason) == ("rejected", "email_match")


def test_the_same_ip_as_the_referrer_is_rejected_within_the_window(db_session, on):
    referrer = _person(db_session, "a")
    code = _code(db_session, *referrer, ip="198.51.100.7")
    same, ws = _person(db_session, "same")
    referral = _register(db_session, same, ws, code, ip="198.51.100.7", now=NOW + timedelta(days=3))
    assert (referral.status, referral.reason) == ("rejected", "ip_match")
    other, ws2 = _person(db_session, "other")
    fine = _register(db_session, other, ws2, code, ip="198.51.100.8", now=NOW + timedelta(days=3))
    assert fine.status == "pending"


def test_the_referrer_ip_guard_expires_with_the_ip_window(db_session, on):
    referrer = _person(db_session, "a")
    code = _code(db_session, *referrer, ip="198.51.100.7")
    late, ws = _person(db_session, "late")
    referral = _register(
        db_session, late, ws, code, ip="198.51.100.7",
        now=NOW + referrals.IP_WINDOW + timedelta(days=1))
    assert referral.status == "pending"


def test_two_invitees_from_one_ip_of_one_referrer_are_rejected(db_session, on):
    referrer = _person(db_session, "a")
    code = _code(db_session, *referrer)
    first, ws1 = _person(db_session, "first")
    second, ws2 = _person(db_session, "second")
    assert _register(db_session, first, ws1, code, ip="203.0.113.9").status == "pending"
    again = _register(db_session, second, ws2, code, ip="203.0.113.9")
    assert (again.status, again.reason) == ("rejected", "ip_match")


def test_a_broken_database_step_never_fails_registration(db_session, on, monkeypatch):
    referrer = _person(db_session, "a")
    code = _code(db_session, *referrer)
    referred, ws = _person(db_session, "friend")

    def boom(*args, **kwargs):
        raise RuntimeError("db down")

    monkeypatch.setattr(referrals, "_guard_reason", boom)
    assert _register(db_session, referred, ws, code) is None
    assert _count(db_session, Referral) == 0


# --- /auth/session ------------------------------------------------------------------


class _Verifier:
    def __init__(self, uid="uid-new", email="new@example.com"):
        self.uid, self.email = uid, email

    def verify_id_token(self, token):
        return VerifiedIdentity(
            uid=self.uid, email=self.email, email_verified=True, display_name=None,
            sign_in_provider="password",
        )

    def password_updated_at(self, uid):
        return None


def _session_client(db_session, monkeypatch, verifier):
    import rate_limit
    import turnstile

    monkeypatch.setattr(auth_router, "set_rls_context", lambda *a, **k: None)
    monkeypatch.setattr(auth_router, "require_active_invite", lambda db, email: None)
    monkeypatch.setitem(rate_limit.RATE_LIMIT_RULES, "auth_session", None)
    monkeypatch.setattr(rate_limit, "consume_rate_limit", lambda **k: None)
    app = FastAPI()
    app.state.portfyl_edition = Edition.CLOUD
    app.state.turnstile_config = turnstile.TurnstileConfig(mode="off")
    app.add_exception_handler(auth_router.AuthAPIError, auth_router.auth_api_error_handler)
    app.include_router(auth_router.router, prefix="/api")
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[auth_router.get_identity_verifier] = lambda: verifier
    return TestClient(app)


def _sign_in(client, **body):
    return client.post(
        "/api/auth/session",
        json={"id_token": "tok", "terms_accepted": True, **body},
        headers={"CF-Connecting-IP": "203.0.113.77"},
    )


def test_session_exchange_stores_the_referral_for_a_new_account_only(db_session, on, monkeypatch):
    referrer = _person(db_session, "referrer")
    code = _code(db_session, *referrer)
    client = _session_client(db_session, monkeypatch, _Verifier())

    response = _sign_in(client, referral_code=code)
    assert response.status_code == 201 and response.json()["account_created"] is True
    assert "referral" not in response.text.lower() and code not in response.text
    assert "set-cookie" in response.headers and code not in response.headers["set-cookie"]
    referral = db_session.scalar(select(Referral))
    assert referral.status == "pending" and referral.referrer_user_id == referrer[0].id

    # The same person signing in again changes nothing, with or without a code.
    again = _sign_in(client, referral_code=code)
    assert again.status_code == 201 and again.json()["account_created"] is False
    assert _count(db_session, Referral) == 1


@pytest.mark.parametrize("raw", [5, ["x"], {"a": 1}, "", "nosuchcode123", "x" * 200])
def test_session_exchange_ignores_a_bad_code_without_a_difference(db_session, on, monkeypatch, raw):
    _code(db_session, *_person(db_session, "referrer"))
    client = _session_client(db_session, monkeypatch, _Verifier())
    response = _sign_in(client, referral_code=raw)
    assert response.status_code == 201 and response.json()["account_created"] is True
    assert _count(db_session, Referral) == 0


def test_session_exchange_stores_nothing_while_the_switch_is_off(db_session, monkeypatch):
    monkeypatch.setenv("PORTFYL_EDITION", "cloud")
    monkeypatch.delenv("PORTFYL_REFERRALS_ENABLED", raising=False)
    referrer = _person(db_session, "referrer")
    # The code is made while on, then the switch goes off.
    monkeypatch.setenv("PORTFYL_REFERRALS_ENABLED", "1")
    code = _code(db_session, *referrer)
    monkeypatch.setenv("PORTFYL_REFERRALS_ENABLED", "0")
    client = _session_client(db_session, monkeypatch, _Verifier())
    assert _sign_in(client, referral_code=code).status_code == 201
    assert _count(db_session, Referral) == 0


def test_a_rejected_invitee_sees_exactly_what_an_accepted_one_sees(db_session, on, monkeypatch):
    referrer = _person(db_session, "referrer", email="same.box@gmail.com")
    code = _code(db_session, *referrer)
    accepted = _session_client(db_session, monkeypatch, _Verifier("u1", "honest@example.com"))
    rejected = _session_client(db_session, monkeypatch, _Verifier("u2", "samebox+x@gmail.com"))
    good = _sign_in(accepted, referral_code=code)
    bad = _sign_in(rejected, referral_code=code)
    assert good.status_code == bad.status_code == 201
    assert set(good.json()) == set(bad.json())
    assert sorted(r.status for r in db_session.scalars(select(Referral))) == ["pending", "rejected"]


# --- qualification ---------------------------------------------------------------------


@pytest.mark.parametrize("status", ["trialing", "incomplete", "past_due", "unpaid", "canceled"])
def test_only_an_active_subscription_qualifies(db_session, on, status):
    _, ws, referral = _invite(db_session, _person(db_session, "a"), "friend")
    assert not referrals.mark_qualified_if_paid(
        db_session, workspace_id=ws.id, subscription_status=status, now=NOW)
    assert referral.status == "pending"


def test_qualification_happens_once_and_is_audited_without_personal_data(db_session, on):
    referrer = _person(db_session, "a")
    referred, ws, referral = _invite(db_session, referrer, "friend")
    assert referrals.mark_qualified_if_paid(
        db_session, workspace_id=ws.id, subscription_status="active", now=NOW)
    # A renewal webhook or the daily reconcile repeats the call: nothing changes.
    assert not referrals.mark_qualified_if_paid(
        db_session, workspace_id=ws.id, subscription_status="active", now=NOW + timedelta(days=30))
    db_session.refresh(referral)
    assert referral.status == "qualified" and referral.qualified_at is not None
    events = db_session.scalars(select(AuditLog).where(AuditLog.action == "referral.qualified")).all()
    assert len(events) == 1
    assert events[0].workspace_id == ws.id and events[0].actor_user_id == referred.id
    assert events[0].event_metadata == {}
    assert str(referrer[0].id) not in str(events[0].event_metadata)


def test_a_rejected_referral_never_qualifies(db_session, on):
    referrer = _person(db_session, "a", email="x.y@gmail.com")
    code = _code(db_session, *referrer)
    twin, ws = _person(db_session, "twin", email="xy@gmail.com")
    assert _register(db_session, twin, ws, code).status == "rejected"
    assert not referrals.mark_qualified_if_paid(
        db_session, workspace_id=ws.id, subscription_status="active", now=NOW)


def test_apply_subscription_qualifies_the_referral(db_session, on):
    from billing_config import BillingConfig
    from billing_sync import apply_subscription
    from models import BillingCustomer

    config = BillingConfig.from_env({
        "PORTFYL_BILLING_ENABLED": "1", "STRIPE_SECRET_KEY": "sk_test_unit",
        "STRIPE_WEBHOOK_SECRET": "whsec_unit", "PORTFYL_STRIPE_PRICE_INVESTOR": "price_investor",
        "PORTFYL_STRIPE_PRICE_PRO": "price_pro", "PORTFYL_APP_URL": "https://portfyl.example",
    })
    _, ws, referral = _invite(db_session, _person(db_session, "a"), "friend")
    db_session.add(BillingCustomer(workspace_id=ws.id, stripe_customer_id="cus_1"))
    db_session.flush()

    def remote(status):
        return {
            "id": "sub_1", "customer": "cus_1", "status": status, "metadata": {},
            "items": {"data": [{"price": {"id": "price_investor"},
                                "current_period_end": int((NOW + timedelta(days=30)).timestamp())}]},
        }

    apply_subscription(db_session, workspace_id=ws.id, remote=remote("incomplete"), config=config, now=NOW)
    assert referral.status == "pending"
    apply_subscription(db_session, workspace_id=ws.id, remote=remote("active"), config=config, now=NOW)
    assert referral.status == "qualified"


# --- rewards ----------------------------------------------------------------------------


def test_a_non_paying_referrer_gets_thirty_days_of_pro(db_session, on):
    referrer = _person(db_session, "a")
    _, _, referral = _invite(db_session, referrer, "friend")
    _qualify(db_session, referral)
    assert referrals.process_pending_rewards(db_session, now=NOW) == {
        "rewarded": 1, "capped": 0, "errors": 0}
    db_session.refresh(referral)
    reward = db_session.scalar(select(ReferralReward))
    assert referral.status == "rewarded" and referral.rewarded_at is not None
    assert (reward.reward_kind, reward.status, reward.workspace_id) == (
        "pro_grant", "granted", referrer[1].id)
    assert reward.grant_expires_at.replace(tzinfo=timezone.utc) == NOW + timedelta(days=30)
    assert referrals.pending_reward_count(db_session, referrer[0].id) == 0
    event = db_session.scalar(select(AuditLog).where(AuditLog.action == "referral.rewarded"))
    assert event.workspace_id == referrer[1].id and event.actor_user_id == referrer[0].id
    assert event.event_metadata == {"reward_kind": "pro_grant"}


def test_the_reward_is_idempotent(db_session, on):
    _, _, referral = _invite(db_session, _person(db_session, "a"), "friend")
    _qualify(db_session, referral)
    referrals.process_pending_rewards(db_session, now=NOW)
    for _ in range(3):  # repeated webhooks and reconcile runs
        assert referrals.process_pending_rewards(db_session, now=NOW + timedelta(days=1)) == {
            "rewarded": 0, "capped": 0, "errors": 0}
    assert _count(db_session, ReferralReward) == 1
    assert db_session.scalar(select(func.count()).select_from(AuditLog).where(
        AuditLog.action == "referral.rewarded")) == 1


def test_a_pending_referral_earns_nothing(db_session, on):
    _invite(db_session, _person(db_session, "a"), "friend")
    assert referrals.process_pending_rewards(db_session, now=NOW)["rewarded"] == 0
    assert _count(db_session, ReferralReward) == 0


def test_a_paying_referrer_only_has_a_stripe_credit_recorded(db_session, on):
    referrer = _person(db_session, "payer")
    _live_subscription(db_session, referrer[1])
    _, _, referral = _invite(db_session, referrer, "friend")
    _qualify(db_session, referral)
    referrals.process_pending_rewards(db_session, now=NOW)
    db_session.refresh(referral)
    reward = db_session.scalar(select(ReferralReward))
    assert referral.status == "rewarded"
    assert (reward.reward_kind, reward.status) == ("stripe_credit", "earned")
    assert reward.grant_expires_at is None and reward.granted_at is None
    assert referrals.pending_reward_count(db_session, referrer[0].id) == 1
    # No Pro grant: the entitlement is just the subscription.
    assert referrals.active_referral_grant(db_session, referrer[1].id, NOW) is None


def test_a_second_reward_starts_when_the_first_grant_ends(db_session, on):
    referrer = _person(db_session, "a")
    for name in ("f1", "f2"):
        _, _, referral = _invite(db_session, referrer, name, ip=f"203.0.113.{len(name) + ord(name[-1])}")
        _qualify(db_session, referral)
    referrals.process_pending_rewards(db_session, now=NOW)
    ends = sorted(r.grant_expires_at.replace(tzinfo=timezone.utc)
                  for r in db_session.scalars(select(ReferralReward)))
    assert ends == [NOW + timedelta(days=30), NOW + timedelta(days=60)]


def test_the_grant_starts_after_a_running_trial(db_session, on):
    referrer = _person(db_session, "a")
    trial_end = NOW + timedelta(days=4)
    db_session.add(TrialGrant(workspace_id=referrer[1].id, started_at=NOW - timedelta(days=6), ends_at=trial_end))
    db_session.flush()
    _, _, referral = _invite(db_session, referrer, "friend")
    _qualify(db_session, referral)
    referrals.process_pending_rewards(db_session, now=NOW)
    reward = db_session.scalar(select(ReferralReward))
    assert reward.grant_expires_at.replace(tzinfo=timezone.utc) == trial_end + timedelta(days=30)


def test_at_most_twelve_rewards_per_referrer_per_year(db_session, on):
    referrer = _person(db_session, "a")
    for n in range(13):
        _, _, referral = _invite(db_session, referrer, f"f{n}", ip=f"203.0.113.{n + 10}")
        _qualify(db_session, referral)
    result = referrals.process_pending_rewards(db_session, now=NOW)
    assert result["rewarded"] == 12 and result["capped"] == 1
    assert _count(db_session, ReferralReward) == 12
    counts = referrals.referral_counts(db_session, referrer[0].id)
    assert counts == {"joined": 13, "qualified": 13, "rewarded": 12}
    # A year later the window has moved on and the waiting referral is rewarded.
    later = NOW + referrals.REWARD_WINDOW + timedelta(days=1)
    assert referrals.process_pending_rewards(db_session, now=later)["rewarded"] == 1
    assert _count(db_session, ReferralReward) == 13


def test_the_cap_is_per_referrer(db_session, on):
    first, second = _person(db_session, "a"), _person(db_session, "b")
    for n in range(12):
        _, _, r = _invite(db_session, first, f"x{n}", ip=f"203.0.113.{n + 10}")
        _qualify(db_session, r)
    _, _, other = _invite(db_session, second, "y", ip="198.51.100.99")
    _qualify(db_session, other)
    result = referrals.process_pending_rewards(db_session, now=NOW)
    assert result["rewarded"] == 13 and result["capped"] == 0


def test_one_failure_does_not_stop_the_other_rewards(db_session, on, monkeypatch):
    referrer = _person(db_session, "a")
    for n in range(2):
        _, _, r = _invite(db_session, referrer, f"f{n}", ip=f"203.0.113.{n + 10}")
        _qualify(db_session, r)
    real = referrals._grant_start
    calls = {"n": 0}

    def flaky(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise RuntimeError("boom")
        return real(*args, **kwargs)

    monkeypatch.setattr(referrals, "_grant_start", flaky)
    result = referrals.process_pending_rewards(db_session, now=NOW)
    assert result["errors"] == 1 and result["rewarded"] == 1
    # The failed one is retried by the next run.
    assert referrals.process_pending_rewards(db_session, now=NOW)["rewarded"] == 1
    assert _count(db_session, ReferralReward) == 2


def test_a_referral_whose_broker_matches_the_referrer_is_rejected_silently(db_session, on):
    referrer = _person(db_session, "a")
    referred, ws, referral = _invite(db_session, referrer, "friend")
    env = {"PORTFYL_TRIAL_FINGERPRINT_KEY": KEY}
    for person in (referrer, (referred, ws)):
        trials.grant_trial(db_session, workspace_id=person[1].id, email=person[0].email,
                           now=NOW, env=env)
    account = ["a" * 64]
    assert trials.record_broker_marks(
        db_session, workspace_id=referrer[1].id, account_fingerprints=account,
        oldest_event_keys=[], now=NOW, env=env) is None
    assert referral.status == "pending"
    assert trials.record_broker_marks(
        db_session, workspace_id=ws.id, account_fingerprints=account,
        oldest_event_keys=[], now=NOW, env=env) == "broker_account_reused"
    db_session.refresh(referral)
    assert (referral.status, referral.reason) == ("rejected", "broker_account_reused")
    _qualify_fails = referrals.mark_qualified_if_paid(
        db_session, workspace_id=ws.id, subscription_status="active", now=NOW)
    assert _qualify_fails is False


def test_a_broker_match_with_a_stranger_leaves_the_referral_alone(db_session, on):
    referrer = _person(db_session, "a")
    _, ws, referral = _invite(db_session, referrer, "friend")
    stranger = _person(db_session, "stranger")
    env = {"PORTFYL_TRIAL_FINGERPRINT_KEY": KEY}
    for person in (stranger, (None, ws)):
        email = person[0].email if person[0] else "friend@example.com"
        trials.grant_trial(db_session, workspace_id=person[1].id, email=email, now=NOW, env=env)
    trials.record_broker_marks(db_session, workspace_id=stranger[1].id,
                               account_fingerprints=["b" * 64], oldest_event_keys=[], now=NOW, env=env)
    assert trials.record_broker_marks(
        db_session, workspace_id=ws.id, account_fingerprints=["b" * 64],
        oldest_event_keys=[], now=NOW, env=env) == "broker_account_reused"
    assert referral.status == "pending"


def test_old_ip_fingerprints_are_dropped(db_session, on):
    referrer = _person(db_session, "a")
    code = _code(db_session, *referrer, ip="198.51.100.7")
    _, _, referral = _invite(db_session, referrer, "friend", ip="203.0.113.5")
    row = db_session.scalar(select(ReferralCode))
    assert row.ip_fingerprint and referral.ip_fingerprint
    # created_at comes from the database clock (server_default now()), so pin both
    # timestamps to the test's fixed NOW; otherwise the test only passes on one day.
    row.ip_seen_at = NOW
    referral.created_at = NOW
    db_session.flush()
    assert referrals.purge_stale_fingerprints(db_session, NOW + timedelta(days=5)) == 0
    assert referrals.purge_stale_fingerprints(db_session, NOW + timedelta(days=31)) == 2
    db_session.refresh(row)
    db_session.refresh(referral)
    assert row.ip_fingerprint is None and referral.ip_fingerprint is None and code


# --- entitlement order ---------------------------------------------------------------------


def _resolve(db, workspace, now=NOW):
    return resolve_entitlements(db, edition=Edition.CLOUD, workspace_id=workspace.id, now=now)


def _grant_reward(db, workspace, *, ends: datetime):
    referrer, ws = _person(db, f"r{uuid4().hex[:6]}")
    referral = Referral(referrer_user_id=referrer.id, referrer_workspace_id=ws.id,
                        status="rewarded")
    db.add(referral)
    db.flush()
    db.add(ReferralReward(
        referral_id=referral.id, workspace_id=workspace.id, reward_kind="pro_grant",
        status="granted", earned_at=NOW, granted_at=NOW, grant_expires_at=ends))
    db.flush()


def test_an_active_referral_grant_means_pro(db_session, test_workspace):
    _grant_reward(db_session, test_workspace, ends=NOW + timedelta(days=10))
    result = _resolve(db_session, test_workspace)
    assert result.plan is PlanTier.PRO and result.source == "referral"
    assert result.effective_until == NOW + timedelta(days=10)


def test_an_ended_referral_grant_falls_back_to_free(db_session, test_workspace):
    _grant_reward(db_session, test_workspace, ends=NOW - timedelta(seconds=1))
    result = _resolve(db_session, test_workspace)
    assert (result.plan, result.source) == (PlanTier.FREE, "free")


def test_resolution_order_subscription_test_trial_referral_free(db_session, test_workspace, monkeypatch):
    monkeypatch.delenv("PORTFYL_BILLING_ENABLED", raising=False)
    _grant_reward(db_session, test_workspace, ends=NOW + timedelta(days=10))
    assert _resolve(db_session, test_workspace).source == "referral"

    db_session.add(TrialGrant(workspace_id=test_workspace.id, started_at=NOW - timedelta(days=1),
                              ends_at=NOW + timedelta(days=9)))
    db_session.flush()
    assert _resolve(db_session, test_workspace).source == "trial"  # trial beats the grant

    set_workspace_setting(db_session, test_workspace.id, PRIVATE_TEST_PLAN_SETTING_KEY, "investor")
    selected = _resolve(db_session, test_workspace)
    assert (selected.source, selected.plan) == ("test_selection", PlanTier.INVESTOR)

    _live_subscription(db_session, test_workspace, plan="investor")
    paid = _resolve(db_session, test_workspace)
    assert (paid.source, paid.plan) == ("subscription", PlanTier.INVESTOR)  # beats everything


def test_a_live_subscription_beats_a_referral_grant_and_the_grant_outlives_it(db_session, test_workspace):
    _grant_reward(db_session, test_workspace, ends=NOW + timedelta(days=40))
    sub_row = Subscription(
        workspace_id=test_workspace.id, stripe_subscription_id="sub_a", stripe_customer_id="c",
        stripe_price_id="p", plan="investor", status="active", current_period_end=NOW + timedelta(days=5))
    db_session.add(sub_row)
    db_session.flush()
    assert _resolve(db_session, test_workspace).source == "subscription"
    sub_row.status, sub_row.ended_at = "canceled", NOW
    db_session.flush()
    # The grant never stopped running; it simply shows again once Stripe stops.
    assert _resolve(db_session, test_workspace).source == "referral"


def test_a_workspace_never_sees_another_workspaces_grant(db_session, test_workspace):
    other = Workspace(id=uuid4(), name="other")
    db_session.add(other)
    db_session.flush()
    _grant_reward(db_session, other, ends=NOW + timedelta(days=10))
    assert _resolve(db_session, test_workspace).source == "free"


# --- /api/referrals/me ------------------------------------------------------------------------


def _me_client(db_session, user, workspace):
    app = FastAPI()
    app.state.portfyl_edition = Edition.CLOUD
    app.include_router(referrals_router.router, prefix="/api")
    membership = db_session.scalar(select(Membership).where(Membership.user_id == user.id))
    context = RequestContext(user=user, workspace=workspace, membership=membership, session=None)
    app.dependency_overrides[get_request_context] = lambda: context
    app.dependency_overrides[get_db] = lambda: db_session
    return TestClient(app)


def test_me_says_disabled_while_the_switch_is_off(db_session, monkeypatch):
    monkeypatch.setenv("PORTFYL_EDITION", "cloud")
    monkeypatch.delenv("PORTFYL_REFERRALS_ENABLED", raising=False)
    user, ws = _person(db_session, "a")
    response = _me_client(db_session, user, ws).get("/api/referrals/me")
    assert response.status_code == 200 and response.json() == {"enabled": False}
    assert _count(db_session, ReferralCode) == 0


def test_me_returns_the_documented_shape_and_always_the_same_code(db_session, on):
    user, ws = _person(db_session, "a")
    client = _me_client(db_session, user, ws)
    first = client.get("/api/referrals/me").json()
    second = client.get("/api/referrals/me").json()
    assert first == second
    assert set(first) == {"enabled", "code", "link", "counts", "pending_rewards", "limit_per_year"}
    assert first["enabled"] is True and first["limit_per_year"] == 12
    assert first["link"] == f"https://portfyl.com/?ref={first['code']}"
    assert first["counts"] == {"joined": 0, "qualified": 0, "rewarded": 0}
    assert first["pending_rewards"] == 0
    assert _count(db_session, ReferralCode) == 1


def test_me_shows_counts_only_never_who_joined_or_rejections(db_session, on):
    referrer = _person(db_session, "referrer", email="ref.erer@gmail.com")
    client = _me_client(db_session, *referrer)
    code = client.get("/api/referrals/me").json()["code"]
    friend, fws = _person(db_session, "friend")
    # Three invitees reuse the referrer's mailbox (rejected silently).
    twin, tws = _person(db_session, "twin", email="referer+x@gmail.com")
    clone, cws = _person(db_session, "clone", email="re.fe.rer@googlemail.com")
    bad, bws = _person(db_session, "bad", email="referer@gmail.com")
    for person, ws in ((friend, fws), (twin, tws), (clone, cws)):
        _register(db_session, person, ws, code)
    mirror = _register(db_session, bad, bws, code)
    assert mirror is not None
    referral = db_session.scalar(select(Referral).where(Referral.referred_user_id == friend.id))
    _qualify(db_session, referral)
    referrals.process_pending_rewards(db_session, now=NOW)

    payload = client.get("/api/referrals/me").json()
    assert payload["counts"] == {"joined": 4, "qualified": 1, "rewarded": 1}
    text = str(payload).lower()
    for secret in ("friend", "twin", "clone", "example.com", str(friend.id), "reject", "reason"):
        assert secret not in text


def test_a_rejected_invitee_does_not_change_what_the_referrer_sees_beyond_joined(db_session, on):
    referrer = _person(db_session, "referrer", email="same.box@gmail.com")
    client = _me_client(db_session, *referrer)
    code = client.get("/api/referrals/me").json()["code"]
    twin, ws = _person(db_session, "twin", email="samebox@gmail.com")
    assert _register(db_session, twin, ws, code).status == "rejected"
    payload = client.get("/api/referrals/me").json()
    assert payload["counts"] == {"joined": 1, "qualified": 0, "rewarded": 0}
    assert "reject" not in str(payload).lower()


def test_alice_never_sees_bobs_code_or_counts(db_session, on):
    alice, bob = _person(db_session, "alice"), _person(db_session, "bob")
    alice_client, bob_client = _me_client(db_session, *alice), _me_client(db_session, *bob)
    bob_view = bob_client.get("/api/referrals/me").json()
    _, _, referral = _invite(db_session, bob, "bobs-friend")
    _qualify(db_session, referral)
    alice_view = alice_client.get("/api/referrals/me").json()
    assert alice_view["code"] != bob_view["code"]
    assert alice_view["counts"] == {"joined": 0, "qualified": 0, "rewarded": 0}
    assert bob_client.get("/api/referrals/me").json()["counts"]["joined"] == 1


def test_the_invited_user_sees_nothing_about_their_referrer(db_session, on):
    referrer = _person(db_session, "referrer-secret")
    referred, ws, _ = _invite(db_session, referrer, "invited")
    view = _me_client(db_session, referred, ws).get("/api/referrals/me").json()
    assert view["counts"] == {"joined": 0, "qualified": 0, "rewarded": 0}
    text = str(view).lower()
    assert "referrer" not in text and str(referrer[0].id) not in text
    assert view["code"] != _code(db_session, *referrer)
