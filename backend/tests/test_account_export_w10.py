"""Account export v11: feedback, e-mail preferences and the lifecycle e-mail log."""

from __future__ import annotations

import csv
import io
import zipfile
from datetime import datetime, timezone
from uuid import UUID

from models import (
    EmailPreference,
    FeedbackMessage,
    LifecycleEmailLog,
    User,
    Workspace,
)
from workspace_export import build_workspace_export
from workspace_export_csv import build_csv_archive

EXPORTED_AT = datetime(2026, 12, 10, 9, 0, tzinfo=timezone.utc)
OTHER_USER_ID = UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb")
OTHER_WORKSPACE_ID = UUID("cccccccc-cccc-4ccc-8ccc-cccccccccccc")


def _other_user_and_workspace(db_session):
    user = User(id=OTHER_USER_ID, firebase_uid="firebase-other", email="other@example.com")
    workspace = Workspace(id=OTHER_WORKSPACE_ID, name="Someone else")
    db_session.add_all([user, workspace])
    db_session.flush()
    return user, workspace


def test_export_new_blocks_are_empty_for_a_fresh_account(db_session, request_context):
    payload = build_workspace_export(db_session, request_context, exported_at=EXPORTED_AT)

    assert payload["feedback_messages"] == []
    assert payload["email_preferences"] is None
    assert payload["lifecycle_emails_sent"] == []


def test_export_has_this_workspaces_feedback_only(db_session, request_context):
    other_user, other_workspace = _other_user_and_workspace(db_session)
    db_session.add_all([
        FeedbackMessage(
            workspace_id=request_context.workspace.id,
            user_id=request_context.user.id,
            category="idea",
            message="Please add dark mode to the charts.",
            page_path="/help",
        ),
        FeedbackMessage(
            workspace_id=other_workspace.id,
            user_id=other_user.id,
            category="bug",
            message="SECRET-OF-ANOTHER-WORKSPACE",
        ),
    ])
    db_session.flush()

    payload = build_workspace_export(db_session, request_context, exported_at=EXPORTED_AT)

    [message] = payload["feedback_messages"]
    assert message["category"] == "idea"
    assert message["message"] == "Please add dark mode to the charts."
    assert message["page_path"] == "/help"
    assert message["status"] == "new"
    assert set(message) == {"id", "category", "message", "page_path", "status", "created_at"}
    assert "SECRET-OF-ANOTHER-WORKSPACE" not in str(payload)


def test_export_has_only_the_callers_email_preferences_and_log(db_session, request_context):
    other_user, _ = _other_user_and_workspace(db_session)
    db_session.add_all([
        EmailPreference(user_id=request_context.user.id, lifecycle_emails=True, product_updates=False),
        EmailPreference(user_id=other_user.id, lifecycle_emails=True, product_updates=True),
        LifecycleEmailLog(user_id=request_context.user.id, kind="welcome_tips", period_key="once"),
        LifecycleEmailLog(user_id=other_user.id, kind="import_nudge", period_key="once"),
    ])
    db_session.flush()

    payload = build_workspace_export(db_session, request_context, exported_at=EXPORTED_AT)

    preferences = payload["email_preferences"]
    assert preferences["lifecycle_emails"] is True
    assert preferences["product_updates"] is False
    assert set(preferences) == {"lifecycle_emails", "product_updates", "updated_at"}
    [entry] = payload["lifecycle_emails_sent"]
    assert entry["kind"] == "welcome_tips"
    assert entry["period_key"] == "once"
    assert "import_nudge" not in str(payload)


def test_csv_archive_contains_the_feedback_table(db_session, request_context):
    db_session.add(FeedbackMessage(
        workspace_id=request_context.workspace.id,
        user_id=request_context.user.id,
        category="question",
        message="How do I export my dividends?",
    ))
    db_session.flush()

    payload = build_workspace_export(db_session, request_context, exported_at=EXPORTED_AT)
    archive = zipfile.ZipFile(io.BytesIO(build_csv_archive(payload)))

    names = [name for name in archive.namelist() if "feedback" in name]
    assert names, archive.namelist()
    rows = list(csv.DictReader(io.StringIO(archive.read(names[0]).decode("utf-8-sig"))))
    assert rows[0]["message"] == "How do I export my dividends?"
