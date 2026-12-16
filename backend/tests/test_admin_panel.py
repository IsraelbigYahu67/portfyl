"""Read-only admin panel (W10 items 195 and 160), cloud edition only.

Access control and audit come first: an identity outside PORTFYL_ADMIN_USER_IDS
(or nobody at all) gets the same 404 as an unknown address, an allowlisted one
gets 200 and one `admin.view.<page>` audit row, the local edition has no route
and every non-GET method is 405. The metrics run on the in-memory SQLite
session; the PostgreSQL suite (real RLS) is a CHECK.md item because the test
container was not available in this wave."""
from __future__ import annotations

import importlib
import threading
import time
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select

import admin_access
import admin_metrics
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
from rate_limit import RateLimitExceeded, RateLimitRule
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
    # The facts cache is per process: never let one test see another's walk.
    admin_metrics.clear_facts_cache()
    yield
    admin_metrics.clear_facts_cache()


class FakeLimiter:
    """In-memory stand-in for rate_limit.consume_rate_limit (the real one needs
    the cloud secret and the rate_limit_buckets table): same fixed-window rule."""

    def __init__(self):
        self.calls: list[tuple[str, str]] = []
        self.counts: dict[tuple[str, str], int] = {}

    def __call__(self, *, rule, identity, now=None):
        self.calls.append((rule.name, identity))
        key = (rule.name, identity)
        self.counts[key] = self.counts.get(key, 0) + 1
        if self.counts[key] > rule.limit:
            raise RateLimitExceeded(rule.name, 30)


@pytest.fixture(autouse=True)
def limiter(monkeypatch):
    fake = FakeLimiter()
    monkeypatch.setattr(rate_limit, "consume_rate_limit", fake)
    return fake


def make_app(db_session, *, with_spa_fallback: bool = True) -> FastAPI:
    app = FastAPI()
    app.state.portfyl_edition = Edition.CLOUD
    app.state.job_max_ages = {"alerts": timedelta(hours=4), "billing_reconcile": timedelta(hours=26)}
    app.add_exception_handler(RateLimitExceeded, rate_limit.rate_limit_exceeded_handler)
    app.include_router(admin_router.router, prefix="/api")
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[admin_router.get_admin_data_db] = lambda: db_session
    if with_spa_fallback:
        # The same catch-all main.py registers last: in production, where the
        # built SPA exists, it is what answers an unknown /api path.
        @app.api_route("/{full_path:path}", methods=["GET", "HEAD"], include_in_schema=False)
        def spa_fallback(full_path: str):
            if full_path == "api" or full_path.startswith("api/") or full_path == "health":
                raise HTTPException(status_code=404)
            return {"spa": True}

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
        # Documented methods: GET (and its HEAD twin) only.
        for name in PAGES:
            assert set(main.app.openapi()["paths"][f"/api/admin/{name}"]) <= {"get", "head"}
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


# --- review fixes: existence leak, session age, cost limits ----------------------

def _allowed_methods(response):
    """The Allow header as a set: Starlette builds it from a set, so the order
    of methods ('GET, HEAD' vs 'HEAD, GET') changes with the hash seed."""
    allow = response.headers.get("allow")
    return None if allow is None else frozenset(m.strip() for m in allow.split(","))


def _answer(response):
    return (response.status_code, _allowed_methods(response), response.content)


@pytest.mark.parametrize("method", ["get", "head", "post", "put", "delete", "patch"])
@pytest.mark.parametrize("who", ["anonymous", "non_admin"])
@pytest.mark.parametrize("page", PAGES)
def test_admin_paths_answer_exactly_like_an_unknown_api_path_for_every_method(
    client, db_session, monkeypatch, method, who, page,
):
    boss, _ = person(db_session, "boss")
    normal, _ = person(db_session, "normal")
    allow(monkeypatch, boss)
    if who == "non_admin":
        log_in(client, db_session, normal)
    call = getattr(client, method)

    admin_path = _answer(call(PAGES[page]))
    unknown_under_admin = _answer(call("/api/admin/nope"))
    unknown = _answer(call("/api/nope"))

    assert admin_path == unknown_under_admin == unknown
    assert admin_actions(db_session) == []


def test_admin_post_is_405_with_the_allow_header_of_an_unknown_path_not_get_only(client, db_session):
    response = client.post(PAGES["overview"])
    assert response.status_code == 405
    assert _allowed_methods(response) == _allowed_methods(client.post("/api/nope"))
    assert "HEAD" in _allowed_methods(response)


def test_an_allowlisted_admin_still_gets_get_and_head(client, db_session, monkeypatch):
    admin, _ = person(db_session, "boss")
    allow(monkeypatch, admin)
    log_in(client, db_session, admin)
    assert client.get(PAGES["overview"]).status_code == 200
    assert client.head(PAGES["overview"]).status_code == 200
    assert admin_actions(db_session) == ["admin.view.overview"] * 2


