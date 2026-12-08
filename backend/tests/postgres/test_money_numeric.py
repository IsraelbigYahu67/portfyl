"""Migration 0035 and the wave-1 tools of the Float -> Numeric money migration
(plan W4 item 82): schema, dual write on real PostgreSQL, the batched
idempotent backfill working under FORCED row-level security with a role that
does not bypass it, and the mismatch finder that gates waves 2 and 3.

Rows here are really committed (the tools open their own connections), so
every test seeds its own workspaces and deletes them (cascade) afterwards.
"""
from __future__ import annotations

import os
from datetime import date, datetime, timezone
from decimal import Decimal
from unittest.mock import patch
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, delete, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

import money_numeric as mn
from models import BrokerBalance, Portfolio, Transaction, Workspace
from tests.postgres.conftest import BACKEND_ROOT

BACKFILL_ROLE = "money_backfill_test"


# --- helpers -----------------------------------------------------------------------

@pytest.fixture
def rls_engine(postgres_engine: Engine, postgres_url: str):
    """An engine whose connections run as a NOLOGIN-style, non-superuser,
    NOBYPASSRLS role: what the migration-owner credential looks like to
    PostgreSQL under FORCE ROW LEVEL SECURITY. Proves the tools set the
    tenant context themselves instead of relying on a bypass."""
    with postgres_engine.begin() as conn:
        conn.execute(text(f"DROP ROLE IF EXISTS {BACKFILL_ROLE}"))
        conn.execute(text(f"CREATE ROLE {BACKFILL_ROLE} NOSUPERUSER NOBYPASSRLS"))
        for table in mn.TABLES:
            conn.execute(text(f"GRANT SELECT, UPDATE ON {table} TO {BACKFILL_ROLE}"))
        conn.execute(text(f"GRANT SELECT ON workspaces TO {BACKFILL_ROLE}"))
        conn.execute(text(f"GRANT USAGE ON SCHEMA public TO {BACKFILL_ROLE}"))
    engine = create_engine(postgres_url, connect_args={"options": f"-c role={BACKFILL_ROLE}"})
    try:
        yield engine
    finally:
        engine.dispose()
        with postgres_engine.begin() as conn:
            conn.execute(text(f"DROP OWNED BY {BACKFILL_ROLE}"))
            conn.execute(text(f"DROP ROLE {BACKFILL_ROLE}"))


@pytest.fixture
def two_workspaces(postgres_engine: Engine):
    seeded = []
    with Session(postgres_engine, expire_on_commit=False) as db:
        for label in ("a", "b"):
            workspace = Workspace(name=f"money-numeric-{label}-{uuid4().hex}")
            db.add(workspace)
            db.flush()
            portfolio = Portfolio(workspace_id=workspace.id, name="Default", is_default=True)
            db.add(portfolio)
            db.flush()
            seeded.append((workspace.id, portfolio.id))
        db.commit()
    try:
        yield seeded
    finally:
        with Session(postgres_engine) as db:
            db.execute(delete(Workspace).where(Workspace.id.in_([w for w, _ in seeded])))
            db.commit()


def _legacy_txn(engine: Engine, workspace_id, portfolio_id, **values) -> int:
    """A row written by the previous release: Float columns only, shadows NULL."""
    row = {"shares": 1.0, "price": 10.0, "amount": None, "cash_amount": None, "fx_to_czk": None}
    row.update(values)
    with engine.begin() as conn:
        return conn.execute(text(
            "INSERT INTO transactions (public_id, workspace_id, portfolio_id, type, shares, price,"
            " amount, cash_amount, fx_to_czk, currency, date) VALUES (gen_random_uuid(), :w, :p, 'buy',"
            " :shares, :price, :amount, :cash_amount, :fx_to_czk, 'USD', '2026-01-02') RETURNING id"
        ), {"w": workspace_id, "p": portfolio_id, **row}).scalar_one()


