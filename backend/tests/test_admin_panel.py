"""Read-only admin panel (W10 items 195 and 160), cloud edition only.

Access control and audit come first: an identity outside PORTFYL_ADMIN_USER_IDS
(or nobody at all) gets the same 404 as an unknown address, an allowlisted one
gets 200 and one `admin.view.<page>` audit row, the local edition has no route
and every non-GET method is 405. The metrics run on the in-memory SQLite
session; the PostgreSQL suite (real RLS) is a CHECK.md item because the test
container was not available in this wave."""
from __future__ import annotations

import importlib
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

import edge_trust
import rate_limit
import tenancy
from auth import SESSION_COOKIE_NAME, create_session
from database import get_db
from edition import Edition, operator_surface_allowed
from models import (
    AuditLog,
    BrokerConnection,
    JobRun,
    Membership,
    Portfolio,
    StripeEvent,
    Subscription,
    TrialGrant,
    User,
    Workspace,
)
from rate_limit import RateLimitRule
from routers import admin as admin_router

NOW = datetime.now(timezone.utc)


@pytest.fixture(autouse=True)
def _cloud_and_no_rls(monkeypatch):
    # The admin surface exists only in the cloud edition; resolve_entitlements
    # also needs it. SQLite has no set_config, so the RLS context is a no-op.
    monkeypatch.setenv("PORTFYL_EDITION", "cloud")
    monkeypatch.delenv("PORTFYL_BILLING_ENABLED", raising=False)
    monkeypatch.delenv("PORTFYL_ADMIN_USER_IDS", raising=False)
    monkeypatch.setattr(tenancy, "set_rls_context", lambda *a, **k: None)


def make_app(db_session) -> FastAPI:
    app = FastAPI()
    app.state.portfyl_edition = Edition.CLOUD
    app.state.job_max_ages = {"alerts": timedelta(hours=4), "billing_reconcile": timedelta(hours=26)}
    app.include_router(admin_router.router, prefix="/api")
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[admin_router.get_admin_data_db] = lambda: db_session
    return app


@pytest.fixture
def client(db_session):
    return TestClient(make_app(db_session))


def person(db, name: str, *, verified: bool = True, created_at=None) -> tuple[User, Workspace]:
    user = User(
        id=uuid4(), firebase_uid=f"fb-{name}", email=f"{name}@Example-Mail.test".lower(),
        email_verified_at=NOW if verified else None,
        created_at=created_at or NOW - timedelta(days=1),
    )
    workspace = Workspace(id=uuid4(), name=f"{name} ws", created_at=created_at or NOW - timedelta(days=1))
    db.add_all([user, workspace])
    db.flush()
    db.add(Membership(user_id=user.id, workspace_id=workspace.id, role="owner", status="active"))
    db.flush()
    return user, workspace


def broker(workspace, portfolio, name, created_at=None, **extra) -> BrokerConnection:
    # Raw ciphertext columns: the cloud edition's real cipher needs a KMS key,
    # and the panel must never decrypt anything anyway.
    return BrokerConnection(
        workspace_id=workspace.id, portfolio_id=portfolio.id, broker=name,
        api_key_ciphertext=b"SUPERSECRETKEY123456", api_key_key_version="test",
        created_at=created_at, **extra,
    )


def log_in(client: TestClient, db, user) -> None:
    issued = create_session(db, user.id)
    db.flush()
    client.cookies.clear()
    client.cookies.set(SESSION_COOKIE_NAME, issued.raw_token)


def allow(monkeypatch, *users) -> None:
    monkeypatch.setenv("PORTFYL_ADMIN_USER_IDS", ",".join(str(u.id) for u in users))


def admin_actions(db) -> list[str]:
    return list(db.scalars(
        select(AuditLog.action).where(AuditLog.action.like("admin.view.%")).order_by(AuditLog.created_at, AuditLog.id)
    ))


PAGES = {
    "overview": "/api/admin/overview",
    "users": "/api/admin/users",
    "health": "/api/admin/health",
    "first-value": "/api/admin/first-value",
}


# --- access control ----------------------------------------------------------

@pytest.mark.parametrize("page", PAGES)
def test_anonymous_gets_the_same_404_as_an_unknown_address(client, db_session, page):
    unknown = client.get("/api/admin/does-not-exist")
    response = client.get(PAGES[page])
    assert response.status_code == 404
    assert response.json() == unknown.json()
    assert admin_actions(db_session) == []


