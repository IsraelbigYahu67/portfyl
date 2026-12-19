"""DirectCase findings 2, 6 and 8: the contract confirmation carries the Terms as
a PDF attachment and the operator's phone, never shows a dash for the consent
time, and a new e-mail tells the customer when an unpaid subscription falls back
to the Free plan.

The tests never depend on a real PDF in the repository: ``LEGAL_DOCS_DIR`` is
pointed at a temporary folder.
"""

from __future__ import annotations

import base64
import io
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy import select

import billing_notices
from billing_config import CHECKOUT_CONSENT_VERSION, BillingConfig
from billing_notices import (
    CONFIRMATION_FAILED_ACTION,
    CONFIRMATION_SENT_ACTION,
    retry_failed_contract_confirmations,
)
from billing_sync import apply_subscription
from edition import Edition
from emails import notify
from emails.transport import BrevoTransport, ConsoleTransport, MailerSettings
from entitlements import resolve_entitlements
from legal_acceptance import LEGAL_TERMS_VERSION
from models import AuditLog, BillingCustomer, Subscription
from plans import PlanTier
from tests.test_billing import ENV, NOW, _remote

APP_URL = "https://portfyl.example"
PDF_CS = b"%PDF-1.4 czech terms"
PDF_EN = b"%PDF-1.4 english terms"


@pytest.fixture
def config() -> BillingConfig:
    return BillingConfig.from_env(ENV)


@pytest.fixture
def pdf_dir(tmp_path, monkeypatch):
    (tmp_path / f"portfyl-podminky-{LEGAL_TERMS_VERSION}-cs.pdf").write_bytes(PDF_CS)
    (tmp_path / f"portfyl-terms-{LEGAL_TERMS_VERSION}-en.pdf").write_bytes(PDF_EN)
    monkeypatch.setattr(billing_notices, "LEGAL_DOCS_DIR", tmp_path)
    monkeypatch.delenv("PORTFYL_OPERATOR_PHONE", raising=False)
    return tmp_path


class Transport:
    def __init__(self):
        self.sent = []

    def available(self):
        return True

    def send(self, *, to, email, tag, headers=None, attachments=()):
        self.sent.append(SimpleNamespace(
            to=to, subject=email.subject, text=email.text, html=email.html, tag=tag,
            attachments=list(attachments),
        ))
        return "msg_1"


@pytest.fixture
def mailer(db_session, test_workspace):
    transport = Transport()
    mailer = SimpleNamespace(transport=transport)
    notify.set_default_mailer(mailer)
    yield mailer
    notify.set_default_mailer(None)


def _customer(db, workspace, *, lang="cs", email="owner@example.com"):
    db.add(BillingCustomer(
        workspace_id=workspace.id, stripe_customer_id="cus_1", notice_email=email, notice_lang=lang,
    ))
    db.flush()


def _checkout_event(db, request_context, *, consent=True, at=None):
    from audit import record_audit_event

    row = record_audit_event(
        db,
        actor_user_id=request_context.user.id,
        workspace_id=request_context.workspace.id,
        action="billing.checkout.created",
        target_type="workspace",
        target_id=str(request_context.workspace.public_id),
        metadata={"plan": "investor", "immediate_start_consent": consent,
                  "consent_version": CHECKOUT_CONSENT_VERSION},
    )
    row.created_at = at or datetime(2026, 10, 28, 11, 59, tzinfo=timezone.utc)
    db.flush()
    return row


def _apply(db, workspace, config, *, status="active", now=NOW, **extra):
    row = apply_subscription(
        db, workspace_id=workspace.id,
        remote=_remote(status=status, workspace_public_id=workspace.public_id, **extra),
        config=config, now=now,
    )
    if row.created_at is None or row.created_at.replace(tzinfo=timezone.utc) > now:
        row.created_at = now  # not the wall clock: the tests must not depend on it
    db.commit()
    return row


def _actions(db, *names):
    return [row.action for row in db.scalars(select(AuditLog).order_by(AuditLog.created_at, AuditLog.id)).all()
            if row.action in names]


# ---------------------------------------------------------------------------
# The Terms PDF
# ---------------------------------------------------------------------------


def test_confirmation_attaches_terms_pdf_for_version(
    db_session, request_context, test_workspace, config, mailer, pdf_dir,
):
    _customer(db_session, test_workspace, lang="cs")
    _checkout_event(db_session, request_context)

    _apply(db_session, test_workspace, config)

    (message,) = mailer.transport.sent
    assert message.attachments == [
        (f"portfyl-podminky-{LEGAL_TERMS_VERSION}-cs.pdf", PDF_CS, "application/pdf")
    ]


