"""Operator CLI for private-beta invitations: expiry handling on (re-)invite."""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

import manage_beta
from models import BetaInvite


@pytest.fixture
def cli(db_session, monkeypatch):
    """Point the CLI's SessionLocal at the in-memory test session."""

    @contextmanager
    def _session():
        yield db_session

    monkeypatch.setattr(manage_beta, "SessionLocal", _session)
    return manage_beta


def _row(db_session, email: str) -> BetaInvite:
    return db_session.scalar(select(BetaInvite).where(BetaInvite.email == email))


def test_invite_without_expiry_leaves_expires_at_empty(cli, db_session):
    cli.invite("new@example.com", None)

    row = _row(db_session, "new@example.com")
    assert row.status == "invited"
    assert row.expires_at is None


def test_invite_with_days_sets_expiry(cli, db_session):
    cli.invite("new@example.com", 30)

    row = _row(db_session, "new@example.com")
    expires = row.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    assert expires > datetime.now(timezone.utc) + timedelta(days=29)


def test_reinvite_expired_invite_without_expiry_clears_expiry(cli, db_session):
    cli.invite("tester@example.com", 30)
    row = _row(db_session, "tester@example.com")
    row.expires_at = datetime.now(timezone.utc) - timedelta(days=1)
    db_session.commit()

    cli.invite("tester@example.com", None)

    row = _row(db_session, "tester@example.com")
    assert row.status == "invited"
    assert row.expires_at is None


def test_reinvite_accepted_tester_stays_accepted(cli, db_session):
    accepted_at = datetime.now(timezone.utc) - timedelta(days=5)
    db_session.add(
        BetaInvite(email="tester@example.com", status="accepted", accepted_at=accepted_at)
    )
    db_session.commit()

    cli.invite("tester@example.com", None)

    row = _row(db_session, "tester@example.com")
    assert row.status == "accepted"
    assert row.accepted_at is not None


def test_reinvite_clears_revocation(cli, db_session):
    db_session.add(
        BetaInvite(
            email="tester@example.com",
            status="revoked",
            revoked_at=datetime.now(timezone.utc),
        )
    )
    db_session.commit()

    cli.invite("tester@example.com", None)

    row = _row(db_session, "tester@example.com")
    assert row.status == "invited"
    assert row.revoked_at is None
    assert row.expires_at is None


def test_cli_rejects_no_expiry_with_expires_days(monkeypatch):
    monkeypatch.setattr(
        "sys.argv",
        ["manage_beta.py", "invite", "a@example.com", "--no-expiry", "--expires-days", "5"],
    )
    with pytest.raises(SystemExit):
        manage_beta.main()


def test_cli_no_expiry_flag_passes_none(monkeypatch):
    calls = []
    monkeypatch.setattr(manage_beta, "invite", lambda email, days: calls.append((email, days)))
    monkeypatch.setattr(
        "sys.argv", ["manage_beta.py", "invite", "A@Example.com", "--no-expiry"]
    )

    manage_beta.main()

    assert calls == [("a@example.com", None)]


# --- export for an account that cannot sign in (terms 8.6 / 15.2) -------------


def test_export_writes_json_and_csv_for_a_revoked_account(
    cli, db_session, request_context, tmp_path, monkeypatch
):
    import json
    import zipfile

    from models import AuditLog
    from tests.test_account_export import _seed_export_rows

    _seed_export_rows(db_session, request_context)
    email = request_context.user.email
    db_session.add(BetaInvite(email=email, status="accepted"))
    db_session.commit()
    monkeypatch.setattr(
        manage_beta,
        "FirebaseIdentityVerifier",
        lambda: type("NoFirebase", (), {"revoke_refresh_tokens": lambda self, uid: None})(),
    )
    cli.revoke(email, notify=False)
    assert request_context.user.disabled_at is not None

    written = cli.export_account(email, tmp_path)

    assert {path.suffix for path in written} == {".json", ".zip"}
    [json_path] = [path for path in written if path.suffix == ".json"]
    [zip_path] = [path for path in written if path.suffix == ".zip"]
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    assert payload["account"]["email"] == email
    assert payload["transactions"][0]["ticker"] == "MSFT"
    assert "TOP-SECRET" not in json_path.read_text(encoding="utf-8")
    assert "portfolios.csv" in zipfile.ZipFile(zip_path).namelist()
    audit = db_session.scalar(
        select(AuditLog).where(AuditLog.action == "account.data.exported")
    )
    assert audit.event_metadata["via"] == "operator"
    # Exporting changes nothing about the block.
    assert request_context.user.disabled_at is not None


def test_export_for_an_unknown_account_stops_without_writing(cli, tmp_path):
    with pytest.raises(SystemExit):
        cli.export_account("nobody@example.com", tmp_path)

    assert list(tmp_path.iterdir()) == []


# --- DSA art. 17 statement of reasons on a block (terms 10.3, 15.2) ------------


class _Transport:
    def __init__(self, ok=True):
        self.ok, self.sent = ok, []

    def available(self):
        return True

    def send(self, *, to, email, tag):
        if not self.ok:
            raise RuntimeError("brevo down")
        self.sent.append((to, email, tag))
        return "msg_1"


@pytest.fixture
def mailer():
    from types import SimpleNamespace

    from emails import notify

    transport = _Transport()
    notify.set_default_mailer(SimpleNamespace(transport=transport))
    yield transport
    notify.set_default_mailer(None)


@pytest.fixture
def blockable(cli, db_session, test_user, monkeypatch):
    db_session.add(BetaInvite(email=test_user.email, status="accepted"))
    db_session.commit()
    monkeypatch.setattr(
        manage_beta,
        "FirebaseIdentityVerifier",
        lambda: type("NoFirebase", (), {"revoke_refresh_tokens": lambda self, uid: None})(),
    )
    return test_user