def _shadows(engine: Engine, txn_id: int) -> dict:
    with engine.connect() as conn:
        return dict(conn.execute(text(
            "SELECT shares_num, price_num, amount_num, cash_amount_num, fx_to_czk_num"
            " FROM transactions WHERE id = :i"), {"i": txn_id}).one()._mapping)


# --- schema / migration ---------------------------------------------------------

def test_migration_adds_exactly_the_registered_columns(postgres_engine: Engine):
    with postgres_engine.connect() as conn:
        rows = {
            (r.table_name, r.column_name): r
            for r in conn.execute(text(
                "SELECT table_name, column_name, data_type, numeric_precision, numeric_scale,"
                " is_nullable, column_default FROM information_schema.columns"
                " WHERE column_name LIKE '%\\_num' AND table_schema = 'public'"
                " AND table_name = ANY(:tables)"), {"tables": list(mn.TABLES)})
        }
    assert set(rows) == {(s.table, s.numeric_col) for s in mn.SHADOW_COLUMNS}
    for spec in mn.SHADOW_COLUMNS:
        row = rows[(spec.table, spec.numeric_col)]
        assert row.data_type == "numeric"
        assert (row.numeric_precision, row.numeric_scale) == (spec.precision, spec.scale)
        assert row.is_nullable == "YES" and row.column_default is None


def _shadow_column_count(engine: Engine) -> int:
    with engine.connect() as conn:
        return conn.execute(text(
            "SELECT count(*) FROM information_schema.columns WHERE table_schema = 'public'"
            " AND column_name LIKE '%\\_num' AND table_name = ANY(:tables)"),
            {"tables": list(mn.TABLES)}).scalar_one()


def test_downgrade_drops_only_the_shadows_and_upgrade_restores_them(
    postgres_engine: Engine, postgres_url: str,
):
    config = Config(str(BACKEND_ROOT / "alembic.ini"))
    with patch.dict(os.environ, {"DATABASE_URL": postgres_url}):
        command.downgrade(config, "0034_retention_grants")
        try:
            assert _shadow_column_count(postgres_engine) == 0
            with postgres_engine.connect() as conn:
                floats = conn.execute(text(
                    "SELECT count(*) FROM information_schema.columns WHERE table_schema = 'public'"
                    " AND table_name = 'transactions' AND data_type = 'double precision'")).scalar_one()
            assert floats == 5  # shares, price, amount, cash_amount, fx_to_czk: untouched
        finally:
            command.upgrade(config, "head")
    assert _shadow_column_count(postgres_engine) == len(mn.SHADOW_COLUMNS)


def test_runtime_role_can_write_the_shadow_columns(two_workspaces, runtime_session: Session):
    workspace_id, portfolio_id = two_workspaces[0]
    runtime_session.execute(
        text("SELECT set_config('portfyl.workspace_id', :v, true)"), {"v": str(workspace_id)})
    row = Transaction(workspace_id=workspace_id, portfolio_id=portfolio_id, type="buy",
                      shares=2, price=10.5, currency="USD", date=date(2026, 1, 2))
    runtime_session.add(row)
    runtime_session.flush()
    row.price = 11.25
    runtime_session.flush()
    assert runtime_session.scalar(
        select(Transaction.price_num).where(Transaction.id == row.id)) == Decimal("11.2500000000")


# --- dual write -------------------------------------------------------------------

