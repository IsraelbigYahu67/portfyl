from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Annotated, Optional

from list_paging import expose_total
from database import get_db
from models import Portfolio, TradeNote, Transaction
from routers.portfolios import require_portfolio
from tenancy import PortfolioScope, require_portfolio_scope

router = APIRouter(prefix="/notes", tags=["notes"])


class NoteUpsert(BaseModel):
    content: str
    tags: Optional[str] = None
    sentiment: Optional[str] = None
    # The `updated_at` the editor loaded. When it no longer matches, the note
    # was changed (or deleted) elsewhere and the save is refused (409). Left
    # out, the save simply overwrites, as before.
    expected_updated_at: Optional[str] = None


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def _note_payload(txn: Transaction, note: TradeNote) -> dict:
    return {
        "transaction_id": str(txn.public_id),
        "content": note.content,
        "tags": note.tags,
        "sentiment": note.sentiment,
        "updated_at": note.updated_at.isoformat() if note.updated_at else None,
    }


def _check_expected_version(txn: Transaction, note: TradeNote | None, expected: str) -> None:
    try:
        expected_at = _utc(datetime.fromisoformat(expected))
    except ValueError:
        raise HTTPException(400, "expected_updated_at must be an ISO 8601 timestamp")
    if note is not None and note.updated_at is not None and _utc(note.updated_at) == expected_at:
        return
    raise HTTPException(409, detail={
        "code": "edit_conflict",
        "current": _note_payload(txn, note) if note is not None else None,
    })


def _find_transaction(db: Session, portfolio: Portfolio, transaction_id: UUID) -> Transaction:
    txn = db.query(Transaction).filter(
        Transaction.public_id == transaction_id,
        Transaction.portfolio_id == portfolio.id,
        Transaction.workspace_id == portfolio.workspace_id,
    ).first()
    if not txn:
        raise HTTPException(404, "Transaction not found")
    return txn


def _find_note(
    db: Session, portfolio: Portfolio, txn: Transaction, *, for_update: bool = False
) -> TradeNote | None:
    query = db.query(TradeNote).filter(
        TradeNote.transaction_id == txn.id,
        TradeNote.workspace_id == portfolio.workspace_id,
    )
    if for_update:
        # Two saves racing on the same version: the second waits, then sees
        # the new version and is refused instead of overwriting.
        query = query.with_for_update()
    return query.first()


@router.get("/transaction/{transaction_id}")
def get_note(
    transaction_id: UUID,
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
):
    txn = _find_transaction(db, portfolio, transaction_id)

    note = _find_note(db, portfolio, txn)
    if not note:
        return {"transaction_id": str(txn.public_id), "content": "", "tags": None, "sentiment": None}
    return {
        "transaction_id": str(txn.public_id),
        "content": note.content,
        "tags": note.tags,
        "sentiment": note.sentiment,
        "updated_at": note.updated_at.isoformat() if note.updated_at else None,
    }


@router.put("/transaction/{transaction_id}")
def upsert_note(
    transaction_id: UUID,
    body: NoteUpsert,
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
):
    txn = _find_transaction(db, portfolio, transaction_id)

    if body.sentiment and body.sentiment not in ("bullish", "bearish", "neutral"):
        raise HTTPException(400, "Sentiment must be bullish, bearish, or neutral")

    note = _find_note(db, portfolio, txn, for_update=body.expected_updated_at is not None)
    if body.expected_updated_at is not None:
        _check_expected_version(txn, note, body.expected_updated_at)
    if note:
        note.content = body.content
        note.tags = body.tags
        note.sentiment = body.sentiment
    else:
        note = TradeNote(
            workspace_id=portfolio.workspace_id,
            transaction_id=txn.id,
            content=body.content,
            tags=body.tags,
            sentiment=body.sentiment,
        )
        db.add(note)
    db.commit()
    db.refresh(note)
    return {
        "transaction_id": str(txn.public_id),
        "content": note.content,
        "tags": note.tags,
        "sentiment": note.sentiment,
        "updated_at": note.updated_at.isoformat() if note.updated_at else None,
    }


@router.delete("/transaction/{transaction_id}")
def delete_note(
    transaction_id: UUID,
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
):
    txn = _find_transaction(db, portfolio, transaction_id)

    note = _find_note(db, portfolio, txn)
    if note:
        db.delete(note)
        db.commit()
    return {"status": "ok"}


# Notes of the whole scope come back as one array: at most this many, oldest
# first, unless the caller asks for fewer.
NOTES_LIST_MAX = 10000


@router.get("/all")
def get_all_notes(
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
    limit: Annotated[int, Query(ge=1, le=NOTES_LIST_MAX)] = NOTES_LIST_MAX,
    offset: Annotated[int, Query(ge=0)] = 0,
    response: Response = None,
):
    # One joined query: the notes of the scope's transactions, never the
    # scope's whole transaction list.
    query = (
        db.query(TradeNote, Transaction.public_id)
        .join(
            Transaction,
            (Transaction.id == TradeNote.transaction_id)
            & (Transaction.workspace_id == TradeNote.workspace_id),
        )
        .filter(
            Transaction.portfolio_id.in_(scope.ids),
            Transaction.workspace_id == scope.workspace_id,
            TradeNote.workspace_id == scope.workspace_id,
        )
    )
    expose_total(response, query.count())  # X-Total-Count: the list may be a capped first page
    rows = query.order_by(TradeNote.id).offset(offset).limit(limit).all()
    return [
        {
            "transaction_id": str(txn_public_id),
            "content": n.content,
            "tags": n.tags,
            "sentiment": n.sentiment,
            "updated_at": n.updated_at.isoformat() if n.updated_at else None,
        }
        for n, txn_public_id in rows
    ]
