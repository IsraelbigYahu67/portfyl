"""Lifecycle e-mails (roadmap 192): eligibility, idempotence, claim removal on a
failed send, the per-run cap, the off switch, and the unsubscribe token and page.

Nothing here reaches a network: the mailer is a fake that records messages."""
from __future__ import annotations

import asyncio
import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

import lifecycle_emails as lc
from database import get_db
from emails.transport import EmailSendError
from models import (
    AuditLog,
    EmailPreference,
    LifecycleEmailLog,
    Membership,
    Subscription,
    TrialGrant,
    Transaction,
    User,
    Workspace,
)
from routers import email_unsubscribe

NOW = datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc)
ENV = {
    "PORTFYL_EDITION": "cloud",
    lc.ENABLED_ENV: "1",
    lc.APP_URL_ENV: "https://app.portfyl.com",
    lc.KEY_ENV: "k" * 40,
}


class FakeTransport:
    def __init__(self, fail=False):
        self.fail = fail
        self.sent = []

    def available(self):
        return True

    def send(self, *, to, email, tag, headers=None):
        if self.fail:
            raise EmailSendError("brevo_http_500")
        self.sent.append({"to": to, "email": email, "tag": tag, "headers": headers or {}})
        return "id"

    def probe(self):
        return None


class FakeMailer:
    def __init__(self, fail=False):
        self.transport = FakeTransport(fail)


def run(db, mailer, env=ENV, now=NOW):
    return asyncio.run(lc.lifecycle_emails_pass(db, now, mailer=mailer, env=env))


def make_user(db, *, age_days, opt_in=True, verified=True, disabled=False, role="owner",
              email=None, ws=None, ws_archived=False):
    user = User(
        id=uuid.uuid4(), email=email or f"{uuid.uuid4().hex[:8]}@example.com",
        email_verified_at=NOW if verified else None,
        disabled_at=NOW if disabled else None,
        created_at=NOW - timedelta(days=age_days),
    )
    db.add(user)
    if ws is None:
        ws = Workspace(id=uuid.uuid4(), name="w", archived_at=NOW if ws_archived else None)
        db.add(ws)
    db.flush()
    db.add(Membership(user_id=user.id, workspace_id=ws.id, role=role, status="active"))
    if opt_in is not None:
        db.add(EmailPreference(user_id=user.id, lifecycle_emails=opt_in))
    db.commit()
    return user, ws


def add_txn(db, ws, source="manual"):
    db.add(Transaction(
        workspace_id=ws.id, portfolio_id=1, ticker="AAPL", type="buy", shares=1, price=1,
        currency="USD", date=date(2026, 12, 1), source=source,
    ))
    db.commit()


def add_trial(db, ws, ends_in_days):
    db.add(TrialGrant(
        workspace_id=ws.id, started_at=NOW - timedelta(days=10 - ends_in_days),
        ends_at=NOW + timedelta(days=ends_in_days),
    ))
    db.commit()


@pytest.fixture(autouse=True)
def _portfolio_fk(db_session):
    # SQLite does not enforce the composite portfolio FK; nothing to create.
    yield


def kinds(mailer):
    return sorted(m["tag"] for m in mailer.transport.sent)


# --- eligibility per kind -----------------------------------------------------


