"""`/health` reports the recent outcome of outside providers (audit 55).

It only reads what call sites recorded in `provider_health`; it never calls a
provider and never serves a key, an address or an error text.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

import httpx
import pytest

import provider_health
from billing_config import BillingConfig
from emails.transport import BrevoTransport, EmailSendError, MailerSettings
from jobs import mark_job_succeeded
import main


@pytest.fixture(autouse=True)
def _clean_state():
    provider_health.reset()
    yield
    provider_health.reset()


def _fresh_jobs(db_session):
    now = datetime.now(timezone.utc)
    for name in ("alerts", "autosync", "dividends", "broker_backfill"):
        mark_job_succeeded(db_session, name, now)
    db_session.commit()


def _brevo_transport(handler):
    settings = MailerSettings(
        api_key="xkeysib-secret", sender_email="noreply@mail.portfyl.com", sender_name="Portfyl",
        reply_to="support@portfyl.com", app_url="https://app.portfyl.com", console=False)
    return BrevoTransport(settings, client=httpx.Client(transport=httpx.MockTransport(handler)))


class _Mailer:
    def __init__(self, transport):
        self.transport = transport


class _Mail:
    subject, html, text = "S", "<p>H</p>", "T"


def test_health_lists_every_provider_unknown_or_disabled_without_traffic(db_session):
    _fresh_jobs(db_session)

    providers = main.health(db_session)["checks"]["providers"]

    assert set(providers) == {"yahoo", "brevo", "stripe", "firebase"}
    assert providers["yahoo"]["status"] == "unknown"
    assert providers["firebase"]["status"] == "unknown"
    # The fast suite runs the local edition: no mailer, no billing.
    assert providers["brevo"] == {"status": "disabled"}
    assert providers["stripe"] == {"status": "disabled"}


def test_a_failing_provider_is_shown_but_does_not_degrade_the_overall_status(db_session):
    # The "Dependency health" alert watches the overall status; someone else's
    # outage must not page the founder as if Portfyl's own scheduler broke.
    _fresh_jobs(db_session)
    provider_health.record_failure("yahoo")

    result = main.health(db_session)

    assert result["checks"]["providers"]["yahoo"]["status"] == "degraded"
    assert result["status"] == "ok"


def test_brevo_is_degraded_once_its_health_flag_switched_sending_off(db_session, monkeypatch):
    _fresh_jobs(db_session)
    transport = _brevo_transport(lambda request: httpx.Response(503, json={}))
    monkeypatch.setattr(main.app.state, "portfyl_mailer", _Mailer(transport))
    assert main.health(db_session)["checks"]["providers"]["brevo"]["status"] == "unknown"

    for _ in range(3):
        with pytest.raises(EmailSendError):
            transport.send(to="a@b.cz", email=_Mail, tag="t")

    assert transport.available() is False
    assert main.health(db_session)["checks"]["providers"]["brevo"]["status"] == "degraded"


def test_brevo_shows_ok_after_a_successful_send(db_session, monkeypatch):
    _fresh_jobs(db_session)
    transport = _brevo_transport(lambda request: httpx.Response(201, json={"messageId": "<m>"}))
    monkeypatch.setattr(main.app.state, "portfyl_mailer", _Mailer(transport))

    transport.send(to="a@b.cz", email=_Mail, tag="t")

    assert main.health(db_session)["checks"]["providers"]["brevo"]["status"] == "ok"


def test_stripe_is_disabled_until_billing_is_on_then_follows_recorded_calls(db_session, monkeypatch):
    _fresh_jobs(db_session)
    monkeypatch.setattr(main.app.state, "billing_config", BillingConfig(enabled=True, app_url="https://x"))

    assert main.health(db_session)["checks"]["providers"]["stripe"]["status"] == "unknown"
    provider_health.record_success("stripe")
    assert main.health(db_session)["checks"]["providers"]["stripe"]["status"] == "ok"


def test_health_makes_no_outbound_call_and_leaks_no_secret(db_session, monkeypatch):
    import yfinance

    _fresh_jobs(db_session)

    def boom(*args, **kwargs):
        raise AssertionError("/health must not call a provider")

    transport = _brevo_transport(boom)
    monkeypatch.setattr(main.app.state, "portfyl_mailer", _Mailer(transport))
    monkeypatch.setattr(httpx.Client, "send", boom)
    monkeypatch.setattr(yfinance, "Ticker", boom)
    monkeypatch.setattr(yfinance, "download", boom)

    rendered = json.dumps(main.health(db_session))

    assert "xkeysib" not in rendered
    assert "secret" not in rendered


def test_database_failure_response_is_unchanged_by_providers():
    class BrokenSession:
        def execute(self, _statement):
            raise RuntimeError("postgres://user:secret@host/database")

    result = main.health(BrokenSession())

    assert result["status"] == "degraded"
    assert result["checks"]["database"] == {"status": "error", "error_type": "RuntimeError"}
    assert "secret" not in str(result)


def test_health_route_answers_while_yahoo_and_brevo_are_really_down(db_session, monkeypatch):
    """The outages come from real failing calls (not hand-written flags), and
    /health must then answer 200, show both as degraded, keep the overall
    status ok, and not call either provider again."""
    import yfinance
    from fastapi.testclient import TestClient

    import market_data
    from database import get_db

    _fresh_jobs(db_session)
    market_data._cache.clear()  # a quote another test cached would hide the failing call
    market_data._inflight.clear()

    def yahoo_down(*args, **kwargs):
        raise ConnectionError("yahoo is down xkeysib-secret")

    monkeypatch.setattr(yfinance, "Ticker", yahoo_down)
    monkeypatch.setattr(yfinance, "download", yahoo_down)
    assert market_data.get_info("AAPL") == {}

    transport = _brevo_transport(lambda request: httpx.Response(503, json={}))
    monkeypatch.setattr(main.app.state, "portfyl_mailer", _Mailer(transport))
    for _ in range(3):
        with pytest.raises(EmailSendError):
            transport.send(to="a@b.cz", email=_Mail, tag="t")
    assert transport.available() is False

    # From here on any provider call fails the test.
    outbound: list[str] = []
    real_send = httpx.Client.send

    def counted(*args, **kwargs):
        outbound.append("call")
        raise AssertionError("/health must not call a provider")

    def guarded_send(self, request, *args, **kwargs):
        # Starlette's TestClient is itself an httpx.Client and sends the
        # request to the app through Client.send (Python 3.14 / newer
        # starlette), so only block real outbound provider calls.
        if request.url.host == "testserver":
            return real_send(self, request, *args, **kwargs)
        return counted()

    monkeypatch.setattr(httpx.Client, "send", guarded_send)
    monkeypatch.setattr(yfinance, "Ticker", counted)
    monkeypatch.setattr(yfinance, "download", counted)
    main.app.dependency_overrides[get_db] = lambda: db_session
    try:
        response = TestClient(main.app).get("/health")
    finally:
        main.app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["checks"]["providers"]["yahoo"]["status"] == "degraded"
    assert body["checks"]["providers"]["brevo"]["status"] == "degraded"
    assert outbound == []
    assert "xkeysib" not in response.text and "secret" not in response.text
