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
    cli.revoke(email)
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
