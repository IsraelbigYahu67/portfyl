"""The coarse User-Agent stored in the audit log."""
from __future__ import annotations

import pytest

from session_devices import AUDIT_USER_AGENT_MAX, audit_user_agent

CHROME_WIN = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.6778.86 Safari/537.36"
)
EDGE_WIN = CHROME_WIN + " Edg/131.0.2903.51"
SAFARI_MAC = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.5 Safari/605.1.15"
)
FIREFOX_LINUX = "Mozilla/5.0 (X11; Linux x86_64; rv:127.0) Gecko/20100101 Firefox/127.0"
CHROME_ANDROID = (
    "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Mobile Safari/537.36"
)
CRIOS = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) CriOS/126.0.6478.153 Mobile/15E148 Safari/604.1"
)


@pytest.mark.parametrize(
    ("user_agent", "expected"),
    [
        (CHROME_WIN, "Chrome 131 / Windows"),
        (EDGE_WIN, "Edge 131 / Windows"),
        (SAFARI_MAC, "Safari 17 / macOS"),
        (FIREFOX_LINUX, "Firefox 127 / Linux"),
        (CHROME_ANDROID, "Chrome 126 / Android"),
        (CRIOS, "Chrome 126 / iOS"),
        ("Foo (Windows NT 10.0)", "Windows"),
        ("Firefox/127.0", "Firefox 127"),
        ("curl/8.0", ""),
        ("", ""),
        (None, ""),
    ],
)
def test_audit_user_agent(user_agent, expected):
    assert audit_user_agent(user_agent) == expected


def test_it_never_exceeds_the_limit_or_leaks_the_raw_header():
    for ua in (CHROME_WIN, EDGE_WIN, SAFARI_MAC, "A" * 100_000):
        result = audit_user_agent(ua)
        assert len(result) <= AUDIT_USER_AGENT_MAX
        assert "Mozilla" not in result
        assert "AppleWebKit" not in result


def test_sign_in_audit_row_stores_the_coarse_form(db_session, monkeypatch):
    """POST /auth/session writes `audit_user_agent`, not the raw header."""
    from sqlalchemy import select

    from models import AuditLog
    from routers import auth as auth_router
    from tests.test_auth_sessions_api import make_app
    from fastapi.testclient import TestClient

    monkeypatch.setattr(auth_router, "set_rls_context", lambda *a, **k: None)
    client = TestClient(make_app(db_session))
    response = client.post(
        "/api/auth/session",
        json={"id_token": "tok"},
        headers={"User-Agent": CHROME_WIN, "CF-Connecting-IP": "203.0.113.5"},
    )
    assert response.status_code == 201
    audit = db_session.scalars(
        select(AuditLog).where(AuditLog.action == "auth.session.created")
    ).one()
    assert audit.event_metadata["user_agent"] == "Chrome 131 / Windows"
    assert "Mozilla" not in str(audit.event_metadata)