def test_dual_write_keeps_both_columns_in_agreement_on_create_and_update(
    postgres_engine: Engine, two_workspaces,
):
    workspace_id, portfolio_id = two_workspaces[0]
    with Session(postgres_engine) as db:
        row = Transaction(workspace_id=workspace_id, portfolio_id=portfolio_id, type="buy",
                          shares=0.1 + 0.2, price=123.456789, amount=99.99, currency="USD",
                          fx_to_czk=21.123456789012345, date=date(2026, 1, 2))
        db.add(row)
        db.commit()
        txn_id = row.id
    assert _shadows(postgres_engine, txn_id) == {
        "shares_num": Decimal("0.3000000000"), "price_num": Decimal("123.4567890000"),
        "amount_num": Decimal("99.990000"), "cash_amount_num": None,
        "fx_to_czk_num": Decimal("21.123456789012"),
    }
    with Session(postgres_engine) as db:
        row = db.get(Transaction, txn_id)
        row.amount = None
        row.cash_amount = 3250.5
        db.commit()
    shadows = _shadows(postgres_engine, txn_id)
    assert shadows["amount_num"] is None and shadows["cash_amount_num"] == Decimal("3250.500000")
    assert mn.find_mismatches(postgres_engine, tables=["transactions"]) == []


def test_dual_write_on_a_second_table(postgres_engine: Engine, two_workspaces):
    workspace_id, portfolio_id = two_workspaces[0]
    with Session(postgres_engine) as db:
        db.add(BrokerBalance(workspace_id=workspace_id, portfolio_id=portfolio_id, broker="t212",
                             cash=100.5, net_liquidation=2000.25))
        db.commit()
    assert mn.find_mismatches(postgres_engine, tables=["broker_balances"]) == []


# --- mismatch finder -----------------------------------------------------------------

def test_finder_reports_a_shadow_that_was_never_filled_and_a_wrong_one(
    postgres_engine: Engine, two_workspaces,
):
    workspace_id, portfolio_id = two_workspaces[0]
    unfilled = _legacy_txn(postgres_engine, workspace_id, portfolio_id, price=10.0)
    wrong = _legacy_txn(postgres_engine, workspace_id, portfolio_id, price=10.0)
    with postgres_engine.begin() as conn:
        conn.execute(text("UPDATE transactions SET price_num = 10.5 WHERE id = :i"), {"i": wrong})
    found = {(m.table, m.column): m for m in mn.find_mismatches(
        postgres_engine, tables=["transactions"])}
    price = found[("transactions", "price")]
    assert price.rows == 2 and set(price.sample_ids) == {unfilled, wrong}
    assert ("transactions", "amount") not in found  # NULL float and NULL shadow agree


def test_finder_tolerates_binary_noise_but_not_a_real_difference(
    postgres_engine: Engine, two_workspaces,
):
    workspace_id, portfolio_id = two_workspaces[0]
    txn_id = _legacy_txn(postgres_engine, workspace_id, portfolio_id, price=0.1 + 0.2, amount=1234.5678905)
    set_sql = "UPDATE transactions SET price_num = 0.3, amount_num = :a WHERE id = :i"
    for tie_side in (Decimal("1234.567890"), Decimal("1234.567891")):  # both are within half a unit
        with postgres_engine.begin() as conn:
            conn.execute(text(set_sql), {"a": tie_side, "i": txn_id})
        columns = {m.column for m in mn.find_mismatches(postgres_engine, tables=["transactions"])}
        assert "price" not in columns and "amount" not in columns
    with postgres_engine.begin() as conn:
        conn.execute(text(set_sql), {"a": Decimal("1234.567892"), "i": txn_id})
    assert "amount" in {m.column for m in mn.find_mismatches(postgres_engine, tables=["transactions"])}


# --- backfill --------------------------------------------------------------------------