@pytest.mark.parametrize("page", PAGES)
def test_a_signed_in_user_outside_the_allowlist_gets_404_not_403(client, db_session, monkeypatch, page):
    admin, _ = person(db_session, "boss")
    normal, _ = person(db_session, "normal")
    allow(monkeypatch, admin)
    log_in(client, db_session, normal)
    response = client.get(PAGES[page])
    assert response.status_code == 404
    assert response.json() == client.get("/api/admin/does-not-exist").json()
    assert admin_actions(db_session) == []


def test_an_empty_or_unset_allowlist_means_nobody(client, db_session, monkeypatch):
    user, _ = person(db_session, "boss")
    log_in(client, db_session, user)
    assert client.get(PAGES["overview"]).status_code == 404  # unset
    monkeypatch.setenv("PORTFYL_ADMIN_USER_IDS", "")
    assert client.get(PAGES["overview"]).status_code == 404
    monkeypatch.setenv("PORTFYL_ADMIN_USER_IDS", " , ,")
    assert client.get(PAGES["overview"]).status_code == 404


def test_garbage_entries_are_ignored_and_the_rest_still_work(client, db_session, monkeypatch):
    user, _ = person(db_session, "boss")
    monkeypatch.setenv("PORTFYL_ADMIN_USER_IDS", f"not-a-uuid, {user.id} ,boss@example.test")
    log_in(client, db_session, user)
    assert client.get(PAGES["overview"]).status_code == 200


def test_an_email_in_the_allowlist_grants_nothing(client, db_session, monkeypatch):
    user, _ = person(db_session, "boss")
    monkeypatch.setenv("PORTFYL_ADMIN_USER_IDS", user.email)
    log_in(client, db_session, user)
    assert client.get(PAGES["overview"]).status_code == 404


def test_an_unverified_or_disabled_identity_is_refused_even_when_listed(client, db_session, monkeypatch):
    user, _ = person(db_session, "boss", verified=False)
    allow(monkeypatch, user)
    log_in(client, db_session, user)
    assert client.get(PAGES["overview"]).status_code == 404
    user.email_verified_at = NOW
    user.disabled_at = NOW
    db_session.flush()
    assert client.get(PAGES["overview"]).status_code == 404


@pytest.mark.parametrize("page", PAGES)
def test_an_allowlisted_admin_gets_200_and_exactly_one_audit_row(client, db_session, monkeypatch, page):
    admin, workspace = person(db_session, "boss")
    allow(monkeypatch, admin)
    log_in(client, db_session, admin)

    response = client.get(PAGES[page])

    assert response.status_code == 200
    rows = list(db_session.scalars(select(AuditLog).where(AuditLog.action.like("admin.view.%"))))
    assert [row.action for row in rows] == [f"admin.view.{page}"]
    assert rows[0].actor_user_id == admin.id
    assert rows[0].workspace_id == workspace.id
    # Only the page number and size: never anything the page showed.
    assert set(rows[0].event_metadata) <= {"page", "page_size"}


def test_every_view_is_audited_again(client, db_session, monkeypatch):
    admin, _ = person(db_session, "boss")
    allow(monkeypatch, admin)
    log_in(client, db_session, admin)
    for _ in range(3):
        assert client.get(PAGES["overview"]).status_code == 200
    assert admin_actions(db_session) == ["admin.view.overview"] * 3


@pytest.mark.parametrize("method", ["post", "put", "patch", "delete"])
@pytest.mark.parametrize("page", PAGES)
def test_every_non_get_method_is_405_even_for_an_admin(client, db_session, monkeypatch, method, page):
    admin, _ = person(db_session, "boss")
    allow(monkeypatch, admin)
    log_in(client, db_session, admin)
    assert getattr(client, method)(PAGES[page]).status_code == 405
    assert admin_actions(db_session) == []


def test_the_router_has_only_get_routes():
    for route in admin_router.router.routes:
        assert set(route.methods) <= {"GET", "HEAD"}, route.path


# --- edition registration ----------------------------------------------------

