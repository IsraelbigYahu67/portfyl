"""Migration 0037: `ck_transactions_finite_numbers` (code-review plan, task C1).

The database refuses NaN and +-Infinity in the five float ledger columns of
`transactions` and accepts every normal value, NULL included for the nullable
ones. Rows are really committed through the owner engine, so each test seeds a
workspace of its own and deletes it (cascade) afterwards.
"""
from __future__ import annotations

import os
from unittest.mock import patch
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, delete, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models import Portfolio, Workspace
from tests.postgres.conftest import BACKEND_ROOT

CONSTRAINT = "ck_transactions_finite_numbers"
COLUMNS = ("shares", "price", "amount", "cash_amount", "fx_to_czk")
NON_FINITE = (float("nan"), float("inf"), float("-inf"))


@pytest.fixture
def ledger(postgres_engine: Engine):
    with Session(postgres_engine, expire_on_commit=False) as db:
        workspace = Workspace(name=f"finite-numbers-{uuid4().hex}")
        db.add(workspace)
        db.flush()
        portfolio = Portfolio(workspace_id=workspace.id, name="Default", is_default=True)
        db.add(portfolio)
        db.flush()
        ids = (workspace.id, portfolio.id)
        db.commit()
    try:
        yield ids
    finally:
        with Session(postgres_engine) as db:
            db.execute(delete(Workspace).where(Workspace.id == ids[0]))
            db.commit()


def _insert(engine: Engine, ledger, **overrides) -> None:
    values = {"shares": 2.0, "price": 10.5, "amount": None, "cash_amount": None, "fx_to_czk": 23.4}
    values.update(overrides)
    with engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO transactions (public_id, workspace_id, portfolio_id, type, shares, price,"
            " amount, cash_amount, fx_to_czk, currency, date) VALUES (gen_random_uuid(), :w, :p,"
            " 'buy', :shares, :price, :amount, :cash_amount, :fx_to_czk, 'USD', '2026-01-02')"
        ), {"w": ledger[0], "p": ledger[1], **values})


def _count(engine: Engine, ledger) -> int:
    with engine.connect() as conn:
        return conn.execute(
            text("SELECT count(*) FROM transactions WHERE workspace_id = :w"), {"w": ledger[0]}
        ).scalar_one()


def test_constraint_is_present_and_validated(postgres_engine: Engine):
    with postgres_engine.connect() as conn:
        row = conn.execute(text(
            "SELECT contype, convalidated FROM pg_constraint"
            " WHERE conname = :n AND conrelid = 'public.transactions'::regclass"
        ), {"n": CONSTRAINT}).one()
    assert row.contype == "c"
    assert row.convalidated is True


def test_normal_values_and_nulls_are_accepted(postgres_engine: Engine, ledger):
    _insert(postgres_engine, ledger)
    _insert(postgres_engine, ledger, amount=100.25, cash_amount=-3.5, fx_to_czk=None)
    _insert(postgres_engine, ledger, shares=0.0, price=0.0, amount=1e300, fx_to_czk=0.0)
    _insert(postgres_engine, ledger, shares=1e-300, price=-0.0000001)
    assert _count(postgres_engine, ledger) == 4


@pytest.mark.parametrize("column", COLUMNS)
@pytest.mark.parametrize("bad", NON_FINITE, ids=("nan", "inf", "-inf"))
def test_non_finite_numbers_are_rejected(postgres_engine: Engine, ledger, column, bad):
    with pytest.raises(IntegrityError) as caught:
        _insert(postgres_engine, ledger, **{column: bad})
    assert CONSTRAINT in str(caught.value)
    assert _count(postgres_engine, ledger) == 0


def test_updating_a_stored_row_to_non_finite_is_rejected(postgres_engine: Engine, ledger):
    _insert(postgres_engine, ledger)
    with pytest.raises(IntegrityError):
        with postgres_engine.begin() as conn:
            conn.execute(
                text("UPDATE transactions SET price = 'NaN'::float8 WHERE workspace_id = :w"),
                {"w": ledger[0]},
            )
    with postgres_engine.connect() as conn:
        price = conn.execute(
            text("SELECT price FROM transactions WHERE workspace_id = :w"), {"w": ledger[0]}
        ).scalar_one()
    assert price == 10.5


def test_upgrade_fails_on_existing_bad_rows_and_is_rerunnable(
    postgres_engine: Engine, postgres_url: str, ledger,
):
    """Without the constraint a NaN row can exist; the migration then refuses to
    validate (and leaves the NOT VALID constraint protecting new writes); once
    the row is fixed, running it again completes."""
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    with patch.dict(os.environ, {"DATABASE_URL": postgres_url}):
        command.downgrade(config, "0036_w10_notifications_feedback")
        try:
            with postgres_engine.connect() as conn:
                gone = conn.execute(text(
                    "SELECT count(*) FROM pg_constraint WHERE conname = :n"), {"n": CONSTRAINT}
                ).scalar_one()
            assert gone == 0
            _insert(postgres_engine, ledger, price=float("nan"))
            with pytest.raises(Exception):
                command.upgrade(config, "head")
            with postgres_engine.connect() as conn:
                state = conn.execute(text(
                    "SELECT convalidated FROM pg_constraint WHERE conname = :n"), {"n": CONSTRAINT}
                ).scalar_one()
                version = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            assert state is False  # present, not validated
            assert version == "0036_w10_notifications_feedback"
            with pytest.raises(IntegrityError):  # already protects new writes
                _insert(postgres_engine, ledger, shares=float("inf"))
            with postgres_engine.begin() as conn:
                conn.execute(
                    text("UPDATE transactions SET price = 1 WHERE workspace_id = :w"), {"w": ledger[0]}
                )
        finally:
            command.upgrade(config, "head")
    with postgres_engine.connect() as conn:
        assert conn.execute(text(
            "SELECT convalidated FROM pg_constraint WHERE conname = :n"), {"n": CONSTRAINT}
        ).scalar_one() is True


def test_downgrade_drops_the_constraint_and_upgrade_restores_it(
    postgres_engine: Engine, postgres_url: str,
):
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    query = text("SELECT count(*) FROM pg_constraint WHERE conname = :n")
    with patch.dict(os.environ, {"DATABASE_URL": postgres_url}):
        command.downgrade(config, "0036_w10_notifications_feedback")
        try:
            with postgres_engine.connect() as conn:
                assert conn.execute(query, {"n": CONSTRAINT}).scalar_one() == 0
        finally:
            command.upgrade(config, "head")
    with postgres_engine.connect() as conn:
        assert conn.execute(query, {"n": CONSTRAINT}).scalar_one() == 1
