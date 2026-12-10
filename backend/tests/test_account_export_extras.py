"""Account export v11: account, billing and sessions blocks, plus the CSV archive."""

from __future__ import annotations

import csv
import io
import json
import zipfile
from datetime import date, datetime, timezone
from uuid import UUID

import pytest

from models import AuditLog, AuthSession, Portfolio, Subscription, Transaction, Watchlist, WatchlistItem
from routers.account import export_workspace_data
from workspace_export import EXPORT_SCHEMA_VERSION, build_workspace_export
from workspace_export_csv import build_csv_archive

EXPORTED_AT = datetime(2026, 12, 6, 9, 0, tzinfo=timezone.utc)


def test_schema_version_is_eleven():
    assert EXPORT_SCHEMA_VERSION == 11


def test_export_has_the_account_block(db_session, request_context):
    payload = build_workspace_export(db_session, request_context, exported_at=EXPORTED_AT)

    account = payload["account"]
    assert account["email"] == request_context.user.email
    assert set(account) == {"email", "display_name", "email_verified_at", "created_at"}


def test_export_has_this_workspaces_subscriptions(db_session, request_context):
    db_session.add(Subscription(
        workspace_id=request_context.workspace.id,
        stripe_subscription_id="sub_mine",
        stripe_customer_id="cus_mine",
        stripe_price_id="price_1",
        plan="pro",
        status="active",
        current_period_end=datetime(2027, 1, 1, tzinfo=timezone.utc),
        cancel_at_period_end=True,
    ))
    db_session.flush()

    payload = build_workspace_export(db_session, request_context, exported_at=EXPORTED_AT)

    [subscription] = payload["billing"]["subscriptions"]
    assert subscription["plan"] == "pro"
    assert subscription["status"] == "active"
    assert subscription["cancel_at_period_end"] is True
    assert subscription["stripe_subscription_id"] == "sub_mine"
    assert "stripe_price_id" not in subscription  # internal catalogue id
    assert subscription["current_period_end"].startswith("2027-01-01")


def test_export_billing_is_empty_without_a_subscription(db_session, request_context):
    payload = build_workspace_export(db_session, request_context, exported_at=EXPORTED_AT)

    assert payload["billing"] == {"subscriptions": []}


def test_export_lists_the_users_sessions_without_tokens_or_ids(db_session, request_context):
    db_session.add(AuthSession(
        user_id=request_context.user.id,
        token_digest="a" * 64,
        csrf_digest="b" * 64,
        expires_at=datetime(2027, 1, 1, tzinfo=timezone.utc),
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
        country="CZ",
    ))
    db_session.flush()

    payload = build_workspace_export(db_session, request_context, exported_at=EXPORTED_AT)

    [session] = [row for row in payload["sessions"] if row["country"] == "CZ"]
    assert session["browser"] and session["os"]
    assert set(session) == {"browser", "os", "country", "created_at", "last_seen_at", "expires_at", "revoked_at"}
    encoded = json.dumps(payload)
    assert "a" * 64 not in encoded and "b" * 64 not in encoded
    assert "Mozilla" not in encoded  # only the parsed family, never the raw user agent


def _seed(db, context):
    portfolio = Portfolio(
        public_id=UUID("10000000-0000-4000-8000-000000000001"),
        workspace_id=context.workspace.id, name="Retirement", color="#22c55e", is_default=True,
    )
    watchlist = Watchlist(
        public_id=UUID("20000000-0000-4000-8000-000000000001"),
        workspace_id=context.workspace.id, name="Quality", color="#38bdf8",
    )
    db.add_all([portfolio, watchlist])
    db.flush()
    db.add(Transaction(
        workspace_id=context.workspace.id, portfolio_id=portfolio.id, ticker="MSFT", name="Microsoft",
        type="buy", shares=2, price=400, amount=800, currency="USD", date=date(2026, 1, 2),
        notes="=HYPERLINK(\"http://evil\")",
    ))
    db.add(WatchlistItem(
        workspace_id=context.workspace.id, watchlist_id=watchlist.id, ticker="NVDA", note="+cmd",
    ))
    db.flush()


def _archive(db, context):
    payload = build_workspace_export(db, context, exported_at=EXPORTED_AT)
    return zipfile.ZipFile(io.BytesIO(build_csv_archive(payload))), payload


def _rows(archive, name):
    return list(csv.DictReader(io.StringIO(archive.read(name).decode("utf-8-sig"))))


def test_csv_archive_has_one_file_per_table_and_a_readme(db_session, request_context):
    _seed(db_session, request_context)

    archive, _payload = _archive(db_session, request_context)

    names = set(archive.namelist())
    assert {"transactions.csv", "portfolios.csv", "watchlists.csv", "watchlist_items.csv", "README.txt"} <= names
    rows = _rows(archive, "transactions.csv")
    assert rows[0]["ticker"] == "MSFT"
    assert float(rows[0]["shares"]) == 2
    assert rows[0]["date"] == "2026-01-02"
    assert "items" not in _rows(archive, "watchlists.csv")[0]
    assert _rows(archive, "watchlist_items.csv")[0]["ticker"] == "NVDA"


def test_csv_cells_that_start_like_a_formula_are_neutralised(db_session, request_context):
    _seed(db_session, request_context)

    archive, _payload = _archive(db_session, request_context)

    assert _rows(archive, "transactions.csv")[0]["notes"].startswith("'=")
    assert _rows(archive, "watchlist_items.csv")[0]["note"].startswith("'+")


def test_csv_does_not_neutralise_negative_numbers():
    payload = {"transactions": [{"ticker": "X", "amount": -5.5, "notes": None}]}

    archive = zipfile.ZipFile(io.BytesIO(build_csv_archive(payload)))

    assert _rows(archive, "transactions.csv")[0]["amount"] == "-5.5"
    assert _rows(archive, "transactions.csv")[0]["notes"] == ""


def test_csv_includes_the_single_object_blocks_as_one_row(db_session, request_context):
    archive, _payload = _archive(db_session, request_context)

    rows = _rows(archive, "account.csv")
    assert rows and rows[0]["email"] == request_context.user.email


def test_endpoint_returns_a_zip_for_format_csv(db_session, request_context):
    _seed(db_session, request_context)

    response = export_workspace_data(db_session, request_context, format="csv")

    assert response.media_type == "application/zip"
    assert response.headers["content-disposition"].endswith('.zip"')
    assert zipfile.ZipFile(io.BytesIO(response.body)).testzip() is None
    row = db_session.query(AuditLog).filter(AuditLog.action == "account.data.exported").one()
    assert row.event_metadata == {"schema_version": EXPORT_SCHEMA_VERSION, "format": "csv"}


def test_endpoint_defaults_to_json(db_session, request_context):
    response = export_workspace_data(db_session, request_context, format="json")

    assert response.media_type == "application/json"
    assert json.loads(response.body)["schema_version"] == EXPORT_SCHEMA_VERSION


def test_endpoint_rejects_an_unknown_format(db_session, request_context):
    from fastapi import HTTPException

    with pytest.raises(HTTPException) as caught:
        export_workspace_data(db_session, request_context, format="xml")
    assert caught.value.status_code == 422