def test_the_admin_session_age_limit_is_twelve_hours():
    assert admin_access.ADMIN_SESSION_MAX_AGE == timedelta(hours=12)


def _age_session(db, user, created_at):
    from models import AuthSession

    for row in db.scalars(select(AuthSession).where(AuthSession.user_id == user.id)):
        row.created_at = created_at
    db.flush()


@pytest.mark.parametrize("page", PAGES)
def test_an_old_session_is_404_like_a_non_admin_even_for_an_admin(client, db_session, monkeypatch, page):
    admin, _ = person(db_session, "boss")
    allow(monkeypatch, admin)
    log_in(client, db_session, admin)
    _age_session(db_session, admin, datetime.now(timezone.utc) - timedelta(hours=12, minutes=1))

    response = client.get(PAGES[page])

    assert response.status_code == 404
    assert response.json() == client.get("/api/admin/does-not-exist").json()
    assert admin_actions(db_session) == []


def test_a_recent_session_still_works_and_a_naive_timestamp_is_read_as_utc(client, db_session, monkeypatch):
    admin, _ = person(db_session, "boss")
    allow(monkeypatch, admin)
    log_in(client, db_session, admin)
    _age_session(db_session, admin, datetime.now(timezone.utc) - timedelta(hours=11, minutes=50))
    assert client.get(PAGES["overview"]).status_code == 200
    # SQLite hands back naive datetimes; they are UTC.
    _age_session(db_session, admin, (datetime.now(timezone.utc) - timedelta(hours=13)).replace(tzinfo=None))
    db_session.expire_all()
    assert client.get(PAGES["overview"]).status_code == 404


def test_a_session_without_a_creation_time_is_refused():
    class _Session:
        created_at = None

    assert admin_access.session_is_recent(_Session(), datetime.now(timezone.utc)) is False


# --- cost limits: one shared walk, rate limit, statement timeout ----------------

class _CountingWalk:
    def __init__(self, monkeypatch, *, delay: float = 0.0, fail_first: bool = False):
        self.count = 0
        self.delay = delay
        self.fail_first = fail_first
        self.real = admin_metrics.collect_workspace_facts
        monkeypatch.setattr(admin_metrics, "collect_workspace_facts", self)

    def __call__(self, db, now):
        self.count += 1
        if self.delay:
            time.sleep(self.delay)
        if self.fail_first and self.count == 1:
            raise RuntimeError("boom")
        return self.real(db, now)


def test_the_three_pages_share_one_walk_and_every_view_is_still_audited(client, db_session, monkeypatch):
    admin, _ = person(db_session, "boss")
    allow(monkeypatch, admin)
    log_in(client, db_session, admin)
    walk = _CountingWalk(monkeypatch)

    for name in ("overview", "health", "first-value"):
        assert client.get(PAGES[name]).status_code == 200

    assert walk.count == 1
    # Same-second timestamps tie on SQLite, so compare without the order.
    assert sorted(admin_actions(db_session)) == ["admin.view.first-value", "admin.view.health", "admin.view.overview"]


def test_cached_figures_are_global_so_another_admin_reuses_them(client, db_session, monkeypatch):
    first, _ = person(db_session, "boss")
    second, _ = person(db_session, "second")
    allow(monkeypatch, first, second)
    walk = _CountingWalk(monkeypatch)
    log_in(client, db_session, first)
    assert client.get(PAGES["overview"]).status_code == 200
    log_in(client, db_session, second)
    assert client.get(PAGES["overview"]).status_code == 200
    assert walk.count == 1
    assert admin_actions(db_session) == ["admin.view.overview"] * 2


def test_the_cache_expires_after_sixty_seconds(client, db_session, monkeypatch):
    assert admin_metrics.FACTS_CACHE_TTL_SECONDS == 60
    admin, _ = person(db_session, "boss")
    allow(monkeypatch, admin)
    log_in(client, db_session, admin)
    walk = _CountingWalk(monkeypatch)
    clock = {"now": 1000.0}
    monkeypatch.setattr(admin_metrics, "_monotonic", lambda: clock["now"])

    client.get(PAGES["overview"])
    clock["now"] += 59
    client.get(PAGES["overview"])
    assert walk.count == 1
    clock["now"] += 2
    client.get(PAGES["overview"])
    assert walk.count == 2


def test_new_data_shows_after_the_cache_is_cleared(client, db_session, monkeypatch):
    admin, _ = person(db_session, "boss")
    allow(monkeypatch, admin)
    log_in(client, db_session, admin)
    assert client.get(PAGES["overview"]).json()["workspaces"]["total"] == 1
    person(db_session, "late")
    assert client.get(PAGES["overview"]).json()["workspaces"]["total"] == 1  # still the cached walk
    admin_metrics.clear_facts_cache()
    assert client.get(PAGES["overview"]).json()["workspaces"]["total"] == 2


