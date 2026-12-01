"""Sign-in alert e-mail: the unfamiliar-device rule, the best-effort notice
and the `new_sign_in` message itself."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

import sign_in_alerts
from emails import notify
from emails.catalog import ENGLISH, LANGUAGES, EmailKind, locale_for
from emails.render import TemplateError, render
from emails.transport import EmailSendError
from models import AuthSession, User

APP_URL = "https://app.example.test"
ADDRESS = "secret.person@example.com"
NOW = datetime(2026, 12, 1, 12, 0, tzinfo=timezone.utc)

CHROME_WIN = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
CHROME_WIN_NEWER = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.6778.86 Safari/537.36"
FIREFOX_WIN = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0"


class FakeTransport:
    def __init__(self, *, available=True, error=None):
        self._available, self._error = available, error
        self.sent = []

    def available(self):
        return self._available

    def send(self, *, to, email, tag):
        if self._error is not None:
            raise self._error
        self.sent.append((to, email, tag))
        return "msg-1"

    def probe(self):
        return None


class FakeMailer:
    def __init__(self, transport):
        self.transport = transport


@pytest.fixture(autouse=True)
def _mailer_env(monkeypatch):
    monkeypatch.setenv("PORTFYL_EMAIL_TRANSPORT", "console")
    monkeypatch.setenv("PORTFYL_EMAIL_APP_URL", APP_URL)
    monkeypatch.delenv("PORTFYL_BREVO_API_KEY", raising=False)
    notify.set_default_mailer(None)
    yield
    notify.set_default_mailer(None)


def _use(transport):
    notify.set_default_mailer(FakeMailer(transport))
    return transport


def _user(db, email=ADDRESS):
    user = User(id=uuid4(), firebase_uid=f"uid-{uuid4()}", email=email)
    db.add(user)
    db.flush()
    return user


def _session(db, user, *, country="DE", user_agent=CHROME_WIN, age_days=0, revoked=False):
    created = NOW - timedelta(days=age_days)
    row = AuthSession(
        user_id=user.id,
        token_digest=uuid4().hex + uuid4().hex,
        csrf_digest="x",
        created_at=created,
        expires_at=created + timedelta(days=30),
        revoked_at=created + timedelta(hours=1) if revoked else None,
        user_agent=user_agent,
        country=country,
    )
    db.add(row)
    db.flush()
    return row


# --- rule D3 -----------------------------------------------------------------


def test_first_session_is_never_unfamiliar(db_session):
    user = _user(db_session)
    first = _session(db_session, user)
    assert sign_in_alerts.is_unfamiliar(db_session, user.id, first) is False


def test_same_country_and_device_family_is_familiar(db_session):
    user = _user(db_session)
    _session(db_session, user, user_agent=CHROME_WIN, age_days=5)
    new = _session(db_session, user, user_agent=CHROME_WIN_NEWER)
    assert sign_in_alerts.is_unfamiliar(db_session, user.id, new) is False


def test_new_country_is_unfamiliar(db_session):
    user = _user(db_session)
    _session(db_session, user, country="DE", age_days=5)
    new = _session(db_session, user, country="BR")
    assert sign_in_alerts.is_unfamiliar(db_session, user.id, new) is True


def test_new_browser_in_the_same_country_is_unfamiliar(db_session):
    user = _user(db_session)
    _session(db_session, user, user_agent=CHROME_WIN, age_days=5)
    new = _session(db_session, user, user_agent=FIREFOX_WIN)
    assert sign_in_alerts.is_unfamiliar(db_session, user.id, new) is True


def test_a_revoked_earlier_session_still_makes_the_device_familiar(db_session):
    user = _user(db_session)
    _session(db_session, user, age_days=5, revoked=True)
    new = _session(db_session, user)
    assert sign_in_alerts.is_unfamiliar(db_session, user.id, new) is False


def test_other_users_sessions_are_ignored(db_session):
    alice, bob = _user(db_session, "alice@example.com"), _user(db_session, "bob@example.com")
    _session(db_session, bob, country="FR", age_days=5)
    only = _session(db_session, alice, country="DE", age_days=3)
    # Bob's sessions do not count as Alice's history: hers is her only row.
    assert sign_in_alerts.is_unfamiliar(db_session, alice.id, only) is False
    # Bob has a matching FR/Chrome row, which must not make Alice's FR sign-in familiar.
    new = _session(db_session, alice, country="FR")
    assert sign_in_alerts.is_unfamiliar(db_session, alice.id, new) is True


def test_unknown_country_matches_unknown_country(db_session):
    user = _user(db_session)
    _session(db_session, user, country=None, age_days=5)
    same = _session(db_session, user, country=None)
    assert sign_in_alerts.is_unfamiliar(db_session, user.id, same) is False
    known = _session(db_session, user, country="DE")
    assert sign_in_alerts.is_unfamiliar(db_session, user.id, known) is True


# --- maybe_notify_new_sign_in ------------------------------------------------


def _unfamiliar(db):
    user = _user(db)
    _session(db, user, country="DE", age_days=5)
    return user, _session(db, user, country="BR", user_agent=FIREFOX_WIN)


def test_sends_one_email_when_unfamiliar(db_session):
    user, new = _unfamiliar(db_session)
    transport = _use(FakeTransport())

    sign_in_alerts.maybe_notify_new_sign_in(db_session, user, new, "en")

    (to, email, tag), = transport.sent
    assert to == ADDRESS and tag == "new_sign_in"
    assert email.subject == "New sign-in to your Portfyl account"
    assert "Firefox on Windows" in email.text and "BR" in email.text
    assert "1 December 2026, 12:00 UTC" in email.text
    assert f"{APP_URL}/settings?section=security" in email.text
    assert f"{APP_URL}/forgot-password" in email.text
    assert ADDRESS not in email.text and ADDRESS not in email.html


def test_language_is_used_and_unknown_values_are_localized(db_session):
    user = _user(db_session)
    _session(db_session, user, country="DE", age_days=5)
    new = _session(db_session, user, country=None, user_agent="curl/8")
    transport = _use(FakeTransport())

    sign_in_alerts.maybe_notify_new_sign_in(db_session, user, new, "cs")

    email = transport.sent[0][1]
    assert email.subject == "Nové přihlášení k účtu Portfyl"
    assert "Neznámé zařízení" in email.text and "Neznámá" in email.text
    assert "1. prosince 2026, 12:00 UTC" in email.text


def test_garbage_language_falls_back_to_english(db_session):
    user, new = _unfamiliar(db_session)
    transport = _use(FakeTransport())
    sign_in_alerts.maybe_notify_new_sign_in(db_session, user, new, "zz-ZZ")
    assert transport.sent[0][1].subject == "New sign-in to your Portfyl account"
    sign_in_alerts.maybe_notify_new_sign_in(db_session, user, new, None)
    assert len(transport.sent) == 2


def test_familiar_sign_in_sends_nothing_and_logs_it(db_session, caplog):
    user = _user(db_session)
    _session(db_session, user, age_days=5)
    new = _session(db_session, user, user_agent=CHROME_WIN_NEWER)
    transport = _use(FakeTransport())

    with caplog.at_level(logging.INFO, logger="portfyl.auth"):
        sign_in_alerts.maybe_notify_new_sign_in(db_session, user, new, "en")

    assert transport.sent == []
    assert "new_sign_in_notice outcome=skipped_familiar" in caplog.text


def test_first_sign_in_sends_nothing(db_session):
    user = _user(db_session)
    first = _session(db_session, user)
    transport = _use(FakeTransport())
    sign_in_alerts.maybe_notify_new_sign_in(db_session, user, first, "en")
    assert transport.sent == []


def test_a_failing_transport_does_not_raise_and_leaks_nothing(db_session, caplog):
    user, new = _unfamiliar(db_session)
    _use(FakeTransport(error=EmailSendError(f"boom {ADDRESS}")))

    with caplog.at_level(logging.INFO):
        sign_in_alerts.maybe_notify_new_sign_in(db_session, user, new, "en")

    assert ADDRESS not in caplog.text and "Firefox" not in caplog.text


def test_a_bug_inside_the_alert_is_swallowed_and_logged(db_session, monkeypatch, caplog):
    user, new = _unfamiliar(db_session)

    def explode(*args, **kwargs):
        raise RuntimeError(f"secret {ADDRESS}")

    monkeypatch.setattr(sign_in_alerts, "is_unfamiliar", explode)
    with caplog.at_level(logging.INFO, logger="portfyl.auth"):
        sign_in_alerts.maybe_notify_new_sign_in(db_session, user, new, "en")

    assert "new_sign_in_notice outcome=failed error=RuntimeError" in caplog.text
    assert ADDRESS not in caplog.text


def test_mailer_off_sends_nothing_and_does_not_raise(db_session, monkeypatch, caplog):
    user, new = _unfamiliar(db_session)
    monkeypatch.delenv("PORTFYL_EMAIL_TRANSPORT", raising=False)
    transport = _use(FakeTransport())

    with caplog.at_level(logging.INFO, logger="portfyl.auth"):
        sign_in_alerts.maybe_notify_new_sign_in(db_session, user, new, "en")

    assert transport.sent == []
    assert "new_sign_in_notice outcome=mailer_off" in caplog.text


def test_unavailable_transport_does_not_raise(db_session):
    user, new = _unfamiliar(db_session)
    transport = _use(FakeTransport(available=False))
    sign_in_alerts.maybe_notify_new_sign_in(db_session, user, new, "en")
    assert transport.sent == []


# --- the message ---------------------------------------------------------------


@pytest.mark.parametrize("lang", LANGUAGES)
@pytest.mark.parametrize("country", ["DE", None])
def test_new_sign_in_renders_in_every_language(lang, country):
    locale = locale_for(lang)
    shown = country or locale.unknown_country
    mail = render(
        EmailKind.NEW_SIGN_IN, lang,
        params={"device": "Chrome on Windows", "country": shown, "datetime": "1 Dec 2026, 12:00 UTC"},
        action_url=f"{APP_URL}/settings?section=security",
        link_url=f"{APP_URL}/forgot-password",
    )
    assert f"{APP_URL}/settings?section=security" in mail.html and f"{APP_URL}/settings?section=security" in mail.text
    assert f"{APP_URL}/forgot-password" in mail.html and f"{APP_URL}/forgot-password" in mail.text
    assert "Chrome on Windows" in mail.text and shown in mail.text
    assert "{" not in mail.html and "{" not in mail.text
    assert locale.messages[EmailKind.NEW_SIGN_IN].footer_reason == "account"


def test_a_link_without_link_url_is_a_template_error():
    with pytest.raises(TemplateError):
        render(EmailKind.NEW_SIGN_IN, "en",
               params={"device": "x", "country": "DE", "datetime": "y"}, action_url=APP_URL)
    with pytest.raises(TemplateError):
        render(EmailKind.NEW_SIGN_IN, "en",
               params={"device": "x", "country": "DE", "datetime": "y"}, action_url=APP_URL,
               link_url="javascript:alert(1)")


def test_english_source_has_the_agreed_copy():
    content = ENGLISH.messages[EmailKind.NEW_SIGN_IN]
    assert content.button == "Review your devices"
    assert content.note == "Not you? Reset your password right away and sign out other devices."
    assert "IP" not in " ".join((content.subject, *content.paragraphs, content.note))