def test_operator_surface_is_cloud_only():
    assert operator_surface_allowed(Edition.CLOUD, "admin_panel") is True
    assert operator_surface_allowed(Edition.LOCAL, "admin_panel") is False
    with pytest.raises(KeyError):
        operator_surface_allowed(Edition.CLOUD, "nope")


def test_the_panel_is_not_advertised_in_the_public_capability_list():
    from edition import capability_payload

    for edition in Edition:
        payload = capability_payload(edition)
        assert "admin_panel" not in payload["capabilities"]
        assert "admin_panel" not in payload["classifications"]


def _reload_main(monkeypatch, edition: str):
    monkeypatch.setenv("PORTFYL_EDITION", edition)
    import main

    return importlib.reload(main)


def test_local_edition_has_no_admin_route(monkeypatch):
    main = _reload_main(monkeypatch, "local")
    monkeypatch.setenv("PORTFYL_ADMIN_USER_IDS", str(uuid4()))
    assert not [p for p in main.app.openapi()["paths"] if p.startswith("/api/admin")]
    assert TestClient(main.app).get("/api/admin/overview").status_code == 404


def test_cloud_edition_mounts_the_admin_routes_and_hides_them_from_anonymous(monkeypatch):
    try:
        monkeypatch.setattr(edge_trust, "EDGE_TOKEN", "test-edge-token")
        monkeypatch.setattr(
            rate_limit, "RATE_LIMIT_RULES",
            {"global": RateLimitRule(name="global", limit=1000, window_seconds=60)},
        )
        monkeypatch.setattr(rate_limit, "consume_rate_limit", lambda **kwargs: None)
        main = _reload_main(monkeypatch, "cloud")
        paths = set(main.app.openapi()["paths"])
        assert {f"/api/admin/{name}" for name in PAGES} <= paths
        # Documented methods: GET only.
        for name in PAGES:
            assert set(main.app.openapi()["paths"][f"/api/admin/{name}"]) == {"get"}
        headers = {"X-Portfyl-Edge-Token": "test-edge-token", "CF-Connecting-IP": "203.0.113.9"}
        client = TestClient(main.app)
        anonymous = client.get("/api/admin/overview", headers=headers)
        unknown = client.get("/api/admin/nope", headers=headers)
        assert anonymous.status_code == 404
        assert anonymous.json() == unknown.json()
    finally:
        _reload_main(monkeypatch, "local")


# --- is_admin flag in the account payload -------------------------------------

def test_is_admin_is_true_only_for_the_allowlisted_user(db_session, monkeypatch):
    from routers.auth import _account_payload

    monkeypatch.setattr("routers.auth.set_rls_context", lambda *a, **k: None)
    admin, _ = person(db_session, "boss")
    normal, _ = person(db_session, "normal")
    allow(monkeypatch, admin)
    assert _account_payload(db_session, admin, "csrf")["user"]["is_admin"] is True
    assert _account_payload(db_session, normal, "csrf")["user"]["is_admin"] is False
    # Local edition: never, even for a listed id.
    monkeypatch.setenv("PORTFYL_EDITION", "local")
    assert _account_payload(db_session, admin, "csrf")["user"]["is_admin"] is False


# --- data: what the pages show -------------------------------------------------

def _signed_in_admin(client, db_session, monkeypatch):
    admin, workspace = person(db_session, "boss")
    allow(monkeypatch, admin)
    log_in(client, db_session, admin)
    return admin, workspace


def _subscribe(db, workspace, plan, status="active"):
    db.add(Subscription(
        workspace_id=workspace.id, stripe_subscription_id=f"sub_{uuid4().hex}", stripe_customer_id="cus_x",
        stripe_price_id="price_x", plan=plan, status=status,
    ))
    db.flush()


