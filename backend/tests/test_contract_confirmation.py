"""A4: the contract confirmation e-mail (Directive 2011/83/EU art. 8(7), Terms 5.6).

The message must be handed to the mail transport BEFORE the paid subscription
becomes active, once per Stripe subscription, whichever path projects it
(webhook, checkout confirmation, reconcile), and a failing transport must not
lock a paying customer out. Stripe and the transport are faked.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import select

import billing_notices
import billing_sync
import routers.billing as billing_router
from billing_config import CHECKOUT_CONSENT_VERSION, BillingConfig
from billing_notices import (
    CONFIRMATION_FAILED_ACTION,
    CONFIRMATION_SENT_ACTION,
    retry_failed_contract_confirmations,
)
from billing_sync import apply_subscription
from edition import Edition
from emails import notify
from emails.catalog import LANGUAGES
from entitlements import resolve_entitlements
from legal_acceptance import LEGAL_TERMS_VERSION
from models import AuditLog, BillingCustomer, Subscription
from plans import PlanTier
from tests.test_billing import ENV, NOW, FakeStripe, _remote, webhook  # noqa: F401 - fixture by name


@pytest.fixture
def config() -> BillingConfig:
    return BillingConfig.from_env(ENV)


class Transport:
    """Records each message together with what the database said at that moment."""

    def __init__(self, db=None, workspace_id=None, ok=True):
        self.db, self.workspace_id, self.ok = db, workspace_id, ok
        self.sent = []

    def available(self):
        return True

    def send(self, *, to, email, tag, headers=None, attachments=()):
        if not self.ok:
            raise RuntimeError("brevo down")
        seen = plan = None
        if self.db is not None:
            row = self.db.scalar(select(Subscription))
            seen = None if row is None else row.status
            plan = resolve_entitlements(
                self.db, edition=Edition.CLOUD, workspace_id=self.workspace_id, env=ENV,
            ).plan
        self.sent.append(SimpleNamespace(
            to=to, subject=email.subject, text=email.text, html=email.html, tag=tag,
            subscription_status=seen, plan_at_send=plan,
        ))
        return "msg_1"


@pytest.fixture(autouse=True)
def terms_pdfs(tmp_path, monkeypatch):
    """The confirmation attaches the Terms PDF; these tests do not need the real files."""
    (tmp_path / f"portfyl-podminky-{LEGAL_TERMS_VERSION}-cs.pdf").write_bytes(b"%PDF-1.4 cs")
    (tmp_path / f"portfyl-terms-{LEGAL_TERMS_VERSION}-en.pdf").write_bytes(b"%PDF-1.4 en")
    monkeypatch.setattr(billing_notices, "LEGAL_DOCS_DIR", tmp_path)


@pytest.fixture
def mailer(db_session, test_workspace):
    transport = Transport(db_session, test_workspace.id)
    mailer = SimpleNamespace(transport=transport)
    notify.set_default_mailer(mailer)
    yield mailer
    notify.set_default_mailer(None)


def _customer(db, workspace, *, lang="cs", email="owner@example.com"):
    db.add(BillingCustomer(
        workspace_id=workspace.id, stripe_customer_id="cus_1", notice_email=email, notice_lang=lang,
    ))
    db.flush()


def _checkout_event(db, request_context, *, consent=True, version=CHECKOUT_CONSENT_VERSION):
    """The audit event the checkout endpoint writes; it names the ordering user."""
    from audit import record_audit_event

    row = record_audit_event(
        db,
        actor_user_id=request_context.user.id,
        workspace_id=request_context.workspace.id,
        action="billing.checkout.created",
        target_type="workspace",
        target_id=str(request_context.workspace.public_id),
        metadata={"plan": "investor", "immediate_start_consent": consent, "consent_version": version},
    )
    row.created_at = datetime(2026, 10, 28, 11, 59, tzinfo=timezone.utc)
    db.flush()
    return row


def _apply(db, workspace, config, *, status="active", **extra):
    row = apply_subscription(
        db, workspace_id=workspace.id,
        remote=_remote(status=status, workspace_public_id=workspace.public_id, **extra),
        config=config, now=NOW,
    )
    db.commit()
    return row


def _actions(db, *names):
    return [row.action for row in db.scalars(select(AuditLog).order_by(AuditLog.created_at, AuditLog.id)).all()
            if row.action in names]


# ---------------------------------------------------------------------------
# Order: e-mail first, paid access second
# ---------------------------------------------------------------------------


def test_the_confirmation_is_sent_before_the_paid_subscription_exists(
    db_session, request_context, test_workspace, config, mailer,
):
    _customer(db_session, test_workspace)
    _checkout_event(db_session, request_context)

    _apply(db_session, test_workspace, config)

    (message,) = mailer.transport.sent
    assert message.tag == "subscription_confirmed" and message.to == "owner@example.com"
    # At send time the paid row did not exist yet (nothing entitled)...
    assert message.subscription_status is None
    assert message.plan_at_send is PlanTier.FREE  # no paid entitlement was visible yet
    # ...and only after the call (the caller's commit) it is active.
    assert db_session.scalar(select(Subscription)).status == "active"
    assert resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=test_workspace.id).plan is PlanTier.INVESTOR
    assert _actions(db_session, CONFIRMATION_SENT_ACTION) == [CONFIRMATION_SENT_ACTION]


def test_a_payment_that_completes_an_incomplete_subscription_sends_before_it_turns_active(
    db_session, request_context, test_workspace, config, mailer,
):
    _customer(db_session, test_workspace)
    _checkout_event(db_session, request_context)

    _apply(db_session, test_workspace, config, status="incomplete")
    assert mailer.transport.sent == []  # not paid yet: nothing is entitled, nothing is confirmed

    _apply(db_session, test_workspace, config, status="active")
    (message,) = mailer.transport.sent
    assert message.subscription_status == "incomplete"  # still not entitled when the e-mail left
    assert db_session.scalar(select(Subscription)).status == "active"


def test_replays_renewals_and_status_changes_do_not_send_it_again(
    db_session, request_context, test_workspace, config, mailer,
):
    _customer(db_session, test_workspace)
    _checkout_event(db_session, request_context)
    _apply(db_session, test_workspace, config)

    _apply(db_session, test_workspace, config)                              # webhook replay
    _apply(db_session, test_workspace, config, price="price_pro")           # plan change
    _apply(db_session, test_workspace, config, status="past_due", price="price_pro")
    _apply(db_session, test_workspace, config, status="active", price="price_pro")  # paid again

    assert len(mailer.transport.sent) == 1


def test_a_failing_transport_does_not_hold_activation_back_and_is_retried_once(
    db_session, request_context, test_workspace, config, mailer,
):
    _customer(db_session, test_workspace)
    _checkout_event(db_session, request_context)
    mailer.transport.ok = False

    _apply(db_session, test_workspace, config)

    # The customer has paid: access is on even though the mail could not be handed over.
    assert resolve_entitlements(db_session, edition=Edition.CLOUD, workspace_id=test_workspace.id).plan is PlanTier.INVESTOR
    assert _actions(db_session, CONFIRMATION_FAILED_ACTION, CONFIRMATION_SENT_ACTION) == [CONFIRMATION_FAILED_ACTION]

    # The daily reconcile tries again; while the provider is down it adds nothing.
    assert retry_failed_contract_confirmations(db_session, test_workspace.id, app_url="https://portfyl.example") is False
    assert _actions(db_session, CONFIRMATION_FAILED_ACTION) == [CONFIRMATION_FAILED_ACTION]

    mailer.transport.ok = True
    assert retry_failed_contract_confirmations(db_session, test_workspace.id, app_url="https://portfyl.example") is True
    assert retry_failed_contract_confirmations(db_session, test_workspace.id, app_url="https://portfyl.example") is False
    assert len(mailer.transport.sent) == 1
    assert _actions(db_session, CONFIRMATION_SENT_ACTION) == [CONFIRMATION_SENT_ACTION]


def test_no_recipient_is_logged_and_does_not_block_activation(
    db_session, request_context, test_workspace, config, mailer,
):
    db_session.add(BillingCustomer(workspace_id=test_workspace.id, stripe_customer_id="cus_1"))
    db_session.flush()
    _checkout_event(db_session, request_context)

    _apply(db_session, test_workspace, config)

    assert mailer.transport.sent == []
    assert db_session.scalar(select(Subscription)).status == "active"
    assert _actions(db_session, CONFIRMATION_FAILED_ACTION) == [CONFIRMATION_FAILED_ACTION]


def test_a_subscription_without_a_checkout_record_still_activates(
    db_session, request_context, test_workspace, config, mailer,
):
    """Created outside Portfyl's checkout: no consent is on record, so the message
    is held instead of going out with a dash; the failure is recorded against the
    workspace owner so it is traceable and retried."""
    _customer(db_session, test_workspace, lang="en")

    _apply(db_session, test_workspace, config)

    assert mailer.transport.sent == []
    assert db_session.scalar(select(Subscription)).status == "active"
    assert _actions(db_session, CONFIRMATION_SENT_ACTION, CONFIRMATION_FAILED_ACTION) == [CONFIRMATION_FAILED_ACTION]
    assert db_session.scalar(select(Subscription)).status == "active"


# ---------------------------------------------------------------------------
# The paths that project a subscription
# ---------------------------------------------------------------------------


def test_the_webhook_confirms_once_and_a_second_event_does_not_repeat_it(
    db_session, request_context, test_workspace, webhook, mailer,  # noqa: F811
):
    _customer(db_session, test_workspace, lang="de")
    _checkout_event(db_session, request_context)
    db_session.commit()
    webhook.stripe.subscriptions["sub_1"] = _remote(workspace_public_id=test_workspace.public_id)

    first = webhook.send({"id": "evt_a", "type": "customer.subscription.created", "livemode": False,
                          "data": {"object": {"id": "sub_1"}}})
    second = webhook.send({"id": "evt_b", "type": "invoice.paid", "livemode": False,
                           "data": {"object": {"subscription": "sub_1"}}})

    assert first.status_code == 200 and second.status_code == 200
    (message,) = mailer.transport.sent
    assert message.subscription_status is None
    assert message.subject.startswith("Portfyl Investor")
    assert "https://portfyl.example/pricing" in message.html
    assert "https://portfyl.example/terms?lang=en" in message.html  # German users get the English Terms (17.3)


def test_the_daily_reconcile_does_not_resend_but_retries_a_failed_one(
    db_session, request_context, test_workspace, config, mailer, monkeypatch,
):
    _customer(db_session, test_workspace)
    _checkout_event(db_session, request_context)
    mailer.transport.ok = False
    _apply(db_session, test_workspace, config)
    mailer.transport.ok = True

    stripe = FakeStripe({"sub_1": _remote(workspace_public_id=test_workspace.public_id)})
    for key, value in ENV.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setattr(billing_sync, "make_stripe_client", lambda _config: stripe)
    monkeypatch.setattr(billing_sync, "_run_referral_maintenance", lambda db, client: None)

    asyncio.run(billing_sync.billing_reconcile_pass(db_session))
    assert len(mailer.transport.sent) == 1  # the retry of the failed one

    asyncio.run(billing_sync.billing_reconcile_pass(db_session))
    assert len(mailer.transport.sent) == 1  # nothing more


# ---------------------------------------------------------------------------
# Content
# ---------------------------------------------------------------------------


def _params(lang: str) -> dict:
    checkout = billing_notices.CheckoutRecord(
        actor_user_id=None, at=datetime(2026, 12, 7, 9, 14, tzinfo=timezone.utc),
        consent_given=True, consent_version="2026-12-07",
    )
    return billing_notices.contract_confirmation_params(
        email="jana@example.com", plan=PlanTier.INVESTOR, price_cents=599, currency="eur",
        lang=lang, confirmed_at=datetime(2026, 12, 7, 9, 15, tzinfo=timezone.utc), checkout=checkout,
    )


def _render(lang: str):
    from emails.catalog import EmailKind
    from emails.render import render

    return render(
        EmailKind.SUBSCRIPTION_CONFIRMED, lang, params=_params(lang),
        action_url="https://portfyl.example/pricing", link_url="https://portfyl.example/terms?lang=en",
    )


def test_the_czech_confirmation_has_every_required_part():
    text = _render("cs").text
    for part in (
        "Investor",
        "5,99 EUR",                         # price per month, VAT included, Czech decimal comma
        "včetně DPH",
        "automaticky obnovuje každý měsíc",
        "Zrušit předplatné",                # how to cancel
        "Minimální doba",
        "Zde odstoupit od smlouvy",         # the withdrawal button, UI label
        "Vaše předplatné",                  # the card it sits in
        "Tarify",                           # the page
        "celou zaplacenou částku",           # full refund on withdrawal
        "Vzorový formulář pro odstoupení od smlouvy",
        "Jakub Zoubek",
        "7. prosince 2026, 10:14 CET",      # the immediate-start request, Prague time
        "2026-12-07",                       # wording version of the request
        LEGAL_TERMS_VERSION,
        "Doklad o platbě vám zvlášť pošle",
        "Link",
        "https://portfyl.example/pricing",
        "https://portfyl.example/terms?lang=en",
    ):
        assert part in text, part


def test_the_english_confirmation_has_every_required_part():
    text = _render("en").text
    for part in (
        "Investor",
        "5.99 EUR",
        "VAT included",
        "renews automatically every month",
        "Cancel subscription",
        "Minimum term",
        "Withdraw from the contract here",
        "Your subscription",
        "Plans page",
        "full amount you paid",
        "Model withdrawal form",
        "Jakub Zoubek",
        "7 December 2026, 10:14 CET",
        "wording version 2026-12-07",
        LEGAL_TERMS_VERSION,
        "payment receipt comes separately",
        "Link (Stripe)",
    ):
        assert part in text, part


@pytest.mark.parametrize("lang", LANGUAGES)
def test_every_language_has_the_withdrawal_form_and_the_button_label_of_the_app(lang):
    mail = _render(lang)
    assert "support@portfyl.com" in mail.text and "Jakub Zoubek" in mail.text
    assert "2026-11-24" in mail.text or LEGAL_TERMS_VERSION in mail.text
    assert mail.text.count("……………") >= 4  # the model form's blanks
    assert "{" not in mail.html and "**" not in mail.text


def test_without_a_consent_on_record_there_are_no_params_to_render():
    with pytest.raises(ValueError):
        billing_notices.contract_confirmation_params(
            email="jana@example.com", plan="pro", price_cents=999, currency="eur",
            lang="en", confirmed_at=datetime(2026, 12, 7, 9, 15, tzinfo=timezone.utc), checkout=None,
        )


def test_the_price_comes_from_the_stripe_price_when_it_carries_one():
    remote = _remote(status="active")
    remote["items"]["data"][0]["price"].update({"unit_amount": 499, "currency": "czk"})
    assert billing_notices._list_price(remote, PlanTier.INVESTOR) == (499, "czk")
    assert billing_notices._list_price(_remote(), PlanTier.INVESTOR) == (599, "eur")
    assert billing_notices._list_price(None, PlanTier.PRO) == (999, "eur")
