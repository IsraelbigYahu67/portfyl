"""The app degrades gracefully when a provider is down (audit 71).

Yahoo down: market-data helpers answer "no data" instead of raising, a
dashboard endpoint still answers, and /health shows yahoo degraded.
Brevo down: nothing raises into the caller, the health flag stops further
outbound calls, and /health shows brevo degraded. Firebase: an outage is
recorded, a rejected token is not. The HTTP routes for e-mail already have
503/fallback coverage in test_auth_email_routes.py.
"""
from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import patch

import httpx
import pandas as pd
import pytest
import yfinance as yf
from firebase_admin import exceptions as firebase_exceptions

import market_data
import provider_health
import shibui_client
from emails import notify
from emails.catalog import EmailKind
from emails.transport import COOLDOWN_SECONDS, BrevoTransport, MailerSettings
from firebase_identity import FirebaseIdentityVerifier, IdentityVerificationError
from routers.portfolio import get_summary
from tests.helpers import make_txn


@pytest.fixture(autouse=True)
def _clean_state():
    provider_health.reset()
    market_data._cache.clear()
    market_data._inflight.clear()
    yield
    provider_health.reset()
    market_data._cache.clear()
    market_data._inflight.clear()


def _status(name):
    return provider_health.snapshot(name)["status"]


# --- Yahoo ----------------------------------------------------------------------


def _yahoo_down(monkeypatch):
    def boom(*args, **kwargs):
        raise ConnectionError("yahoo is down")

    monkeypatch.setattr(yf, "Ticker", boom)
    monkeypatch.setattr(yf, "download", boom)


def test_info_lookup_with_yahoo_down_returns_no_data_and_marks_degraded(monkeypatch):
    _yahoo_down(monkeypatch)

    assert market_data.get_info("AAPL") == {}
    assert market_data.get_infos(["AAPL", "MSFT"]) == {"AAPL": {}, "MSFT": {}}
    assert _status("yahoo") == "degraded"


def test_per_ticker_attributes_with_yahoo_down_map_to_none(monkeypatch):
    _yahoo_down(monkeypatch)

    assert market_data.ticker_attrs(["AAPL"], "dividends") == {"AAPL": None}
    assert _status("yahoo") == "degraded"


def test_download_with_yahoo_down_raises_for_callers_that_catch_it_and_marks_degraded(monkeypatch):
    _yahoo_down(monkeypatch)

    with pytest.raises(ConnectionError):
        market_data.download(["AAPL"], period="2d")
    assert _status("yahoo") == "degraded"
    # A later call is not poisoned by the failure.
    monkeypatch.setattr(yf, "download", lambda *a, **k: pd.DataFrame({"Close": [1.0, 2.0]}))
    assert not market_data.download(["AAPL"], period="2d").empty
    assert _status("yahoo") == "ok"


def test_a_delisted_ticker_with_empty_history_is_not_an_outage(monkeypatch):
    class Empty:
        def __init__(self, *_):
            pass

        def history(self, **_):
            return pd.DataFrame()

    monkeypatch.setattr(yf, "Ticker", Empty)

    assert market_data.get_info("DELISTED") == {}
    assert _status("yahoo") == "unknown"


def test_summary_still_answers_when_yahoo_is_down(db_session, default_portfolio, monkeypatch):
    _yahoo_down(monkeypatch)
    db_session.add(make_txn("AAPL", "buy", 10, 100.0, currency="USD",
                            portfolio_id=default_portfolio.id, fx_to_czk=20.0))
    db_session.commit()

    result = get_summary(currency="USD", db=db_session, portfolio=default_portfolio)

    assert isinstance(result, dict)
    assert "net_worth" in result
    assert _status("yahoo") == "degraded"


# --- Brevo ----------------------------------------------------------------------

SETTINGS = MailerSettings(
    api_key="xkeysib-secret", sender_email="noreply@mail.portfyl.com", sender_name="Portfyl",
    reply_to="support@portfyl.com", app_url="https://app.portfyl.com", console=False)