def test_overview_counts_users_plans_and_trials(client, db_session, monkeypatch):
    _signed_in_admin(client, db_session, monkeypatch)
    _u, paid_ws = person(db_session, "paid")
    _subscribe(db_session, paid_ws, "pro")
    _u, investor_ws = person(db_session, "investor")
    _subscribe(db_session, investor_ws, "investor", status="past_due")
    _u, trial_ws = person(db_session, "trialist")
    db_session.add(TrialGrant(workspace_id=trial_ws.id, started_at=NOW - timedelta(days=1), ends_at=NOW + timedelta(days=9)))
    _u, expired_ws = person(db_session, "expired")
    db_session.add(TrialGrant(workspace_id=expired_ws.id, started_at=NOW - timedelta(days=20), ends_at=NOW - timedelta(days=10)))
    old, _ = person(db_session, "old", created_at=NOW - timedelta(days=60))
    db_session.flush()

    body = client.get(PAGES["overview"]).json()

    assert body["users"]["total"] == 6
    assert body["users"]["new_7d"] == 5
    assert body["users"]["new_30d"] == 5
    assert body["workspaces"]["total"] == 6
    assert body["workspaces"]["truncated"] is False
    # boss, expired, old and (past_due without grace) investor fall to Free.
    assert body["plans"]["distribution"] == {"free": 4, "investor": 0, "pro": 1 + 1}
    assert body["plans"]["sources"]["trial"] == 1
    assert body["plans"]["subscription_status"] == {"active": 1, "past_due": 1}
    assert body["trials"]["active"] == 1


def test_users_list_is_masked_paginated_and_free_of_raw_data(client, db_session, monkeypatch):
    _signed_in_admin(client, db_session, monkeypatch)
    for index in range(4):
        person(db_session, f"user{index}", created_at=NOW - timedelta(hours=index + 2))
    db_session.flush()

    first = client.get("/api/admin/users?page=1&page_size=2").json()
    second = client.get("/api/admin/users?page=2&page_size=2").json()
    third = client.get("/api/admin/users?page=3&page_size=2").json()

    assert first["total"] == 5 and first["page"] == 1 and first["page_size"] == 2
    assert [len(first["items"]), len(second["items"]), len(third["items"])] == [2, 2, 1]
    seen = [item["id"] for page in (first, second, third) for item in page["items"]]
    assert len(set(seen)) == 5
    item = first["items"][0]
    assert set(item) == {
        "id", "email_masked", "email_verified", "created_at", "disabled", "plan", "plan_source", "last_seen_at",
    }
    assert item["email_masked"].startswith(("b", "u")) and "***@example-mail.test" in item["email_masked"]
    text = str([first, second, third])
    for name in ("boss", "user0", "user1", "user2", "user3"):
        assert f"{name}@" not in text
    assert item["plan"] == "free"


def test_users_page_size_is_capped_and_bad_input_is_422(client, db_session, monkeypatch):
    _signed_in_admin(client, db_session, monkeypatch)
    assert client.get("/api/admin/users?page_size=100000").status_code == 422
    assert client.get("/api/admin/users?page=0").status_code == 422


def test_users_list_shows_plan_and_last_seen(client, db_session, monkeypatch):
    admin, _ = _signed_in_admin(client, db_session, monkeypatch)
    payer, ws = person(db_session, "payer")
    _subscribe(db_session, ws, "investor")
    issued = create_session(db_session, payer.id)
    db_session.flush()
    from auth import _digest
    from models import AuthSession
    row = db_session.scalars(select(AuthSession).where(AuthSession.token_digest == _digest(issued.raw_token))).one()
    row.last_seen_at = NOW - timedelta(hours=3)
    db_session.flush()

    items = {i["id"]: i for i in client.get("/api/admin/users").json()["items"]}

    assert items[str(payer.id)]["plan"] == "investor"
    assert items[str(payer.id)]["plan_source"] == "subscription"
    assert items[str(payer.id)]["last_seen_at"] is not None
    assert items[str(admin.id)]["plan"] == "free"


def test_health_reports_jobs_backlog_and_database(client, db_session, monkeypatch):
    _signed_in_admin(client, db_session, monkeypatch)
    db_session.add(JobRun(job_name="alerts", last_success_at=NOW - timedelta(minutes=5)))
    db_session.add(JobRun(job_name="billing_reconcile", last_success_at=NOW - timedelta(hours=30)))
    db_session.add_all([
        StripeEvent(stripe_event_id="evt_1", event_type="x", status="failed"),
        StripeEvent(stripe_event_id="evt_2", event_type="x", status="quarantined"),
        StripeEvent(stripe_event_id="evt_3", event_type="x", status="processed"),
    ])
    db_session.flush()

    body = client.get(PAGES["health"]).json()

    assert body["database"]["status"] == "ok"
    jobs = body["scheduler"]["jobs"]
    assert jobs["alerts"]["status"] == "ok"
    assert jobs["billing_reconcile"]["status"] == "stale"
    assert body["scheduler"]["status"] == "degraded"
    assert body["backlog"]["stripe_events"] == {"received": 0, "failed": 1, "quarantined": 1}
    assert set(body["providers"]) == {"yahoo", "brevo", "stripe", "firebase"}
    assert "error" not in str(body).lower().replace("error_type", "")


