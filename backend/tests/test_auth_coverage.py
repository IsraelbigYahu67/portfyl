"""Every /api route must require a session unless it is allow-listed here.

"Requires a session" means tenancy.get_request_context is among the route's
recursive dependencies (require_portfolio, csrf_guard and friends all build on
it). A new route that forgets it fails this test instead of silently shipping
as public. Routes are inspected in a subprocess per edition, since main.py
reads PORTFYL_EDITION once at import time; the walker mirrors
test_csrf_coverage.py.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]

# Public routes: "<METHOD> <path>" -> why it is public and what protects it.
PUBLIC_API_ROUTES: dict[str, str] = {
    # Session bootstrap: there is no Portfyl session yet; a Firebase ID token
    # proves identity, per-IP rate limited ("auth_session").
    "POST /api/auth/session": "exchanges a verified Firebase ID token for a session; rate limited per IP",
    "POST /api/auth/signup-acceptance": "verifies the Firebase ID token in the handler; rate limited per IP",
    # The auth router resolves the session itself (routers.auth._require_session,
    # plus _require_csrf on mutations) instead of get_request_context, because
    # it needs no workspace.
    "GET /api/auth/me": "handler calls _require_session",
    "POST /api/auth/logout": "handler calls _require_session and _require_csrf",
    "POST /api/auth/logout-all": "handler calls _require_session and _require_csrf",
    "GET /api/auth/sessions": "handler calls _require_session",
    "DELETE /api/auth/sessions/{session_id}": "handler calls _require_session and _require_csrf; rate limited",
    "POST /api/auth/sessions/revoke-others": "handler calls _require_session and _require_csrf; rate limited",
    # Pre-login e-mail endpoints (routers.auth_email): per-IP and per-address
    # rate limits, uniform answers, no account data returned.
    "POST /api/auth/email/verification": "verifies the Firebase ID token in the handler; rate limited",
    "POST /api/auth/email/password-reset": "pre-login by design; uniform 202 answer, per-IP and per-address limits",
    "POST /api/auth/email/password-reset-done": "pre-login by design; trusts only Firebase's own password-change time; uniform answer, rate limited",
    # Public edition information, no tenant data.
    "GET /api/capabilities": "static edition capability flags, no tenant data",
    # Read-only operator panel, cloud only. routers.admin.require_admin calls
    # tenancy.get_request_context itself so that a missing or invalid session
    # also answers 404 (not 401); only PORTFYL_ADMIN_USER_IDS identities get 200.
    **{
        f"GET /api/admin/{page}": "require_admin resolves the session itself; 404 to everyone but the allowlist"
        for page in ("overview", "users", "health", "first-value")
    },
    # One-click unsubscribe from the lifecycle e-mails (cloud only): a mail client
    # calls it without a session. The HMAC token in the link names one user and is
    # the only credential; every outcome answers the same; the global per-IP limit applies.
    "GET /api/email/unsubscribe": "confirmation page only, changes nothing; token is signed (lifecycle_emails)",
    "POST /api/email/unsubscribe": "signed per-user token is the credential (RFC 8058 one-click); uniform answer",
    # Stripe calls this without a session; mounted in the cloud edition only.
    "POST /api/billing/webhook": "Stripe signature verified in the handler (verify_webhook); 503 while billing is off",
}

# Settings the cloud edition insists on at import time (edge_trust, rate_limit).
_CLOUD_IMPORT_ENV = {
    "PORTFYL_EDGE_TOKEN": "auth-coverage-test-token",
    "RATE_LIMIT_KEY_SECRET": "auth-coverage-test-secret",
    **{
        f"RATE_LIMIT_{name}_{suffix}": "100" if suffix == "LIMIT" else "60"
        for name in ("GLOBAL", "AUTH_SESSION", "BROKER_SYNC", "AUTH_EMAIL", "AUTH_EMAIL_TARGET")
        for suffix in ("LIMIT", "WINDOW_SECONDS")
    },
}

_INSPECT = r"""
import json
import main
from fastapi.routing import APIRoute
from tenancy import get_request_context


def calls(dependant):
    for dep in dependant.dependencies:
        yield dep.call
        yield from calls(dep)


def api_routes(routes):
    # Newer FastAPI keeps included routers lazy (_IncludedRouter); each yields
    # per-route contexts that carry the effective path, methods and dependant
    # (router-level dependencies merged in). Older FastAPI flattens to APIRoute.
    for route in routes:
        if isinstance(route, APIRoute):
            yield route
        elif hasattr(route, "effective_route_contexts"):
            for context in route.effective_route_contexts():
                if getattr(context, "dependant", None) is not None:
                    yield context


routes = []
for route in api_routes(main.app.routes):
    if not route.path.startswith("/api"):
        continue
    authenticated = get_request_context in set(calls(route.dependant))
    for method in sorted(route.methods - {"HEAD", "OPTIONS"}):
        routes.append({"key": f"{method} {route.path}", "authenticated": authenticated})
print(json.dumps({"checked": len(routes), "routes": routes}))
"""

_reports: dict[str, dict] = {}


def _inspect(edition: str) -> dict:
    if edition not in _reports:
        env = {**os.environ, "PORTFYL_EDITION": edition, **_CLOUD_IMPORT_ENV}
        result = subprocess.run(
            [sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, {str(BACKEND_DIR)!r})\n{_INSPECT}"],
            cwd=BACKEND_DIR,
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        assert result.returncode == 0, result.stderr[-2000:]
        _reports[edition] = json.loads(result.stdout.strip().splitlines()[-1])
    return _reports[edition]


@pytest.mark.parametrize("edition", ["local", "cloud"])
def test_every_api_route_requires_a_session_or_is_allow_listed(edition: str):
    report = _inspect(edition)
    assert report["checked"] > 50, "route discovery found suspiciously few routes"
    unauthenticated = {r["key"] for r in report["routes"] if not r["authenticated"]}
    assert unauthenticated - set(PUBLIC_API_ROUTES) == set()


def test_allow_list_has_no_stale_entries():
    seen = {r["key"] for edition in ("local", "cloud") for r in _inspect(edition)["routes"]}
    assert set(PUBLIC_API_ROUTES) - seen == set()


def test_allow_listed_routes_are_really_unauthenticated():
    # An entry that later gained a session dependency should leave the list.
    public = {
        r["key"]
        for edition in ("local", "cloud")
        for r in _inspect(edition)["routes"]
        if not r["authenticated"]
    }
    assert set(PUBLIC_API_ROUTES) - public == set()