class _Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class _Mailer:
    def __init__(self, transport):
        self.transport = transport


def _notice(mailer):
    return notify.send_account_notice(
        EmailKind.PASSWORD_CHANGED, to="jana@example.com", lang="en",
        params={"email": "jana@example.com", "datetime": datetime(2026, 12, 6, tzinfo=timezone.utc)},
        action_url="https://app.portfyl.com/forgot-password", mailer=mailer)


@pytest.mark.parametrize("failure", ["timeout", "network", "http_503", "http_429"])
def test_notice_with_brevo_down_returns_false_and_never_raises(failure):
    calls = []

    def handler(request):
        calls.append(request)
        if failure == "timeout":
            raise httpx.ReadTimeout("slow", request=request)
        if failure == "network":
            raise httpx.ConnectError("down", request=request)
        return httpx.Response(int(failure.split("_")[1]), json={})

    transport = BrevoTransport(
        SETTINGS, client=httpx.Client(transport=httpx.MockTransport(handler)), clock=_Clock())
    mailer = _Mailer(transport)

    assert _notice(mailer) is False
    assert _status("brevo") == "degraded"
    assert len(calls) == 1


def test_after_three_failures_brevo_is_left_alone_until_the_cooldown_ends():
    calls = []
    clock = _Clock()

    def handler(request):
        calls.append(request)
        return httpx.Response(503, json={})

    transport = BrevoTransport(
        SETTINGS, client=httpx.Client(transport=httpx.MockTransport(handler)), clock=clock)
    mailer = _Mailer(transport)

    for _ in range(3):
        assert _notice(mailer) is False
    assert len(calls) == 3
    assert transport.available() is False

    for _ in range(5):  # switched off: no outbound call at all
        assert _notice(mailer) is False
    assert len(calls) == 3

    clock.t = COOLDOWN_SECONDS + 1  # cooldown over: tries again
    assert _notice(mailer) is False
    assert len(calls) == 4


def test_brevo_recovers_after_an_outage():
    answers = [503, 201]

    def handler(request):
        return httpx.Response(answers.pop(0), json={"messageId": "<m>"})

    transport = BrevoTransport(
        SETTINGS, client=httpx.Client(transport=httpx.MockTransport(handler)), clock=_Clock())
    mailer = _Mailer(transport)

    assert _notice(mailer) is False
    assert _status("brevo") == "degraded"
    assert _notice(mailer) is True
    assert _status("brevo") == "ok"


def test_a_message_brevo_rejects_is_not_an_outage():
    transport = BrevoTransport(
        SETTINGS,
        client=httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(400, json={}))),
        clock=_Clock())

    assert _notice(_Mailer(transport)) is False
    assert _status("brevo") == "unknown"


# --- Firebase -------------------------------------------------------------------


class _AuthClient:
    def __init__(self, error):
        self.error = error

    def verify_id_token(self, token, app=None, check_revoked=False):
        raise self.error


def _verifier(error):
    return FirebaseIdentityVerifier(auth_client=_AuthClient(error), app=object())


def test_firebase_outage_is_recorded_but_a_rejected_token_is_not():
    with pytest.raises(IdentityVerificationError):
        _verifier(firebase_exceptions.InvalidArgumentError("bad token")).verify_id_token("t")
    assert _status("firebase") == "unknown"

    with pytest.raises(IdentityVerificationError):
        _verifier(firebase_exceptions.UnavailableError("certs unreachable")).verify_id_token("t")
    assert _status("firebase") == "degraded"


def test_firebase_success_is_recorded():
    class Ok:
        def verify_id_token(self, token, app=None, check_revoked=False):
            return {"uid": "u1", "email": "a@b.cz", "email_verified": True}

    FirebaseIdentityVerifier(auth_client=Ok(), app=object()).verify_id_token("t")

    assert _status("firebase") == "ok"


