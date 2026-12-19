"""GET /auth/sessions, DELETE /auth/sessions/{id}, POST /auth/sessions/revoke-others.

Runs the real auth router in a mini-app against the in-memory SQLite session
(the PostgreSQL suite repeats the Alice/Bob cases under real RLS)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

import rate_limit
from auth import _digest, SESSION_COOKIE_NAME, SESSION_IDLE_TIMEOUT, create_session, derive_csrf_token
from database import get_db
from edition import Edition
from firebase_identity import VerifiedIdentity
from models import AuditLog, AuthSession, User
from rate_limit import RateLimitExceeded, rate_limit_exceeded_handler
from routers import auth as auth_router

CHROME_WIN = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)
SAFARI_IPHONE = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1"
)
FIREFOX_LINUX = "Mozilla/5.0 (X11; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0"
NOW = lambda: datetime.now(timezone.utc)  # noqa: E731


class StubVerifier:
    def verify_id_token(self, token: str) -> VerifiedIdentity:
        return VerifiedIdentity(
            uid="uid-login", email="login@example.com", email_verified=True,
            display_name=None, sign_in_provider="password",
        )

    def password_updated_at(self, uid):
        return None


def make_app(db_session, edition=Edition.LOCAL) -> FastAPI:
    app = FastAPI()
    app.state.portfyl_edition = edition
    app.add_exception_handler(auth_router.AuthAPIError, auth_router.auth_api_error_handler)
    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
    app.include_router(auth_router.router, prefix="/api")
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[auth_router.get_identity_verifier] = lambda: StubVerifier()
    return app


@pytest.fixture(autouse=True)
def _no_rls(monkeypatch):
    monkeypatch.setattr(auth_router, "set_rls_context", lambda *a, **k: None)


@pytest.fixture
def client(db_session):
    return TestClient(make_app(db_session))


def other_user(db) -> User:
    user = User(id=uuid4(), firebase_uid=f"fb-{uuid4()}", email=f"{uuid4()}@example.com")
    db.add(user)
    db.flush()
    return user


def issue(db, user, *, ua=CHROME_WIN, country=None, seen=None):
    """Create a session; returns (raw_token, row)."""
    issued = create_session(db, user.id, user_agent=ua, country=country)
    row = db.scalars(
        select(AuthSession).where(AuthSession.token_digest == _digest(issued.raw_token))
    ).one()
    row.last_seen_at = seen
    db.flush()
    return issued.raw_token, row


def act_as(client: TestClient, token: str) -> dict:
    """Make `client` send this session cookie; returns the CSRF header."""
    client.cookies.clear()
    client.cookies.set(SESSION_COOKIE_NAME, token)
    return {"X-CSRF-Token": derive_csrf_token(token)}


def test_unauthenticated_requests_are_401(client):
    sid = str(uuid4())
    assert client.get("/api/auth/sessions").status_code == 401
    assert client.delete(f"/api/auth/sessions/{sid}").status_code == 401
    assert client.post("/api/auth/sessions/revoke-others").status_code == 401
    assert client.get("/api/auth/sessions").json() == {"code": "authentication_required"}


def test_list_shows_only_own_active_sessions_with_current_flag(db_session, test_user, client):
    bob = other_user(db_session)
    token, mine = issue(db_session, test_user, country="CZ", seen=NOW() - timedelta(minutes=1))
    _t2, phone = issue(db_session, test_user, ua=SAFARI_IPHONE, country=None, seen=NOW() - timedelta(days=2))
    issue(db_session, bob)
    # Inactive ones: revoked, expired, idle.
    _t3, revoked = issue(db_session, test_user)
    revoked.revoked_at = NOW()
    _t4, expired = issue(db_session, test_user)
    expired.expires_at = NOW() - timedelta(seconds=1)
    _t5, idle = issue(db_session, test_user, seen=NOW() - SESSION_IDLE_TIMEOUT - timedelta(hours=1))
    db_session.flush()
    act_as(client, token)

    response = client.get("/api/auth/sessions")

    assert response.status_code == 200
    sessions = response.json()["sessions"]
    assert [s["id"] for s in sessions] == [str(mine.id), str(phone.id)]
    current, other = sessions
    assert current["current"] is True and other["current"] is False
    assert (current["browser"], current["os"], current["country"]) == ("Chrome", "Windows", "CZ")
    assert (other["browser"], other["os"], other["country"]) == ("Safari", "iOS", None)
    assert set(current) == {"id", "browser", "os", "country", "created_at", "last_seen_at", "current"}
    assert current["created_at"].endswith("+00:00")
    assert other["last_seen_at"] is not None
    body = response.text
    assert "Mozilla" not in body and "digest" not in body


def test_list_puts_current_first_then_most_recent_activity(db_session, test_user, client):
    _t, oldest = issue(db_session, test_user, seen=NOW() - timedelta(days=5))
    _t, newest = issue(db_session, test_user, ua=FIREFOX_LINUX, seen=NOW() - timedelta(minutes=5))
    token, current = issue(db_session, test_user, ua=SAFARI_IPHONE, seen=NOW() - timedelta(days=1))
    act_as(client, token)

    ids = [s["id"] for s in client.get("/api/auth/sessions").json()["sessions"]]

    assert ids[0] == str(current.id)
    assert ids[1:] == [str(newest.id), str(oldest.id)]


def test_list_handles_null_last_seen_via_created_at(db_session, test_user, client):
    token, row = issue(db_session, test_user, seen=None)
    # resolve_session stamps last_seen_at on the way in; also seed a second
    # session that has never been seen.
    _t, never_seen = issue(db_session, test_user, ua=FIREFOX_LINUX, seen=None)
    act_as(client, token)

    sessions = client.get("/api/auth/sessions").json()["sessions"]

    by_id = {s["id"]: s for s in sessions}
    assert by_id[str(never_seen.id)]["last_seen_at"] is None
    assert by_id[str(row.id)]["last_seen_at"] is not None


def test_login_stores_the_country_from_cf_ipcountry(db_session, client):
    response = client.post(
        "/api/auth/session",
        json={"id_token": "tok"},
        headers={"CF-IPCountry": "cz", "User-Agent": CHROME_WIN, "CF-Connecting-IP": "203.0.113.5"},
    )
    assert response.status_code == 201
    row = db_session.scalars(select(AuthSession)).one()
    assert row.country == "CZ"
    # The IP is never stored anywhere on the session row.
    assert "203.0.113.5" not in repr(row.__dict__)


@pytest.mark.parametrize("header", [None, "XX", "T1", "", "CZE", "1A"])
def test_login_ignores_a_country_that_is_not_one(db_session, client, header):
    headers = {"User-Agent": CHROME_WIN}
    if header is not None:
        headers["CF-IPCountry"] = header
    assert client.post("/api/auth/session", json={"id_token": "tok"}, headers=headers).status_code == 201
    assert db_session.scalars(select(AuthSession)).one().country is None


def _login_country(db_session, client, **extra_headers):
    headers = {"User-Agent": CHROME_WIN, **extra_headers}
    assert client.post("/api/auth/session", json={"id_token": "tok"}, headers=headers).status_code == 201
    return db_session.scalars(select(AuthSession)).one().country


def test_login_stores_the_country_from_the_worker_header(db_session, client):
    assert _login_country(db_session, client, **{"X-Portfyl-Country": "cz"}) == "CZ"


def test_worker_country_wins_over_cf_ipcountry(db_session, client):
    country = _login_country(db_session, client, **{"X-Portfyl-Country": "DE", "CF-IPCountry": "CZ"})
    assert country == "DE"


def test_cf_ipcountry_is_the_fallback_when_the_worker_header_is_missing(db_session, client):
    assert _login_country(db_session, client, **{"CF-IPCountry": "CZ"}) == "CZ"


@pytest.mark.parametrize("worker", ["XX", "T1", "", "CZE", "1A"])
def test_an_invalid_worker_country_falls_back_to_cf_ipcountry(db_session, client, worker):
    assert _login_country(db_session, client, **{"X-Portfyl-Country": worker, "CF-IPCountry": "CZ"}) == "CZ"


@pytest.mark.parametrize("worker", ["XX", "T1", "", "CZE", "1A"])
def test_an_invalid_worker_country_alone_gives_null(db_session, client, worker):
    assert _login_country(db_session, client, **{"X-Portfyl-Country": worker}) is None


def test_delete_another_own_session_is_204_and_it_disappears(db_session, test_user, client):
    token, mine = issue(db_session, test_user)
    _t, phone = issue(db_session, test_user, ua=SAFARI_IPHONE)
    csrf = act_as(client, token)

    response = client.delete(f"/api/auth/sessions/{phone.id}", headers=csrf)

    assert response.status_code == 204
    assert response.content == b""
    assert SESSION_COOKIE_NAME not in response.headers.get("set-cookie", "")
    ids = [s["id"] for s in client.get("/api/auth/sessions").json()["sessions"]]
    assert ids == [str(mine.id)]
    audit = db_session.scalars(select(AuditLog).where(AuditLog.action == "auth.session.revoked")).one()
    assert audit.event_metadata == {"current": False}
    assert audit.target_id == str(phone.id)


def test_deleting_the_revoked_session_token_stops_working(db_session, test_user, client):
    token, _mine = issue(db_session, test_user)
    other_token, other = issue(db_session, test_user, ua=SAFARI_IPHONE)
    csrf = act_as(client, token)
    assert client.delete(f"/api/auth/sessions/{other.id}", headers=csrf).status_code == 204

    act_as(client, other_token)
    assert client.get("/api/auth/sessions").status_code == 401


def test_deleting_the_current_session_clears_the_cookie_and_logs_out(db_session, test_user, client):
    token, mine = issue(db_session, test_user)
    csrf = act_as(client, token)

    response = client.delete(f"/api/auth/sessions/{mine.id}", headers=csrf)

    assert response.status_code == 204
    set_cookie = response.headers["set-cookie"]
    assert SESSION_COOKIE_NAME in set_cookie
    assert 'Max-Age=0' in set_cookie or "expires=" in set_cookie.lower()
    audit = db_session.scalars(select(AuditLog).where(AuditLog.action == "auth.session.revoked")).one()
    assert audit.event_metadata == {"current": True}
    # Same token again (as a stale tab would send): rejected.
    client.cookies.set(SESSION_COOKIE_NAME, token)
    assert client.get("/api/auth/sessions").status_code == 401


def test_delete_foreign_unknown_malformed_and_revoked_ids_look_identical(db_session, test_user, client):
    bob = other_user(db_session)
    token, _mine = issue(db_session, test_user)
    _bt, bobs = issue(db_session, bob)
    _rt, revoked = issue(db_session, test_user)
    revoked.revoked_at = NOW()
    db_session.flush()
    csrf = act_as(client, token)

    responses = [
        client.delete(f"/api/auth/sessions/{bobs.id}", headers=csrf),
        client.delete(f"/api/auth/sessions/{uuid4()}", headers=csrf),
        client.delete(f"/api/auth/sessions/{revoked.id}", headers=csrf),
        client.delete("/api/auth/sessions/not-a-uuid", headers=csrf),
    ]

    assert [r.status_code for r in responses] == [404, 404, 404, 404]
    assert {r.text for r in responses} == {'{"code":"session_not_found"}'}
    db_session.expire_all()
    assert db_session.get(AuthSession, bobs.id).revoked_at is None
    assert db_session.scalars(select(AuditLog).where(AuditLog.action == "auth.session.revoked")).all() == []


def test_revoke_others_counts_and_keeps_the_current_session(db_session, test_user, client):
    bob = other_user(db_session)
    token, mine = issue(db_session, test_user)
    issue(db_session, test_user, ua=SAFARI_IPHONE)
    issue(db_session, test_user, ua=FIREFOX_LINUX)
    _rt, already = issue(db_session, test_user)
    already.revoked_at = NOW()
    _bt, bobs = issue(db_session, bob)
    db_session.flush()
    csrf = act_as(client, token)

    response = client.post("/api/auth/sessions/revoke-others", headers=csrf)

    assert response.status_code == 200
    assert response.json() == {"revoked": 2}
    ids = [s["id"] for s in client.get("/api/auth/sessions").json()["sessions"]]
    assert ids == [str(mine.id)]
    db_session.expire_all()
    assert db_session.get(AuthSession, bobs.id).revoked_at is None
    audit = db_session.scalars(select(AuditLog).where(AuditLog.action == "auth.session.revoked_others")).one()
    assert audit.event_metadata == {"count": 2}
    assert client.post("/api/auth/sessions/revoke-others", headers=csrf).json() == {"revoked": 0}


@pytest.mark.parametrize("header", [None, "wrong-token"])
def test_mutating_routes_reject_a_missing_or_wrong_csrf_token(db_session, test_user, client, header):
    token, _mine = issue(db_session, test_user)
    _t, phone = issue(db_session, test_user, ua=SAFARI_IPHONE)
    act_as(client, token)
    headers = {} if header is None else {"X-CSRF-Token": header}

    deleted = client.delete(f"/api/auth/sessions/{phone.id}", headers=headers)
    revoked = client.post("/api/auth/sessions/revoke-others", headers=headers)

    assert deleted.status_code == 403 and deleted.json() == {"code": "csrf_failed"}
    assert revoked.status_code == 403 and revoked.json() == {"code": "csrf_failed"}
    db_session.expire_all()
    assert db_session.get(AuthSession, phone.id).revoked_at is None


def test_mutating_routes_are_rate_limited_in_the_cloud(db_session, test_user, monkeypatch):
    monkeypatch.setitem(rate_limit.RATE_LIMIT_RULES, "auth_session", None)

    def deny(**_kwargs):
        raise RateLimitExceeded("auth_session", 30)

    monkeypatch.setattr(rate_limit, "consume_rate_limit", deny)
    client = TestClient(make_app(db_session, Edition.CLOUD))
    token, mine = issue(db_session, test_user)
    csrf = {**act_as(client, token), "CF-Connecting-IP": "203.0.113.9"}

    assert client.delete(f"/api/auth/sessions/{mine.id}", headers=csrf).status_code == 429
    assert client.post("/api/auth/sessions/revoke-others", headers=csrf).status_code == 429
    db_session.expire_all()
    assert db_session.get(AuthSession, mine.id).revoked_at is None


def test_session_routes_are_plain_sync_endpoints():
    import inspect

    for handler in (auth_router.list_sessions, auth_router.revoke_one_session, auth_router.revoke_other_user_sessions):
        assert not inspect.iscoroutinefunction(handler)


# --- sign-in alert wired into /auth/session ------------------------------------

class _AlertTransport:
    def __init__(self, error=None):
        self._error = error
        self.sent = []

    def available(self):
        return True

    def send(self, *, to, email, tag):
        if self._error is not None:
            raise self._error
        self.sent.append((to, email, tag))
        return "msg-1"

    def probe(self):
        return None


class _AlertMailer:
    def __init__(self, transport):
        self.transport = transport


@pytest.fixture
def alert_transport(monkeypatch):
    from emails import notify

    monkeypatch.setenv("PORTFYL_EMAIL_TRANSPORT", "console")
    monkeypatch.setenv("PORTFYL_EMAIL_APP_URL", "https://app.example.test")
    monkeypatch.delenv("PORTFYL_BREVO_API_KEY", raising=False)
    transport = _AlertTransport()
    notify.set_default_mailer(_AlertMailer(transport))
    yield transport
    notify.set_default_mailer(None)


def _sign_in(client, *, country=None, ua=CHROME_WIN):
    headers = {"User-Agent": ua}
    if country is not None:
        headers["CF-IPCountry"] = country
    client.cookies.clear()
    return client.post("/api/auth/session", json={"id_token": "tok"}, headers=headers)


def _new_sign_in_mails(transport):
    return [m for m in transport.sent if m[2] == "new_sign_in"]


def test_first_sign_in_sends_no_alert(client, alert_transport):
    assert _sign_in(client, country="DE").status_code == 201
    assert alert_transport.sent == []


def test_second_sign_in_from_another_country_sends_one_alert(client, alert_transport):
    assert _sign_in(client, country="DE").status_code == 201
    assert _sign_in(client, country="CZ").status_code == 201

    (to, email, tag), = _new_sign_in_mails(alert_transport)
    assert to == "login@example.com" and tag == "new_sign_in"
    assert "Chrome on Windows" in email.text
    assert "CZ" in email.text
    assert "/settings?section=security" in email.text


def test_same_device_and_country_sends_no_alert(client, alert_transport):
    assert _sign_in(client, country="DE").status_code == 201
    assert _sign_in(client, country="DE").status_code == 201
    assert alert_transport.sent == []


def test_new_browser_sends_alert_without_country_header(client, alert_transport):
    assert _sign_in(client).status_code == 201
    assert _sign_in(client, ua=FIREFOX_LINUX).status_code == 201
    assert len(_new_sign_in_mails(alert_transport)) == 1


def test_mailer_failure_does_not_break_the_sign_in(client, alert_transport, db_session):
    from emails.transport import EmailSendError

    assert _sign_in(client, country="DE").status_code == 201
    alert_transport._error = EmailSendError("boom")

    response = _sign_in(client, country="CZ")

    assert response.status_code == 201
    assert SESSION_COOKIE_NAME in response.headers.get("set-cookie", "")
    assert alert_transport.sent == []


def test_alert_helper_crash_does_not_break_the_sign_in(client, monkeypatch):
    def boom(*_a, **_k):
        raise RuntimeError("unexpected")

    monkeypatch.setattr(auth_router, "find_session", boom)
    assert _sign_in(client, country="DE").status_code == 201
