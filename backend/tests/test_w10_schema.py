"""W10 schema (migration 0036): models, defaults and constraints on the fast
SQLite suite. Row-level security, grants and cascades are proven against real
PostgreSQL in tests/postgres/test_w10_notifications_feedback.py."""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from database import EXPECTED_ALEMBIC_HEAD
from models import (
    FEEDBACK_CATEGORIES,
    FEEDBACK_MESSAGE_MAX_LENGTH,
    FEEDBACK_STATUSES,
    EmailPreference,
    FeedbackMessage,
    LifecycleEmailLog,
)

MIGRATION = (
    Path(__file__).resolve().parents[1]
    / "alembic" / "versions" / "0036_w10_notifications_feedback.py"
)


def _feedback(workspace, user, **overrides) -> FeedbackMessage:
    values = dict(
        workspace_id=workspace.id, user_id=user.id, category="idea",
        message="Please add a dark mode for the charts.",
    )
    values.update(overrides)
    return FeedbackMessage(**values)


def test_the_migration_is_the_expected_head_and_sits_on_0035():
    text = MIGRATION.read_text(encoding="utf-8")
    # 0037 (finite-number CHECK) now sits on top of it.
    assert EXPECTED_ALEMBIC_HEAD == "0037_transactions_finite_numbers"
    assert 'revision: str = "0036_w10_notifications_feedback"' in text
    assert re.search(r'down_revision[^=]*=\s*"0035_money_numeric_shadow"', text)
    # alembic_version.version_num is VARCHAR(32).
    assert len(EXPECTED_ALEMBIC_HEAD) <= 32


def test_the_model_constants_match_the_migration_constraints():
    text = MIGRATION.read_text(encoding="utf-8")
    for value in FEEDBACK_CATEGORIES + FEEDBACK_STATUSES:
        assert f"'{value}'" in text
    assert f"BETWEEN 1 AND {FEEDBACK_MESSAGE_MAX_LENGTH}" in text


def test_email_preferences_are_opt_in_by_default(db_session, test_user):
    db_session.add(EmailPreference(user_id=test_user.id))
    db_session.commit()

    row = db_session.scalars(select(EmailPreference)).one()
    assert row.lifecycle_emails is False
    assert row.product_updates is False
    assert row.updated_at is not None


def test_there_is_one_email_preference_row_per_user(db_session, test_user):
    db_session.add(EmailPreference(user_id=test_user.id))
    db_session.commit()

    db_session.add(EmailPreference(user_id=test_user.id, lifecycle_emails=True))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_feedback_defaults_to_status_new_and_gets_a_public_id(
    db_session, test_user, test_workspace,
):
    db_session.add(_feedback(test_workspace, test_user, page_path="/dashboard"))
    db_session.commit()

    row = db_session.scalars(select(FeedbackMessage)).one()
    assert row.status == "new"
    assert row.public_id is not None
    assert row.page_path == "/dashboard"
    assert row.created_at is not None


@pytest.mark.parametrize("category", FEEDBACK_CATEGORIES)
def test_every_documented_category_is_accepted(db_session, test_user, test_workspace, category):
    db_session.add(_feedback(test_workspace, test_user, category=category))
    db_session.commit()


@pytest.mark.parametrize("category", ["praise", "", "BUG"])
def test_an_unknown_category_is_refused(db_session, test_user, test_workspace, category):
    db_session.add(_feedback(test_workspace, test_user, category=category))
    with pytest.raises(IntegrityError):
        db_session.commit()


@pytest.mark.parametrize("status", FEEDBACK_STATUSES)
def test_every_documented_status_is_accepted(db_session, test_user, test_workspace, status):
    db_session.add(_feedback(test_workspace, test_user, status=status))
    db_session.commit()


def test_an_unknown_status_is_refused(db_session, test_user, test_workspace):
    db_session.add(_feedback(test_workspace, test_user, status="archived"))
    with pytest.raises(IntegrityError):
        db_session.commit()


def test_message_length_is_bounded_between_1_and_2000(db_session, test_user, test_workspace):
    db_session.add(_feedback(test_workspace, test_user, message="x" * FEEDBACK_MESSAGE_MAX_LENGTH))
    db_session.commit()

    for bad in ("", "x" * (FEEDBACK_MESSAGE_MAX_LENGTH + 1)):
        db_session.add(_feedback(test_workspace, test_user, message=bad))
        with pytest.raises(IntegrityError):
            db_session.commit()
        db_session.rollback()


def test_lifecycle_log_is_unique_per_user_kind_and_period(db_session, test_user):
    db_session.add(LifecycleEmailLog(user_id=test_user.id, kind="welcome", period_key="once"))
    db_session.commit()

    # Another period or another kind is a different e-mail.
    db_session.add_all([
        LifecycleEmailLog(user_id=test_user.id, kind="welcome", period_key="2026-12"),
        LifecycleEmailLog(user_id=test_user.id, kind="trial_ending", period_key="once"),
    ])
    db_session.commit()

    db_session.add(LifecycleEmailLog(user_id=test_user.id, kind="welcome", period_key="once"))
    with pytest.raises(IntegrityError):
        db_session.commit()