# --- The HTTP routes with Yahoo down --------------------------------------------
#
# The tests above call helpers and router functions. These go through the real
# routes (FastAPI, auth context, response models), because "answers 200, never
# 500" is a statement about the HTTP answer. Yahoo is faked at the boundary
# (yfinance's Ticker and download), never the market_data helpers, so the
# real bounded/cached/never-raising layer is what is exercised.

import socket  # noqa: E402
import time  # noqa: E402
from datetime import date  # noqa: E402

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from database import get_db  # noqa: E402
from edition import Edition  # noqa: E402
from models import Transaction  # noqa: E402
from routers import analytics as analytics_router  # noqa: E402
from routers import benchmarks as benchmarks_router  # noqa: E402
from routers import portfolio as portfolio_router  # noqa: E402
from tenancy import get_request_context  # noqa: E402


class _ReadTimeout(Exception):
    """Stands in for the timeout classes of yfinance's HTTP stack."""


YAHOO_FAILURES = {
    "connection_error": ConnectionError("yahoo is down"),
    "timeout": TimeoutError("read timed out"),
    "http_5xx": RuntimeError("HTTP Error 503: Service Unavailable"),
    "http_429": RuntimeError("Too Many Requests. Rate limited."),
    "read_timeout": _ReadTimeout("curl: (28) Operation timed out"),
}


def _yahoo_fails_with(monkeypatch, error):
    def boom(*args, **kwargs):
        raise error

    monkeypatch.setattr(yf, "Ticker", boom)
    monkeypatch.setattr(yf, "download", boom)


