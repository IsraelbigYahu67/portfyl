"""A trade note saved from a stale copy is refused (audit 152).

`TradeNote.updated_at` already exists, so the editor sends the value it loaded
as `expected_updated_at`; a different stored value means someone (another tab
or device) saved in between, and the save answers 409 `edit_conflict` instead
of silently overwriting. Omitting the field keeps the old last-write-wins
behaviour for callers that never read the note first.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

import pytest
from fastapi import HTTPException

from models import TradeNote, Transaction
from routers.notes import NoteUpsert, get_note, upsert_note


@pytest.fixture
def txn(db_session, default_portfolio):
    row = Transaction(
        workspace_id=default_portfolio.workspace_id, portfolio_id=default_portfolio.id,
        ticker="AAPL", name="Apple", type="buy", shares=1, price=10, amount=10,
        currency="USD", date=date(2026, 1, 2),
    )
    db_session.add(row)
    db_session.commit()
    return row


def _save(db, portfolio, txn, **body):
    return upsert_note(txn.public_id, NoteUpsert(**body), db, portfolio)


def test_first_save_has_no_version_to_check(db_session, default_portfolio, txn):
    saved = _save(db_session, default_portfolio, txn, content="first")

    assert saved["content"] == "first"
    assert saved["updated_at"]


def test_save_with_the_loaded_version_goes_through(db_session, default_portfolio, txn):
    first = _save(db_session, default_portfolio, txn, content="first")

    second = _save(db_session, default_portfolio, txn, content="second", expected_updated_at=first["updated_at"])

    assert second["content"] == "second"


def test_save_with_a_stale_version_is_refused_and_nothing_changes(db_session, default_portfolio, txn):
    first = _save(db_session, default_portfolio, txn, content="first")
    # Another tab saves in between.
    other = db_session.query(TradeNote).one()
    other.content = "from the other tab"
    other.updated_at = datetime.fromisoformat(first["updated_at"]) + timedelta(minutes=5)
    db_session.commit()

    with pytest.raises(HTTPException) as caught:
        _save(db_session, default_portfolio, txn, content="mine", expected_updated_at=first["updated_at"])

    assert caught.value.status_code == 409
    assert caught.value.detail["code"] == "edit_conflict"
    db_session.expire_all()
    assert db_session.query(TradeNote).one().content == "from the other tab"


def test_conflict_response_carries_the_current_note(db_session, default_portfolio, txn):
    first = _save(db_session, default_portfolio, txn, content="first")
    other = db_session.query(TradeNote).one()
    other.content = "newer"
    other.updated_at = datetime.fromisoformat(first["updated_at"]) + timedelta(minutes=5)
    db_session.commit()

    with pytest.raises(HTTPException) as caught:
        _save(db_session, default_portfolio, txn, content="mine", expected_updated_at=first["updated_at"])

    assert caught.value.detail["current"]["content"] == "newer"


def test_expected_version_for_a_note_deleted_elsewhere_is_a_conflict(db_session, default_portfolio, txn):
    first = _save(db_session, default_portfolio, txn, content="first")
    db_session.delete(db_session.query(TradeNote).one())
    db_session.commit()

    with pytest.raises(HTTPException) as caught:
        _save(db_session, default_portfolio, txn, content="mine", expected_updated_at=first["updated_at"])

    assert caught.value.status_code == 409
    assert caught.value.detail["current"] is None


def test_an_unparseable_version_is_a_bad_request(db_session, default_portfolio, txn):
    _save(db_session, default_portfolio, txn, content="first")

    with pytest.raises(HTTPException) as caught:
        _save(db_session, default_portfolio, txn, content="x", expected_updated_at="not a date")

    assert caught.value.status_code == 400


def test_get_note_still_returns_the_version(db_session, default_portfolio, txn):
    _save(db_session, default_portfolio, txn, content="first")

    assert get_note(txn.public_id, db_session, default_portfolio)["updated_at"]