def test_confirmation_attaches_the_english_terms_to_every_other_language(
    db_session, request_context, test_workspace, config, mailer, pdf_dir,
):
    _customer(db_session, test_workspace, lang="de")
    _checkout_event(db_session, request_context)

    _apply(db_session, test_workspace, config)

    (message,) = mailer.transport.sent
    assert message.attachments == [
        (f"portfyl-terms-{LEGAL_TERMS_VERSION}-en.pdf", PDF_EN, "application/pdf")
    ]


def test_confirmation_not_sent_without_pdf(
    db_session, request_context, test_workspace, config, mailer, pdf_dir,
):
    for path in pdf_dir.iterdir():
        path.unlink()
    _customer(db_session, test_workspace)
    _checkout_event(db_session, request_context)

    _apply(db_session, test_workspace, config)

    # Activation is not held back, but nothing went out and the failure is recorded.
    assert mailer.transport.sent == []
    assert resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=test_workspace.id).plan is PlanTier.INVESTOR
    assert _actions(db_session, CONFIRMATION_FAILED_ACTION, CONFIRMATION_SENT_ACTION) == [CONFIRMATION_FAILED_ACTION]

    # The daily reconcile retries; it succeeds once the file is there.
    assert retry_failed_contract_confirmations(db_session, test_workspace.id, app_url=APP_URL) is False
    (pdf_dir / f"portfyl-podminky-{LEGAL_TERMS_VERSION}-cs.pdf").write_bytes(PDF_CS)
    assert retry_failed_contract_confirmations(db_session, test_workspace.id, app_url=APP_URL) is True
    (message,) = mailer.transport.sent
    assert message.attachments[0][0] == f"portfyl-podminky-{LEGAL_TERMS_VERSION}-cs.pdf"


# ---------------------------------------------------------------------------
# Phone and the online withdrawal sentence
# ---------------------------------------------------------------------------


def test_confirmation_contains_phone_and_online_withdrawal_sentence(
    db_session, request_context, test_workspace, config, mailer, pdf_dir, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_OPERATOR_PHONE", "+420 123 456 789")
    _customer(db_session, test_workspace, lang="cs")
    _checkout_event(db_session, request_context)

    _apply(db_session, test_workspace, config)

    (message,) = mailer.transport.sent
    assert "+420 123 456 789" in message.text
    assert f"Můžete rovněž uplatnit své právo odstoupit od smlouvy online na {APP_URL}/pricing" in message.text
    assert "v příloze" in message.text  # the Terms are attached
    assert "{" not in message.html and "**" not in message.text


def test_the_english_confirmation_has_the_same_parts(
    db_session, request_context, test_workspace, config, mailer, pdf_dir, monkeypatch,
):
    monkeypatch.setenv("PORTFYL_OPERATOR_PHONE", "+420 123 456 789")
    _customer(db_session, test_workspace, lang="en")
    _checkout_event(db_session, request_context)

    _apply(db_session, test_workspace, config)

    (message,) = mailer.transport.sent
    assert "+420 123 456 789" in message.text
    assert f"You can also exercise your right of withdrawal online at {APP_URL}/pricing" in message.text
    assert "attached" in message.text


def test_the_phone_is_left_out_when_it_is_not_set(
    db_session, request_context, test_workspace, config, mailer, pdf_dir,
):
    _customer(db_session, test_workspace, lang="cs")
    _checkout_event(db_session, request_context)

    _apply(db_session, test_workspace, config)

    (message,) = mailer.transport.sent
    assert "tel." not in message.text
    assert "(support@portfyl.com)." in message.text


# ---------------------------------------------------------------------------
# The consent time is never a dash
# ---------------------------------------------------------------------------


def test_confirmation_never_shows_dash_for_consent_time(
    db_session, request_context, test_workspace, config, mailer, pdf_dir,
):
    _customer(db_session, test_workspace, lang="en")
    # A checkout record that says "no consent": the message is held, not sent with a dash.
    _checkout_event(db_session, request_context, consent=False, at=datetime(2026, 10, 28, 11, 0, tzinfo=timezone.utc))

    _apply(db_session, test_workspace, config)

    assert mailer.transport.sent == []
    assert _actions(db_session, CONFIRMATION_FAILED_ACTION, CONFIRMATION_SENT_ACTION) == [CONFIRMATION_FAILED_ACTION]
    # Activation is not held back.
    assert resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=test_workspace.id).plan is PlanTier.INVESTOR
    # Still no consent: the retry sends nothing.
    assert retry_failed_contract_confirmations(db_session, test_workspace.id, app_url=APP_URL) is False
    assert mailer.transport.sent == []

    # Once a consent is on record, the retry sends it with a real time.
    _checkout_event(db_session, request_context, consent=True, at=datetime(2026, 10, 28, 11, 30, tzinfo=timezone.utc))
    assert retry_failed_contract_confirmations(db_session, test_workspace.id, app_url=APP_URL) is True
    (message,) = mailer.transport.sent
    assert "wording version -" not in message.text
    assert "recorded this request on 28 October 2026, 12:30 CET" in message.text