def test_welcome_goes_out_once_for_an_opted_in_user_in_window(db_session):
    make_user(db_session, age_days=1.5)
    mailer = FakeMailer()
    assert len(run(db_session, mailer)) == 1
    assert kinds(mailer) == ["welcome_tips"]
    sent = mailer.transport.sent[0]
    assert "Unsubscribe" in sent["email"].text
    assert "Jakub Zoubek" in sent["email"].text  # sender identification
    assert sent["headers"]["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert sent["headers"]["List-Unsubscribe"].startswith("<https://app.portfyl.com/api/email/unsubscribe?token=")
    assert "https://app.portfyl.com/api/email/unsubscribe?token=" in sent["email"].html


@pytest.mark.parametrize("kwargs", [
    {"opt_in": False}, {"opt_in": None}, {"verified": False}, {"disabled": True},
    {"role": "viewer"}, {"ws_archived": True}, {"age_days": 0.2}, {"age_days": 20},
])
def test_welcome_ineligible_users_get_nothing(db_session, kwargs):
    make_user(db_session, **{"age_days": 1.5, **kwargs})
    mailer = FakeMailer()
    assert run(db_session, mailer) == []
    assert mailer.transport.sent == []
    assert db_session.scalars(select(LifecycleEmailLog)).all() == []


def test_import_nudge_only_while_workspace_has_no_real_transaction(db_session):
    _, empty_ws = make_user(db_session, age_days=4)
    _, demo_ws = make_user(db_session, age_days=4)
    _, full_ws = make_user(db_session, age_days=4)
    add_txn(db_session, demo_ws, source="demo")
    add_txn(db_session, full_ws, source="ibkr")
    mailer = FakeMailer()
    assert len(run(db_session, mailer)) == 2
    assert kinds(mailer) == ["import_nudge", "import_nudge"]


def test_trial_ending_once_per_trial_while_still_on_the_trial(db_session):
    _, ws = make_user(db_session, age_days=8)
    add_trial(db_session, ws, ends_in_days=1.5)
    mailer = FakeMailer()
    assert len(run(db_session, mailer)) == 1
    assert kinds(mailer) == ["trial_ending"]
    assert "11 December 2026" in mailer.transport.sent[0]["email"].subject or \
        "December 2026" in mailer.transport.sent[0]["email"].subject


def test_trial_ending_not_sent_when_trial_is_far_or_over(db_session):
    _, far = make_user(db_session, age_days=8)
    add_trial(db_session, far, ends_in_days=5)
    _, over = make_user(db_session, age_days=8)
    add_trial(db_session, over, ends_in_days=-0.5)
    mailer = FakeMailer()
    assert run(db_session, mailer) == []


def test_trial_ending_not_sent_when_a_live_subscription_exists(db_session):
    _, ws = make_user(db_session, age_days=8)
    add_trial(db_session, ws, ends_in_days=1.5)
    db_session.add(Subscription(
        workspace_id=ws.id, stripe_subscription_id="sub_1", stripe_customer_id="cus_1", stripe_price_id="price_x",
        plan="pro", status="active",
        current_period_end=NOW + timedelta(days=20),
    ))
    db_session.commit()
    mailer = FakeMailer()
    assert run(db_session, mailer) == []


def test_local_edition_sends_nothing(db_session):
    make_user(db_session, age_days=1.5)
    mailer = FakeMailer()
    assert run(db_session, mailer, env={**ENV, "PORTFYL_EDITION": "local"}) == []
    assert mailer.transport.sent == []


def test_missing_key_or_app_url_sends_nothing(db_session):
    make_user(db_session, age_days=1.5)
    mailer = FakeMailer()
    assert run(db_session, mailer, env={**ENV, lc.KEY_ENV: ""}) == []
    assert run(db_session, mailer, env={**ENV, lc.APP_URL_ENV: ""}) == []
    assert mailer.transport.sent == []


# --- switch, idempotence, claims, cap ----------------------------------------------


def test_flag_off_is_a_noop_and_logs_once(db_session, caplog):
    make_user(db_session, age_days=1.5)
    mailer = FakeMailer()
    lc._logged_off = False
    off = {k: v for k, v in ENV.items() if k != lc.ENABLED_ENV}
    with caplog.at_level("INFO", logger="portfyl.lifecycle_emails"):
        assert run(db_session, mailer, env=off) == []
        assert run(db_session, mailer, env={**ENV, lc.ENABLED_ENV: "0"}) == []
    assert mailer.transport.sent == []
    assert db_session.scalars(select(LifecycleEmailLog)).all() == []
    assert sum("skipped" in r.getMessage() for r in caplog.records) == 1


def test_second_run_sends_nothing(db_session):
    make_user(db_session, age_days=1.5)
    mailer = FakeMailer()
    assert len(run(db_session, mailer)) == 1
    assert run(db_session, mailer) == []
    assert len(mailer.transport.sent) == 1
    log_row, = db_session.scalars(select(LifecycleEmailLog)).all()
    assert (log_row.kind, log_row.period_key) == ("welcome_tips", "once")


def test_failed_send_removes_the_claim_so_the_next_run_retries(db_session):
    make_user(db_session, age_days=1.5)
    other, _ = make_user(db_session, age_days=0.1, opt_in=False)  # keeps "all failed" honest
    failing = FakeMailer(fail=True)
    with pytest.raises(RuntimeError):
        run(db_session, failing)  # every attempt failed: heartbeat must stay stale
    assert db_session.scalars(select(LifecycleEmailLog)).all() == []
    good = FakeMailer()
    assert len(run(db_session, good)) == 1


def test_a_single_failure_among_successes_does_not_fail_the_run(db_session):
    make_user(db_session, age_days=1.5)
    make_user(db_session, age_days=1.6)
    mailer = FakeMailer()
    original = mailer.transport.send
    calls = {"n": 0}

    def flaky(**kw):
        calls["n"] += 1
        if calls["n"] == 1:
            raise EmailSendError("brevo_http_400")
        return original(**kw)

    mailer.transport.send = flaky
    assert len(run(db_session, mailer)) == 1
    assert len(db_session.scalars(select(LifecycleEmailLog)).all()) == 1


def test_per_run_cap_limits_the_claims(db_session):
    for _ in range(5):
        make_user(db_session, age_days=1.5)
    mailer = FakeMailer()
    env = {**ENV, lc.MAX_PER_RUN_ENV: "2"}
    assert len(run(db_session, mailer, env=env)) == 2
    assert len(run(db_session, mailer, env=env)) == 2  # the rest follows in later runs
    assert len(run(db_session, mailer, env=env)) == 1
    assert len(mailer.transport.sent) == 5


def test_cap_zero_sends_nothing_and_bad_cap_falls_back_to_default():
    assert lc.max_per_run({lc.MAX_PER_RUN_ENV: "0"}) == 0
    assert lc.max_per_run({lc.MAX_PER_RUN_ENV: "abc"}) == lc.DEFAULT_MAX_PER_RUN
    assert lc.max_per_run({}) == 200


# --- token -----------------------------------------------------------------------------


def test_token_roundtrip_and_tamper():
    uid = uuid.uuid4()
    token = lc.make_unsubscribe_token(uid, ENV)
    assert lc.verify_unsubscribe_token(token, ENV) == uid
    user_hex, sig = token.split(".")
    other = uuid.uuid4().hex
    forged = [
        f"{other}.{sig}",                       # another user with a stolen signature
        f"{user_hex}.{'0' * 64}",
        f"{user_hex}.{sig[:-1]}{'0' if sig[-1] != '0' else '1'}",
        user_hex, "", ".", "x" * 300, f"{user_hex}.", f"zz{user_hex[2:]}.{sig}",
    ]
    for bad in forged:
        assert lc.verify_unsubscribe_token(bad, ENV) is None
    assert lc.verify_unsubscribe_token(None, ENV) is None
    assert lc.verify_unsubscribe_token(token, {**ENV, lc.KEY_ENV: "z" * 40}) is None


def test_token_has_no_expiry_and_needs_the_key():
    uid = uuid.uuid4()
    assert lc.make_unsubscribe_token(uid, {}) is None
    assert lc.verify_unsubscribe_token(lc.make_unsubscribe_token(uid, ENV), {}) is None


# --- unsubscribe endpoint ------------------------------------------------------------------


@pytest.fixture
def client(db_session):
    app = FastAPI()
    app.include_router(email_unsubscribe.router, prefix="/api")
    app.dependency_overrides[get_db] = lambda: db_session
    return TestClient(app)


def _token(user):
    import os
    return lc.make_unsubscribe_token(user.id, os.environ)


def test_get_shows_a_button_and_changes_nothing(client, db_session):
    user, _ = make_user(db_session, age_days=2)
    page = client.get(f"/api/email/unsubscribe?token={_token(user)}&lang=cs")
    assert page.status_code == 200 and "<form" in page.text and 'method="post"' in page.text
    assert "Odhlásit" in page.text and 'lang="cs"' in page.text
    assert page.headers["cache-control"] == "no-store"
    pref = db_session.scalar(select(EmailPreference).where(EmailPreference.user_id == user.id))
    assert pref.lifecycle_emails is True


def test_post_unsubscribes_only_that_user_and_audits(client, db_session):
    alice, _ = make_user(db_session, age_days=2)
    bob, _ = make_user(db_session, age_days=2)
    resp = client.post(
        f"/api/email/unsubscribe?token={_token(alice)}",
        content="List-Unsubscribe=One-Click",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert resp.status_code == 200
    db_session.expire_all()
    prefs = {p.user_id: p.lifecycle_emails for p in db_session.scalars(select(EmailPreference))}
    assert prefs == {alice.id: False, bob.id: True}
    audit, = db_session.scalars(select(AuditLog).where(AuditLog.action == "email.unsubscribed")).all()
    assert audit.actor_user_id == alice.id


def test_unsubscribed_user_gets_no_more_mail(client, db_session):
    user, _ = make_user(db_session, age_days=1.5)
    client.post(f"/api/email/unsubscribe?token={_token(user)}")
    mailer = FakeMailer()
    assert run(db_session, mailer) == []


def test_every_outcome_answers_the_same(client, db_session):
    user, _ = make_user(db_session, age_days=2)
    good = client.post(f"/api/email/unsubscribe?token={_token(user)}&lang=en")
    again = client.post(f"/api/email/unsubscribe?token={_token(user)}&lang=en")
    unknown = client.post(f"/api/email/unsubscribe?token={lc.make_unsubscribe_token(uuid.uuid4(), __import__('os').environ)}&lang=en")
    garbage = client.post("/api/email/unsubscribe?token=garbage&lang=en")
    missing = client.post("/api/email/unsubscribe")
    assert {r.status_code for r in (good, again, unknown, garbage, missing)} == {200}
    assert good.text == again.text == unknown.text == garbage.text == missing.text
    assert len(db_session.scalars(select(AuditLog).where(AuditLog.action == "email.unsubscribed")).all()) == 1


def test_a_user_without_a_preference_row_gets_none_created(client, db_session):
    user, _ = make_user(db_session, age_days=2, opt_in=None)
    client.post(f"/api/email/unsubscribe?token={_token(user)}")
    assert db_session.scalars(select(EmailPreference)).all() == []


def test_every_language_has_a_page():
    from emails.catalog import LANGUAGES
    assert set(email_unsubscribe._TEXTS) == set(LANGUAGES)
