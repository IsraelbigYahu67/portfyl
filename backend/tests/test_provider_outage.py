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