def test_a_subscription_without_any_checkout_record_is_held_and_recorded_against_the_owner(
    db_session, request_context, test_workspace, config, mailer, pdf_dir, caplog,
):
    """Created outside Portfyl's checkout: no consent is on record, so no message
    is sent with a dash; a ``.failed`` row (owner as actor) and an ERROR log make
    it traceable, and the daily retry keeps looking."""
    _customer(db_session, test_workspace, lang="en")

    with caplog.at_level("WARNING", logger="portfyl.billing.notices"):
        _apply(db_session, test_workspace, config)

    assert mailer.transport.sent == []
    assert _actions(db_session, CONFIRMATION_SENT_ACTION, CONFIRMATION_FAILED_ACTION) == [CONFIRMATION_FAILED_ACTION]
    assert any(r.levelname == "ERROR" and "outcome=consent_missing" in r.message for r in caplog.records)
    assert retry_failed_contract_confirmations(db_session, test_workspace.id, app_url=APP_URL) is False
    assert _actions(db_session, CONFIRMATION_FAILED_ACTION) == [CONFIRMATION_FAILED_ACTION]  # not duplicated


def test_a_missing_pdf_is_logged_as_an_error(
    db_session, request_context, test_workspace, config, mailer, pdf_dir, caplog,
):
    for path in pdf_dir.iterdir():
        path.unlink()
    _customer(db_session, test_workspace)
    _checkout_event(db_session, request_context)

    with caplog.at_level("WARNING", logger="portfyl.billing.notices"):
        _apply(db_session, test_workspace, config)

    assert any(r.levelname == "ERROR" and "outcome=pdf_missing" in r.message for r in caplog.records)


def test_the_real_terms_pdfs_exist_for_the_current_version():
    """A ``LEGAL_TERMS_VERSION`` bump without ``python scripts/export_legal_pdf.py``
    would silently stop every new customer's confirmation e-mail."""
    for lang in ("cs", "en"):
        path = billing_notices.LEGAL_DOCS_DIR / billing_notices.terms_pdf_filename(LEGAL_TERMS_VERSION, lang)
        assert path.is_file(), f"{path.name} is missing: run scripts/export_legal_pdf.py and commit the PDFs"
        data = path.read_bytes()
        assert data and data.startswith(b"%PDF")


def test_contract_confirmation_params_refuse_a_missing_consent():
    with pytest.raises(ValueError):
        billing_notices.contract_confirmation_params(
            email="jana@example.com", plan="pro", price_cents=999, currency="eur",
            lang="en", confirmed_at=datetime(2026, 12, 7, 9, 15, tzinfo=timezone.utc), checkout=None,
        )


# ---------------------------------------------------------------------------
# Transports
# ---------------------------------------------------------------------------


class _Mail:
    subject, html, text = "S", "<p>H</p>", "T"


def _brevo(handler):
    settings = MailerSettings(api_key="xkeysib-secret", sender_email="noreply@mail.portfyl.com",
                              sender_name="Portfyl", reply_to="support@portfyl.com",
                              app_url="https://app.portfyl.com", console=False)
    return BrevoTransport(settings, client=httpx.Client(transport=httpx.MockTransport(handler)))


def test_brevo_payload_contains_base64_attachment():
    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        return httpx.Response(201, json={"messageId": "<m1>"})

    transport = _brevo(handler)
    transport.send(to="a@example.com", email=_Mail, tag="t")
    transport.send(to="a@example.com", email=_Mail, tag="t",
                   attachments=[("terms.pdf", b"%PDF-1.4 data", "application/pdf")])

    assert "attachment" not in seen[0]  # callers without attachments are unchanged
    assert seen[1]["attachment"] == [
        {"name": "terms.pdf", "content": base64.b64encode(b"%PDF-1.4 data").decode("ascii")}
    ]