def _import_audit(db, workspace, user, at):
    db.add(AuditLog(
        workspace_id=workspace.id, actor_user_id=user.id, action="portfolio.import.committed",
        created_at=at, event_metadata={"imported": 3},
    ))
    db.flush()


def test_first_value_median_p90_and_never_reached(client, db_session, monkeypatch):
    _signed_in_admin(client, db_session, monkeypatch)
    created = NOW - timedelta(days=10)
    # Time to first value: 1 h, 2 h, 3 h, 10 h by import; 5 h by broker; one never.
    for index, hours in enumerate((1, 2, 3, 10)):
        user, ws = person(db_session, f"imp{index}", created_at=created)
        _import_audit(db_session, ws, user, created + timedelta(hours=hours))
    user, ws = person(db_session, "broker", created_at=created)
    portfolio = Portfolio(workspace_id=ws.id, name="P", is_default=True)
    db_session.add(portfolio)
    db_session.flush()
    db_session.add(broker(ws, portfolio, "trading212", created + timedelta(hours=5)))
    # Import at 40 h and a broker connection at 60 h: the earlier one wins.
    user, ws = person(db_session, "both", created_at=created)
    _import_audit(db_session, ws, user, created + timedelta(hours=40))
    other = Portfolio(workspace_id=ws.id, name="P", is_default=True)
    db_session.add(other)
    db_session.flush()
    db_session.add(broker(ws, other, "ibkr", created + timedelta(hours=60)))
    person(db_session, "never", created_at=created)
    # Outside the 30-day window, inside the 90-day one.
    old, old_ws = person(db_session, "old", created_at=NOW - timedelta(days=50))
    _import_audit(db_session, old_ws, old, NOW - timedelta(days=50) + timedelta(hours=7))
    db_session.flush()

    body = client.get(PAGES["first-value"]).json()
    by_window = {w["window_days"]: w for w in body["windows"]}

    thirty, ninety = by_window[30], by_window[90]
    # Cohort of 30 days: the admin's own workspace (created 1 day ago, never), 4 importers, broker, both, never.
    assert thirty["cohort"] == 8
    assert thirty["reached"] == 6
    assert thirty["never_reached"] == 2
    assert thirty["median_hours"] == 4.0  # sorted 1, 2, 3, 5, 10, 40 -> (3 + 5) / 2
    assert thirty["p90_hours"] == 40.0
    assert ninety["cohort"] == 9
    assert ninety["reached"] == 7
    assert ninety["never_reached"] == 2
    assert body["definition"]


def test_first_value_ignores_demo_data_and_has_no_nulls_crash_on_empty(client, db_session, monkeypatch):
    _signed_in_admin(client, db_session, monkeypatch)
    user, ws = person(db_session, "demo")
    db_session.add(AuditLog(
        workspace_id=ws.id, actor_user_id=user.id, action="onboarding.demo.created", event_metadata={},
    ))
    db_session.flush()
    body = client.get(PAGES["first-value"]).json()
    thirty = {w["window_days"]: w for w in body["windows"]}[30]
    assert thirty["reached"] == 0
    assert thirty["median_hours"] is None and thirty["p90_hours"] is None


def test_responses_never_contain_secrets_ips_or_full_emails(client, db_session, monkeypatch):
    admin, workspace = _signed_in_admin(client, db_session, monkeypatch)
    portfolio = Portfolio(workspace_id=workspace.id, name="Secret portfolio name", is_default=True)
    db_session.add(portfolio)
    db_session.flush()
    db_session.add(broker(workspace, portfolio, "ibkr", last_error="boom 203.0.113.55"))
    db_session.flush()
    blob = ""
    for url in PAGES.values():
        blob += client.get(url).text
    assert "SUPERSECRETKEY" not in blob
    assert "Secret portfolio name" not in blob
    assert admin.email not in blob
    assert "203.0.113" not in blob
