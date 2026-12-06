from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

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


@router.get("/all")
def get_all_notes(
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    txns = db.query(Transaction).filter(
        Transaction.portfolio_id.in_(scope.ids),
        Transaction.workspace_id == scope.workspace_id,
    ).all()
    if not txns:
        return []
    public_id_by_internal_id = {t.id: t.public_id for t in txns}
    notes = db.query(TradeNote).filter(
        TradeNote.transaction_id.in_(list(public_id_by_internal_id.keys())),
        TradeNote.workspace_id == scope.workspace_id,
    ).all()
    return [
        {
            "transaction_id": str(public_id_by_internal_id[n.transaction_id]),
            "content": n.content,
            "tags": n.tags,
            "sentiment": n.sentiment,
            "updated_at": n.updated_at.isoformat() if n.updated_at else None,
        }
        for n in notes
    ]