@pytest.fixture
def no_network(monkeypatch):
    """Fail the test if anything tries to reach a real host (DNS or connect).
    Loopback stays open: the test client's event loop uses it."""
    attempts: list[str] = []
    local = {"localhost", "127.0.0.1", "::1"}
    real_lookup, real_connect = socket.getaddrinfo, socket.socket.connect

    def lookup(host, *args, **kwargs):
        if str(host) not in local:
            attempts.append(f"dns:{host}")
            raise OSError("network is blocked in this test")
        return real_lookup(host, *args, **kwargs)

    def connect(self, address, *args, **kwargs):
        if not (isinstance(address, tuple) and str(address[0]) in local):
            attempts.append(f"connect:{address}")
            raise OSError("network is blocked in this test")
        return real_connect(self, address, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", lookup)
    monkeypatch.setattr(socket.socket, "connect", connect)
    yield attempts
    assert attempts == [], f"a test reached for the real network: {attempts}"


@pytest.fixture
def api(db_session, request_context, default_portfolio, monkeypatch, no_network):
    """A mini app with the portfolio, analytics and benchmarks routers, signed
    in as the test user (the edition is local, so every capability is on).
    The other outside data source on these pages, Shibui (an MCP server), is
    down as well; yfinance is broken per test by `_yahoo_fails_with`."""
    # The last-known-good FX table is module state; one test must not feed the next.
    monkeypatch.setattr(portfolio_router, "_LAST_GOOD_FX", {})

    async def shibui_down(*args, **kwargs):
        raise ConnectionError("shibui is down")

    monkeypatch.setattr(shibui_client, "_query_async", shibui_down)
    app = FastAPI()
    app.state.portfyl_edition = Edition.LOCAL
    for module in (portfolio_router, analytics_router, benchmarks_router):
        app.include_router(module.router, prefix="/api")
    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[get_request_context] = lambda: request_context
    return TestClient(app)


@pytest.fixture
def holdings(db_session, default_portfolio):
    """An open AAPL position, a closed MSFT one, a dividend and a USD cash row."""
    pid = default_portfolio.id
    db_session.add_all([
        make_txn("AAPL", "buy", 10, 100.0, date=date(2024, 1, 15), portfolio_id=pid, fx_to_czk=22.0),
        make_txn("MSFT", "buy", 5, 300.0, date=date(2024, 2, 1), portfolio_id=pid, fx_to_czk=22.5),
        make_txn("MSFT", "sell", 5, 350.0, date=date(2024, 5, 1), portfolio_id=pid, fx_to_czk=23.0),
        make_txn("AAPL", "dividend", 10, 0.5, date=date(2024, 7, 1), portfolio_id=pid, fx_to_czk=23.0),
        # A trade written while the rate lookup was down: no rate stored yet.
        make_txn("NVDA", "buy", 2, 500.0, date=date(2024, 8, 1), portfolio_id=pid, fx_to_czk=None),
    ])
    db_session.commit()


@pytest.mark.parametrize("failure", YAHOO_FAILURES)
def test_summary_and_holdings_answer_200_with_prices_flagged_missing(api, holdings, monkeypatch, failure):
    _yahoo_fails_with(monkeypatch, YAHOO_FAILURES[failure])

    summary = api.get("/api/portfolio/summary?currency=USD")
    held = api.get("/api/portfolio/holdings?currency=USD&include_closed=true")

    assert summary.status_code == 200, summary.text
    assert held.status_code == 200, held.text
    body = summary.json()
    assert {issue["ticker"] for issue in body["price_issues"]} == {"AAPL", "NVDA"}
    assert all(issue["status"] == "missing" for issue in body["price_issues"])
    assert body["prices_as_of"] is None
    assert body["price_source"] == "Yahoo Finance"
    assert body["day_change"] is None and body["day_change_percent"] is None
    by_ticker = {h["ticker"]: h for h in held.json()}
    assert by_ticker["AAPL"]["price_status"] == "missing"
    assert by_ticker["AAPL"]["market_value"] == 0
    assert by_ticker["MSFT"]["closed"] is True
    assert by_ticker["MSFT"]["pnl_if_held"] is None  # no live price: not guessed
    assert _status("yahoo") == "degraded"


def test_a_fresh_cached_quote_is_still_served_when_yahoo_goes_down(api, holdings, monkeypatch):
    now = datetime.now(timezone.utc)
    quote = {"currentPrice": 190.0, "shortName": "Apple", "currency": "USD",
             "regularMarketTime": int(now.timestamp()), "marketState": "CLOSED"}
    for symbol in ("AAPL", "NVDA", "USDCZK=X"):
        market_data._cache[symbol] = (time.time(), {**quote, "currentPrice": 190.0})
    _yahoo_fails_with(monkeypatch, YAHOO_FAILURES["connection_error"])

    held = api.get("/api/portfolio/holdings?currency=USD")

    assert held.status_code == 200
    aapl = next(h for h in held.json() if h["ticker"] == "AAPL")
    assert aapl["current_price"] == 190.0
    assert aapl["price_status"] == "closed"


@pytest.mark.parametrize("path", [
    "/api/portfolio/performance?period=1y&currency=USD",
    "/api/portfolio/dividends?currency=USD",
    "/api/portfolio/dividends/forecast?currency=USD",
    "/api/portfolio/dividends/growth",
    "/api/portfolio/movers",
    "/api/portfolio/heatmap",
    "/api/portfolio/benchmarks",
    "/api/portfolio/earnings",
    "/api/analytics/sector-breakdown",
    "/api/analytics/risk-metrics",
    "/api/analytics/correlation",
])
def test_dashboard_and_analytics_routes_never_500_when_yahoo_is_down(api, holdings, monkeypatch, path):
    _yahoo_fails_with(monkeypatch, YAHOO_FAILURES["connection_error"])

    response = api.get(path)

    assert response.status_code < 500, f"{path}: {response.status_code} {response.text[:300]}"
    assert response.headers["content-type"].startswith("application/json")


@pytest.mark.parametrize("failure", ["connection_error", "http_5xx"])
def test_transaction_lists_do_not_touch_yahoo_at_all(api, holdings, monkeypatch, failure):
    # The ledger is the user's own data: a Yahoo outage must not even be visible.
    def must_not_be_called(*args, **kwargs):
        raise AssertionError("a transaction list must not call Yahoo")

    monkeypatch.setattr(yf, "Ticker", must_not_be_called)
    monkeypatch.setattr(yf, "download", must_not_be_called)

    plain = api.get("/api/portfolio/transactions")
    paged = api.get("/api/portfolio/transactions/page?limit=25")

    assert plain.status_code == 200 and len(plain.json()) == 5
    assert paged.status_code == 200 and paged.json()["total"] == 5
    nvda = next(t for t in plain.json() if t["ticker"] == "NVDA")
    assert nvda["fx_to_czk"] is None  # a row without a stored rate is shown as such


# --- Adding a transaction while Yahoo (prices and FX) is down -------------------


def _new_trade(**overrides):
    body = {"ticker": "aapl", "type": "buy", "shares": 3, "price": 150.0,
            "currency": "USD", "date": "2024-06-03"}
    body.update(overrides)
    return body


@pytest.mark.parametrize("failure", YAHOO_FAILURES)
def test_manual_trade_is_saved_without_a_rate_when_yahoo_is_down(api, db_session, monkeypatch, failure):
    _yahoo_fails_with(monkeypatch, YAHOO_FAILURES[failure])

    response = api.post("/api/portfolio/transactions", json=_new_trade())

    assert response.status_code == 200, response.text
    row = db_session.query(Transaction).one()
    # Documented fallback (money.py / create_transaction): the name falls back
    # to the typed ticker, no rate is stored and the CZK settlement is left
    # unset, so the FX fill job and the display rate complete it later.
    assert row.ticker == "AAPL" and row.name == "aapl"
    assert row.fx_to_czk is None
    assert row.cash_amount is None and row.cash_currency is None
    assert response.json()["fx_to_czk"] is None


def test_manual_trade_in_czk_needs_no_rate_so_an_outage_changes_nothing(api, db_session, monkeypatch):
    _yahoo_fails_with(monkeypatch, YAHOO_FAILURES["connection_error"])

    response = api.post("/api/portfolio/transactions", json=_new_trade(currency="CZK", price=100.0))

    assert response.status_code == 200, response.text
    row = db_session.query(Transaction).one()
    assert row.fx_to_czk == 1.0
    assert row.cash_amount == 300.0 and row.cash_currency == "CZK"


def test_a_trade_saved_without_a_rate_is_valued_at_todays_rate_when_read(api, db_session, monkeypatch):
    # First Yahoo is down while the trade is added...
    _yahoo_fails_with(monkeypatch, YAHOO_FAILURES["timeout"])
    assert api.post("/api/portfolio/transactions", json=_new_trade()).status_code == 200
    assert db_session.query(Transaction).one().fx_to_czk is None

    # ...then it recovers: the read uses the live rate (money.DisplayFx) and the
    # stored row stays as it was (the fill job, not a read, writes rates).
    now = datetime.now(timezone.utc)
    info = {
        "USDCZK=X": {"regularMarketPrice": 25.0, "currency": "CZK"},
        "AAPL": {"currentPrice": 200.0, "shortName": "Apple", "currency": "USD",
                 "regularMarketTime": int(now.timestamp()), "marketState": "CLOSED"},
    }
    monkeypatch.setattr(market_data, "get_info", lambda symbol, *a, **k: info.get(symbol, {}))
    monkeypatch.setattr(market_data, "get_infos",
                        lambda symbols, *a, **k: {s: info.get(s, {}) for s in symbols})

    summary = api.get("/api/portfolio/summary?currency=CZK")

    assert summary.status_code == 200, summary.text
    assert summary.json()["total_invested"] == pytest.approx(3 * 150.0 * 25.0)
    assert db_session.query(Transaction).one().fx_to_czk is None


# --- The e-mail routes with Brevo down ------------------------------------------
#
# The real BrevoTransport is used, only its HTTP layer is faked (httpx's
# MockTransport, which raises the timeouts / connection errors / 5xx a real
# outage produces). The frontend's rule (frontend/src/auth/authEmail.js):
# every answer except 429 means "the backend did not send", and Firebase's own
# mail is the fallback. So a Brevo outage must come out as a clean JSON error
# (verification) or the usual 202 (password reset), never a 500 or a 429.

import logging  # noqa: E402

from firebase_identity import VerifiedIdentity  # noqa: E402
from routers import auth as auth_router  # noqa: E402
from routers import auth_email  # noqa: E402

ADDRESS = "jana@example.com"
SECRET_TEXT = f"key=xkeysib-secret to={ADDRESS} https://app.portfyl.com/auth/action?oobCode=C"
VERIFY_URL = "/api/auth/email/verification"
RESET_URL = "/api/auth/email/password-reset"
IP_HEADERS = {"CF-Connecting-IP": "203.0.113.9"}

# What an outage looks like from httpx. The exception texts carry secrets on
# purpose: the transport must not repeat them anywhere.
BREVO_OUTAGES = {
    "read_timeout": lambda request: (_ for _ in ()).throw(httpx.ReadTimeout(SECRET_TEXT, request=request)),
    "connect_timeout": lambda request: (_ for _ in ()).throw(httpx.ConnectTimeout(SECRET_TEXT, request=request)),
    "connection_error": lambda request: (_ for _ in ()).throw(httpx.ConnectError(SECRET_TEXT, request=request)),
    "dns_failure": lambda request: (_ for _ in ()).throw(httpx.ConnectError("[Errno 11001] getaddrinfo failed")),
    "http_500": lambda request: httpx.Response(500, text=SECRET_TEXT),
    "http_503": lambda request: httpx.Response(503, json={"message": SECRET_TEXT}),
    "http_429": lambda request: httpx.Response(429, json={}),
}


class _FakeLinks:
    """Firebase is not part of this test: a link builder that always works."""

    def verification_url(self, email, lang):
        return f"https://app.portfyl.com/auth/action#mode=verifyEmail&oobCode=C&lang={lang}"

    def password_reset_url(self, email, lang):
        return f"https://app.portfyl.com/auth/action#mode=resetPassword&oobCode=C&lang={lang}"


class _Verifier:
    def verify_id_token(self, token):
        return VerifiedIdentity(uid="uid-1", email=ADDRESS, email_verified=False, display_name=None)


class _MailApp:
    def __init__(self, db_session, outage, monkeypatch):
        self.calls: list[str] = []
        self.clock = _Clock()
        self.outage = outage

        def handler(request):
            self.calls.append(f"{request.method} {request.url.path}")
            return self.outage(request)

        self.transport = BrevoTransport(
            SETTINGS, client=httpx.Client(transport=httpx.MockTransport(handler)), clock=self.clock)
        self.mailer = auth_email.Mailer(self.transport, _FakeLinks())
        monkeypatch.setattr(auth_email, "_sleep", lambda seconds: None)  # the 1.5 s answer floor
        app = FastAPI()
        app.state.portfyl_edition = Edition.LOCAL
        app.add_exception_handler(auth_router.AuthAPIError, auth_router.auth_api_error_handler)
        app.include_router(auth_email.router, prefix="/api")
        app.dependency_overrides[get_db] = lambda: db_session
        app.dependency_overrides[auth_router.get_identity_verifier] = lambda: _Verifier()
        app.dependency_overrides[auth_email.get_mailer] = lambda: self.mailer
        self.client = TestClient(app)

    def verify(self):
        return self.client.post(VERIFY_URL, json={"id_token": "tok", "lang": "en"}, headers=IP_HEADERS)

    def reset(self):
        return self.client.post(RESET_URL, json={"email": ADDRESS, "lang": "en"}, headers=IP_HEADERS)


@pytest.fixture
def mail(db_session, monkeypatch, no_network):
    def build(outage):
        return _MailApp(db_session, outage, monkeypatch)

    return build


@pytest.mark.parametrize("outage", BREVO_OUTAGES)
def test_verification_with_brevo_down_is_a_clean_503_the_frontend_falls_back_on(mail, outage):
    app = mail(BREVO_OUTAGES[outage])

    response = app.verify()

    assert response.status_code == 503
    assert response.json() == {"code": "email_send_failed"}
    assert response.headers["cache-control"] == "no-store"
    assert response.status_code != 429  # 429 is the one answer that stops the Firebase fallback
    assert len(app.calls) == 1
    assert _status("brevo") == "degraded"


@pytest.mark.parametrize("outage", BREVO_OUTAGES)
def test_password_reset_with_brevo_down_still_answers_the_usual_202(mail, outage):
    app = mail(BREVO_OUTAGES[outage])

    response = app.reset()

    assert response.status_code == 202
    assert response.json() == {"status": "accepted"}  # same body as a successful send
    assert len(app.calls) == 1
    assert _status("brevo") == "degraded"


def test_the_answer_for_an_outage_is_the_same_as_for_a_working_brevo(mail):
    working = mail(lambda request: httpx.Response(201, json={"messageId": "<m>"})).reset()
    down = mail(BREVO_OUTAGES["http_503"]).reset()

    assert (working.status_code, working.json()) == (down.status_code, down.json())


@pytest.mark.parametrize("endpoint", ["verify", "reset"])
def test_after_three_failures_the_routes_say_unavailable_without_calling_brevo(mail, endpoint):
    app = mail(BREVO_OUTAGES["http_503"])
    call = getattr(app, endpoint)

    for _ in range(3):
        call()
    assert len(app.calls) == 3
    after = call()

    assert after.status_code == 503
    assert after.json() == {"code": "email_unavailable"}
    assert len(app.calls) == 3  # switched off: no outbound call
    # Both endpoints share the one flag, so the other one is off too.
    other = app.reset() if endpoint == "verify" else app.verify()
    assert other.status_code == 503 and other.json() == {"code": "email_unavailable"}
    assert len(app.calls) == 3


def test_the_routes_work_again_after_the_cooldown_when_brevo_recovers(mail):
    state = {"down": True}

    def outage_then_ok(request):
        if state["down"]:
            return httpx.Response(503, json={})
        return httpx.Response(201, json={"messageId": "<m>"})

    app = mail(outage_then_ok)
    for _ in range(3):
        app.verify()
    assert app.verify().json() == {"code": "email_unavailable"}

    state["down"] = False
    app.clock.t = COOLDOWN_SECONDS + 1
    response = app.verify()

    assert response.status_code == 202
    assert response.json() == {"status": "sent"}
    assert _status("brevo") == "ok"


@pytest.mark.parametrize("outage", BREVO_OUTAGES)
def test_nothing_secret_reaches_the_logs_during_a_brevo_outage(mail, caplog, outage):
    caplog.set_level(logging.DEBUG)
    app = mail(BREVO_OUTAGES[outage])

    for _ in range(4):  # failures, then the switched-off answer
        app.verify()
        app.reset()

    assert "auth_email" in caplog.text  # the failure was logged, so this is not vacuous
    for forbidden in ("xkeysib", ADDRESS, "jana@", "oobCode", "auth/action"):
        assert forbidden not in caplog.text, forbidden
    # Apart from httpx's own request line (Brevo's public URL, no key), no URL either.
    own_lines = "\n".join(r.getMessage() for r in caplog.records if r.name != "httpx")
    assert "https://" not in own_lines
    assert "brevo_" in own_lines or "Mailer switched off" in own_lines


def test_password_changed_notice_with_brevo_down_never_raises(db_session, test_user, monkeypatch, caplog, no_network):
    from emails import notify

    caplog.set_level(logging.DEBUG)
    monkeypatch.setenv("PORTFYL_BREVO_API_KEY", "xkeysib-secret")
    monkeypatch.setenv("PORTFYL_EMAIL_APP_URL", "https://app.portfyl.com")
    calls: list[str] = []

    def handler(request):
        calls.append(request.method)
        raise httpx.ConnectError(SECRET_TEXT, request=request)

    transport = BrevoTransport(
        SETTINGS, client=httpx.Client(transport=httpx.MockTransport(handler)), clock=_Clock())
    notify.set_default_mailer(auth_email.Mailer(transport, _FakeLinks()))
    try:
        # Returns normally: the sign-in that triggered the notice is not undone.
        assert auth_router.notify_password_change(db_session, test_user, "en") is None
    finally:
        notify.set_default_mailer(None)

    assert calls == ["POST"]
    assert _status("brevo") == "degraded"
    for forbidden in ("xkeysib", test_user.email, "oobCode"):
        assert forbidden not in caplog.text, forbidden


# --- Last known price (owner decision 2026-12-13) ---------------------------------
# A Yahoo outage longer than the 5-minute quote TTL used to overwrite the cached
# quote with {} and value every holding at 0. Now the last known quote is kept
# (up to 24 h from its fetch) and reported as price_status=last_known with the
# time it was fetched.


@pytest.mark.parametrize("failure", sorted(YAHOO_FAILURES))
def test_a_failed_refresh_keeps_the_last_known_quote(monkeypatch, failure):
    fetched = time.time() - 400
    market_data._cache["AAPL"] = (fetched, {"currentPrice": 190.0, "currency": "USD"})
    _yahoo_fails_with(monkeypatch, YAHOO_FAILURES[failure])

    assert market_data.get_info("AAPL").get("currentPrice") == 190.0
    assert market_data.quote_fetched_at("AAPL") == datetime.fromtimestamp(fetched, tz=timezone.utc)


def test_after_a_failed_refresh_yahoo_is_retried_once_a_minute_not_on_every_request(monkeypatch):
    market_data._cache["AAPL"] = (time.time() - 400, {"currentPrice": 190.0})
    calls = []

    def boom(*args, **kwargs):
        calls.append(args)
        raise ConnectionError("yahoo is down")

    monkeypatch.setattr(yf, "Ticker", boom)
    for _ in range(3):
        assert market_data.get_info("AAPL")["currentPrice"] == 190.0
    assert len(calls) == 1

    # A minute later the provider is asked again, and a fresh answer wins.
    fetched, info, checked = market_data._cache.get("AAPL")
    market_data._cache["AAPL"] = (fetched, info, checked - 61)

    class Fresh:
        def __init__(self, *_):
            pass

        def history(self, **_):
            return pd.DataFrame({"Close": [1.0]})

        info = {"currentPrice": 201.0}

    monkeypatch.setattr(yf, "Ticker", Fresh)
    assert market_data.get_info("AAPL")["currentPrice"] == 201.0
    assert market_data.quote_fetched_at("AAPL") > datetime.fromtimestamp(fetched, tz=timezone.utc)


def test_the_last_known_quote_is_dropped_a_day_after_it_was_fetched(monkeypatch):
    market_data._cache["AAPL"] = (time.time() - 25 * 3600, {"currentPrice": 190.0})
    _yahoo_down(monkeypatch)

    assert market_data.get_info("AAPL") == {}
    assert market_data.quote_fetched_at("AAPL") is None


def test_summary_reports_last_known_prices_with_their_fetch_time(
        db_session, default_portfolio, monkeypatch):
    fetched = time.time() - 30 * 60
    quote_time = int(fetched) - 60
    market_data._cache["AAPL"] = (fetched, {
        "currentPrice": 190.0, "currency": "USD", "shortName": "Apple",
        "regularMarketTime": quote_time, "marketState": "REGULAR",
    })
    _yahoo_down(monkeypatch)
    db_session.add(make_txn("AAPL", "buy", 10, 100.0, currency="USD",
                            portfolio_id=default_portfolio.id, fx_to_czk=20.0))
    db_session.commit()

    result = get_summary(currency="USD", db=db_session, portfolio=default_portfolio)

    fetched_iso = datetime.fromtimestamp(fetched, tz=timezone.utc).isoformat().replace("+00:00", "Z")
    assert result["total_value"] > 0  # not valued at 0
    assert result["price_issues"] == [{"ticker": "AAPL", "status": "last_known"}]
    assert result["prices_fetched_at"] == fetched_iso