def test_concurrent_callers_trigger_a_single_walk(monkeypatch):
    walk = _CountingWalk(monkeypatch, delay=0.2)
    monkeypatch.setattr(walk, "real", lambda db, now: ([], False))
    results = []

    def call():
        results.append(admin_metrics.cached_workspace_facts(None, datetime.now(timezone.utc)))

    threads = [threading.Thread(target=call) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)

    assert walk.count == 1
    assert results == [([], False)] * 8


def test_a_failed_walk_is_not_cached(monkeypatch):
    walk = _CountingWalk(monkeypatch, fail_first=True)
    monkeypatch.setattr(walk, "real", lambda db, now: ([], False))
    with pytest.raises(RuntimeError):
        admin_metrics.cached_workspace_facts(None, datetime.now(timezone.utc))
    assert admin_metrics.cached_workspace_facts(None, datetime.now(timezone.utc)) == ([], False)
    assert walk.count == 2


def test_callers_cannot_poison_the_cached_list(monkeypatch):
    monkeypatch.setattr(admin_metrics, "collect_workspace_facts", lambda db, now: (["x"], False))
    first, _ = admin_metrics.cached_workspace_facts(None, datetime.now(timezone.utc))
    first.append("tampered")
    second, _ = admin_metrics.cached_workspace_facts(None, datetime.now(timezone.utc))
    assert second == ["x"]


def test_the_walk_is_capped_at_2000_workspaces_and_says_truncated(db_session, monkeypatch):
    assert admin_metrics.MAX_WORKSPACES == 2000
    monkeypatch.setattr(admin_metrics, "MAX_WORKSPACES", 2)
    for index in range(3):
        person(db_session, f"cap{index}")
    facts, truncated = admin_metrics.collect_workspace_facts(db_session, datetime.now(timezone.utc))
    assert len(facts) == 2
    assert truncated is True


def test_each_admin_has_their_own_rate_limit_and_non_admins_never_consume_it(
    client, db_session, monkeypatch, limiter,
):
    rule = admin_router.ADMIN_RATE_RULE
    assert rule.name == "admin" and rule.limit >= 10 and rule.window_seconds == 60
    boss, _ = person(db_session, "boss")
    other, _ = person(db_session, "other")
    normal, _ = person(db_session, "normal")
    allow(monkeypatch, boss, other)

    log_in(client, db_session, normal)
    for _ in range(rule.limit + 5):
        assert client.get(PAGES["overview"]).status_code == 404
    assert limiter.calls == []

    log_in(client, db_session, boss)
    for _ in range(rule.limit):
        assert client.get(PAGES["overview"]).status_code == 200
    blocked = client.get(PAGES["overview"])
    assert blocked.status_code == 429
    assert blocked.headers["retry-after"]
    assert admin_actions(db_session) == ["admin.view.overview"] * rule.limit  # no audit, no data when limited

    log_in(client, db_session, other)
    assert client.get(PAGES["overview"]).status_code == 200
    assert {identity for _name, identity in limiter.calls} == {f"admin:{boss.id}", f"admin:{other.id}"}


class _FakeBind:
    def __init__(self, name):
        self.dialect = type("D", (), {"name": name})()


class _FakeDb:
    def __init__(self, dialect):
        self._bind = _FakeBind(dialect)
        self.statements: list[str] = []
        self.params: list[dict | None] = []
        self.info: dict = {"portfyl_rls_context": {"portfyl.user_id": "u"}}

    def get_bind(self):
        return self._bind

    def execute(self, statement, params=None):
        self.statements.append(str(statement))
        self.params.append(params)


def test_clear_scope_resets_every_rls_setting_on_postgres_and_is_a_noop_elsewhere():
    postgres = _FakeDb("postgresql")
    admin_metrics.clear_scope(postgres)
    assert {p["key"] for p in postgres.params} == {"portfyl.workspace_id", "portfyl.user_id", "portfyl.job_context"}
    assert all("set_config" in s for s in postgres.statements)
    assert postgres.info == {}
    sqlite = _FakeDb("sqlite")
    admin_metrics.clear_scope(sqlite)
    assert sqlite.statements == [] and sqlite.info


def test_statement_timeout_is_set_locally_on_postgres_only():
    assert admin_router.ADMIN_STATEMENT_TIMEOUT_MS == 15_000
    postgres = _FakeDb("postgresql")
    admin_router.apply_statement_timeout(postgres)
    assert postgres.statements == ["SET LOCAL statement_timeout = 15000"]
    sqlite = _FakeDb("sqlite")
    admin_router.apply_statement_timeout(sqlite)
    assert sqlite.statements == []


def test_the_dedicated_data_session_applies_the_timeout(monkeypatch):
    seen = []
    monkeypatch.setattr(admin_router, "apply_statement_timeout", lambda db: seen.append(db))
    generator = admin_router.get_admin_data_db()
    db = next(generator)
    try:
        assert seen == [db]
    finally:
        generator.close()