def test_console_transport_prints_only_the_attachment_names():
    out = io.StringIO()
    ConsoleTransport(out=out).send(
        to="a@example.com", email=_Mail, tag="t",
        attachments=[("terms.pdf", b"%PDF-secret-bytes", "application/pdf")],
    )
    assert "terms.pdf" in out.getvalue()
    assert "secret-bytes" not in out.getvalue()


# ---------------------------------------------------------------------------
# The Free-plan fallback notice
# ---------------------------------------------------------------------------


def _past_due_workspace(db, request_context, workspace, config, *, grace_days_ago=1):
    """A subscription that turned past_due long enough ago for the 14 days to be over."""
    _customer(db, workspace, lang="en")
    _checkout_event(db, request_context)
    failed_at = NOW - timedelta(days=14 + grace_days_ago)
    _apply(db, workspace, config, status="past_due", now=failed_at)


def test_downgrade_to_free_sends_once(db_session, request_context, test_workspace, config, mailer):
    _past_due_workspace(db_session, request_context, test_workspace, config)

    first = billing_notices.notify_downgraded_to_free(
        db_session, test_workspace.id, mailer=mailer, now=NOW, app_url=APP_URL,
    )
    second = billing_notices.notify_downgraded_to_free(
        db_session, test_workspace.id, mailer=mailer, now=NOW + timedelta(days=1), app_url=APP_URL,
    )

    assert first is True and second is False
    (message,) = mailer.transport.sent
    assert message.tag == "subscription_downgraded"
    assert message.to == "owner@example.com"
    assert "Free" in message.text and "Investor" in message.text
    assert f"{APP_URL}/pricing" in message.html
    assert _actions(db_session, billing_notices.DOWNGRADE_NOTICE_ACTION) == [billing_notices.DOWNGRADE_NOTICE_ACTION]


def test_downgrade_notice_waits_for_the_end_of_the_grace_period(
    db_session, request_context, test_workspace, config, mailer,
):
    _customer(db_session, test_workspace, lang="en")
    _checkout_event(db_session, request_context)
    _apply(db_session, test_workspace, config, status="past_due", now=NOW - timedelta(days=3))

    assert billing_notices.notify_downgraded_to_free(
        db_session, test_workspace.id, mailer=mailer, now=NOW, app_url=APP_URL,
    ) is False
    assert mailer.transport.sent == []


def test_no_downgrade_notice_for_a_healthy_subscription(
    db_session, request_context, test_workspace, config, mailer, pdf_dir,
):
    _customer(db_session, test_workspace, lang="en")
    _checkout_event(db_session, request_context)
    _apply(db_session, test_workspace, config)
    mailer.transport.sent.clear()

    assert billing_notices.notify_downgraded_to_free(
        db_session, test_workspace.id, mailer=mailer, now=NOW + timedelta(days=60), app_url=APP_URL,
    ) is False
    assert mailer.transport.sent == []


def test_a_failed_downgrade_send_is_retried_later(db_session, request_context, test_workspace, config, mailer):
    _past_due_workspace(db_session, request_context, test_workspace, config)
    transport = mailer.transport
    transport.available = lambda: False

    assert billing_notices.notify_downgraded_to_free(
        db_session, test_workspace.id, mailer=mailer, now=NOW, app_url=APP_URL,
    ) is False
    assert _actions(db_session, billing_notices.DOWNGRADE_NOTICE_ACTION) == []

    transport.available = lambda: True
    assert billing_notices.notify_downgraded_to_free(
        db_session, test_workspace.id, mailer=mailer, now=NOW, app_url=APP_URL,
    ) is True


def test_the_daily_reconcile_sends_the_downgrade_notice_once(
    db_session, request_context, test_workspace, config, mailer, monkeypatch,
):
    import asyncio

    import billing_sync
    from tests.test_billing import FakeStripe

    _past_due_workspace(db_session, request_context, test_workspace, config)
    # The pass runs on the real clock, and the notice is only sent for a grace
    # period that ended recently (DOWNGRADE_NOTICE_WINDOW).
    subscription = db_session.scalar(select(Subscription))
    subscription.grace_ends_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db_session.commit()
    stripe = FakeStripe({"sub_1": _remote(status="past_due", workspace_public_id=test_workspace.public_id)})
    for key, value in ENV.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(billing_sync, "make_stripe_client", lambda _config: stripe)
    monkeypatch.setattr(billing_sync, "_run_referral_maintenance", lambda db, client: None)

    asyncio.run(billing_sync.billing_reconcile_pass(db_session))
    asyncio.run(billing_sync.billing_reconcile_pass(db_session))

    tags = [m.tag for m in mailer.transport.sent]
    assert tags.count("subscription_downgraded") == 1