def _audit_actions(db_session):
    from models import AuditLog

    return sorted(row.action for row in db_session.scalars(select(AuditLog)).all())


def test_revoke_blocks_and_e_mails_the_statement_of_reasons(cli, db_session, blockable, mailer, capsys):
    cli.revoke(blockable.email, reason="Automated scraping of market data on 3 and 4 December.", lang="cs")

    assert blockable.disabled_at is not None
    (to, email, tag), = mailer.sent
    assert to == blockable.email and tag == "account_restricted"
    assert "Automated scraping of market data" in email.text
    assert "support@portfyl.com" in email.text
    assert "omezen" in email.subject  # Czech
    assert "čl. 15.2" in email.text  # the ground, and below it how to contest
    assert _audit_actions(db_session) == ["account.restricted", "account.restriction_notice.sent"]
    assert "sent the statement of reasons" in capsys.readouterr().out


def test_revoke_of_an_account_refuses_without_a_reason_and_changes_nothing(cli, db_session, blockable, mailer):
    with pytest.raises(SystemExit, match="statement of reasons"):
        cli.revoke(blockable.email)

    assert blockable.disabled_at is None
    assert _row(db_session, blockable.email).status == "accepted"
    assert mailer.sent == [] and _audit_actions(db_session) == []


def test_no_notice_blocks_without_e_mail_and_audits_that_none_was_sent(cli, db_session, blockable, mailer):
    cli.revoke(blockable.email, notify=False)

    assert blockable.disabled_at is not None
    assert mailer.sent == []
    assert _audit_actions(db_session) == ["account.restricted"]


def test_a_failing_mailer_leaves_the_block_in_place_and_says_so(cli, db_session, blockable, mailer, capsys):
    mailer.ok = False

    cli.revoke(blockable.email, reason="Account sharing between several persons.", lang="en")

    assert blockable.disabled_at is not None
    assert _audit_actions(db_session) == ["account.restricted", "account.restriction_notice.failed"]
    assert "was NOT sent" in capsys.readouterr().out


def test_revoking_an_invite_nobody_accepted_needs_no_reason(cli, db_session, mailer):
    db_session.add(BetaInvite(email="never@example.com", status="invited"))
    db_session.commit()

    cli.revoke("never@example.com")

    assert _row(db_session, "never@example.com").status == "revoked"
    assert mailer.sent == []


def test_cli_passes_reason_lang_and_no_notice(monkeypatch):
    calls = []
    monkeypatch.setattr(
        manage_beta, "revoke", lambda email, **kwargs: calls.append((email, kwargs))
    )
    monkeypatch.setattr(
        "sys.argv",
        ["manage_beta.py", "revoke", "A@Example.com", "--reason", "Scraping", "--lang", "cs"],
    )
    manage_beta.main()
    monkeypatch.setattr("sys.argv", ["manage_beta.py", "revoke", "b@example.com", "--no-notice"])
    manage_beta.main()

    assert calls == [
        ("a@example.com", {"reason": "Scraping", "lang": "cs", "notify": True}),
        ("b@example.com", {"reason": None, "lang": "en", "notify": False}),
    ]


@pytest.mark.parametrize("lang", ["cs", "en", "de", "fr", "es", "it", "pt", "pl", "nl"])
def test_the_statement_of_reasons_carries_the_reason_in_every_language(lang):
    from emails.catalog import EmailKind
    from emails.render import render

    mail = render(
        EmailKind.ACCOUNT_RESTRICTED, lang,
        params={"email": "a@example.com", "date": "7 December 2026", "reason": "REASON-TEXT-42"},
    )
    assert "REASON-TEXT-42" in mail.text and "a@example.com" in mail.text
    assert "7 December 2026" in mail.text and "support@portfyl.com" in mail.text


# --- Terms 15.2: a block without a material breach owes the paid time back ----


def _live_subscription(db_session, workspace, status="active"):
    from models import Subscription

    db_session.add(Subscription(
        workspace_id=workspace.id,
        stripe_subscription_id="sub_blocked",
        stripe_customer_id="cus_blocked",
        stripe_price_id="price_pro",
        plan="pro",
        status=status,
    ))
    db_session.commit()


def test_blocking_a_paying_workspace_warns_the_operator(
    cli, db_session, blockable, test_workspace, test_membership, mailer, capsys
):
    _live_subscription(db_session, test_workspace)

    cli.revoke(blockable.email, reason="Account sharing between several persons.", lang="en")

    out = capsys.readouterr().out
    assert "live paid subscription" in out
    assert str(test_workspace.public_id) in out
    assert "Terms 15.2" in out
    # Nothing is cancelled or refunded automatically.
    from models import Subscription

    assert db_session.scalar(select(Subscription)).status == "active"


def test_blocking_a_free_workspace_prints_no_billing_warning(
    cli, db_session, blockable, test_workspace, test_membership, mailer, capsys
):
    cli.revoke(blockable.email, reason="Account sharing between several persons.", lang="en")

    assert "live paid subscription" not in capsys.readouterr().out


def test_an_ended_subscription_is_no_reason_to_warn(
    cli, db_session, blockable, test_workspace, test_membership, mailer, capsys
):
    from models import Subscription

    _live_subscription(db_session, test_workspace, status="canceled")
    db_session.scalar(select(Subscription)).ended_at = datetime.now(timezone.utc)
    db_session.commit()

    cli.revoke(blockable.email, notify=False)

    assert "live paid subscription" not in capsys.readouterr().out