def test_backfill_fills_legacy_rows_across_workspaces_under_forced_rls(
    postgres_engine: Engine, rls_engine: Engine, two_workspaces,
):
    ids = [
        _legacy_txn(postgres_engine, w, p, shares=1.5, price=100.25, amount=150.5,
                    cash_amount=3250.125, fx_to_czk=21.5)
        for w, p in two_workspaces
    ]
    nulls = _legacy_txn(postgres_engine, *two_workspaces[0], amount=None)
    assert mn.find_mismatches(postgres_engine, tables=["transactions"])

    counts = mn.backfill(rls_engine, tables=["transactions"], batch_size=1)
    assert counts["transactions"] >= 3

    assert _shadows(postgres_engine, ids[0]) == {
        "shares_num": Decimal("1.5000000000"), "price_num": Decimal("100.2500000000"),
        "amount_num": Decimal("150.500000"), "cash_amount_num": Decimal("3250.125000"),
        "fx_to_czk_num": Decimal("21.500000000000"),
    }
    assert _shadows(postgres_engine, ids[1])["fx_to_czk_num"] == Decimal("21.500000000000")
    assert _shadows(postgres_engine, nulls)["amount_num"] is None  # NULL stays NULL
    assert mn.find_mismatches(postgres_engine, tables=["transactions"]) == []
    assert mn.find_mismatches(rls_engine, tables=["transactions"]) == []


def test_backfill_is_idempotent_and_leaves_filled_rows_alone(
    postgres_engine: Engine, rls_engine: Engine, two_workspaces,
):
    _legacy_txn(postgres_engine, *two_workspaces[0], price=5.5)
    first = mn.backfill(rls_engine, tables=["transactions"])
    second = mn.backfill(rls_engine, tables=["transactions"])
    assert first["transactions"] >= 1
    assert second == {"transactions": 0}


def test_backfill_does_not_overwrite_a_divergent_shadow_unless_asked(
    postgres_engine: Engine, rls_engine: Engine, two_workspaces,
):
    txn_id = _legacy_txn(postgres_engine, *two_workspaces[0], price=5.5)
    with postgres_engine.begin() as conn:
        conn.execute(text("UPDATE transactions SET price_num = 9 WHERE id = :i"), {"i": txn_id})
    mn.backfill(rls_engine, tables=["transactions"])
    assert _shadows(postgres_engine, txn_id)["price_num"] == Decimal("9")
    assert any(m.column == "price" for m in mn.find_mismatches(postgres_engine, tables=["transactions"]))
    mn.backfill(rls_engine, tables=["transactions"], overwrite=True)
    assert _shadows(postgres_engine, txn_id)["price_num"] == Decimal("5.5000000000")
    assert mn.find_mismatches(postgres_engine, tables=["transactions"]) == []


def test_backfill_terminates_on_a_value_that_does_not_fit_and_the_finder_still_reports_it(
    postgres_engine: Engine, rls_engine: Engine, two_workspaces,
):
    txn_id = _legacy_txn(postgres_engine, *two_workspaces[0], amount=1e30)
    mn.backfill(rls_engine, tables=["transactions"], batch_size=1)
    assert _shadows(postgres_engine, txn_id)["amount_num"] is None
    found = {m.column: m for m in mn.find_mismatches(postgres_engine, tables=["transactions"])}
    assert txn_id in found["amount"].sample_ids


def test_backfill_covers_every_registered_table(postgres_engine: Engine, rls_engine: Engine, two_workspaces):
    workspace_id, portfolio_id = two_workspaces[0]
    with postgres_engine.begin() as conn:
        conn.execute(text(
            "INSERT INTO broker_balances (public_id, workspace_id, portfolio_id, broker, cash, stock)"
            " VALUES (gen_random_uuid(), :w, :p, 'ibkr', 12.34, 56.78)"), {"w": workspace_id, "p": portfolio_id})
        conn.execute(text(
            "INSERT INTO polymarket_positions (public_id, workspace_id, portfolio_id, condition_id, asset_id,"
            " question, outcome, size, avg_price, status) VALUES (gen_random_uuid(), :w, :p, 'c', 'a', 'q',"
            " 'Yes', 10.5, 0.41, 'open')"), {"w": workspace_id, "p": portfolio_id})
    counts = mn.backfill(rls_engine)
    assert counts["broker_balances"] >= 1 and counts["polymarket_positions"] >= 1
    assert mn.find_mismatches(postgres_engine) == []
