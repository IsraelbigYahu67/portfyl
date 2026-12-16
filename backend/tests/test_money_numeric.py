"""Wave 1 of the Float -> Numeric money migration (plan W4 item 82).

Fast-suite guarantees: the registry, the models and migration 0035 agree; the
conversion rule has golden values; the ORM dual write fills each shadow on
insert and update and leaves NULL as NULL; no code path writes the six tables
around the ORM (which would bypass the hook). The PostgreSQL side (real
migration, backfill, mismatch finder) is in `tests/postgres/test_money_numeric.py`.
"""
from __future__ import annotations

import importlib.util
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import Float, Numeric

import models
import money
import money_numeric as mn
from database import Base
from models import (
    BrokerBalance,
    BrokerCorporateActionApplication,
    BrokerPosition,
    OptionsTrade,
    PolymarketPosition,
    Transaction,
)
from tests.helpers import TEST_WORKSPACE_ID, make_txn

BACKEND = Path(__file__).resolve().parents[1]


# --- registry <-> models <-> migration ---------------------------------------------

def test_every_float_column_is_shadowed_or_explicitly_left_alone():
    shadowed = {(s.table, s.float_col) for s in mn.SHADOW_COLUMNS}
    # Float is a subclass of Numeric in SQLAlchemy 2.0 but a sibling of it in
    # 2.1, so "Float and not Numeric" is empty on 2.0; a plain Float check is
    # right on both (the Numeric shadow columns are never Float instances).
    floats = {
        (table.name, column.name)
        for table in Base.metadata.sorted_tables
        for column in table.columns
        if isinstance(column.type, Float)
    }
    assert len(floats) > 0, "the model scan found no Float columns: the check would be vacuous"
    assert floats == shadowed | mn.UNCHANGED_FLOAT_COLUMNS, (
        "a new Float column needs a shadow in money_numeric.SHADOW_COLUMNS "
        "(and migration) or an entry in UNCHANGED_FLOAT_COLUMNS with a reason in "
        "docs/operations/money-numeric-migration.md"
    )
    assert shadowed.isdisjoint(mn.UNCHANGED_FLOAT_COLUMNS)


def test_shadow_columns_exist_on_the_models_with_the_declared_type():
    for spec in mn.SHADOW_COLUMNS:
        table = Base.metadata.tables[spec.table]
        column = table.columns[spec.numeric_col]
        assert column.nullable is True and column.server_default is None
        assert isinstance(column.type, Numeric)
        assert (column.type.precision, column.type.scale) == (spec.precision, spec.scale)
        assert isinstance(table.columns[spec.float_col].type, Float)


def test_registry_has_no_duplicates():
    keys = [(s.table, s.float_col) for s in mn.SHADOW_COLUMNS]
    assert len(keys) == len(set(keys)) == 36


def test_migration_0035_lists_exactly_the_registry():
    path = BACKEND / "alembic" / "versions" / "0035_money_numeric_shadow.py"
    spec = importlib.util.spec_from_file_location("migration_0035", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert set(module._SHADOWS) == {
        (s.table, s.float_col, s.precision, s.scale) for s in mn.SHADOW_COLUMNS
    }
    assert len(module._SHADOWS) == len(mn.SHADOW_COLUMNS)


# --- conversion rule (golden values) ----------------------------------------------

@pytest.mark.parametrize("value, scale, precision, expected", [
    (0.1, 6, 24, Decimal("0.100000")),                    # not 0.1000000000000000055...
    (0.1 + 0.2, 6, 24, Decimal("0.300000")),              # 0.30000000000000004 repr
    (150.0, 10, 24, Decimal("150.0000000000")),
    (-12.345678, 6, 24, Decimal("-12.345678")),
    (1234.5, 2, 24, Decimal("1234.50")),
    (0.125, 2, 24, Decimal("0.12")),                       # tie -> half-even, as round(0.125, 2)
    (0.375, 2, 24, Decimal("0.38")),
    (22.123456789012345, 10, 20, Decimal("22.1234567890")),
    (5, 6, 24, Decimal("5.000000")),                       # ints
    (Decimal("1.2345675"), 6, 24, Decimal("1.234568")),    # half-even on an odd digit
    ("2.5", 0, 24, Decimal("2")),
    (0.0, 6, 24, Decimal("0.000000")),
    (-0.0, 6, 24, Decimal("0.000000")),
])
def test_to_decimal_golden(value, scale, precision, expected):
    result = money.to_decimal(value, scale, precision)
    assert result == expected
    assert result.as_tuple().exponent == -scale


@pytest.mark.parametrize("value", [None, float("nan"), float("inf"), float("-inf"),
                                   "abc", object(), 1e30, 10 ** 18, "NaN"])
def test_to_decimal_none_for_missing_or_unrepresentable(value):
    assert money.to_decimal(value, 6, 24) is None


def test_to_decimal_range_edge_matches_precision():
    # Numeric(24, 6) holds 18 integer digits.
    assert money.to_decimal("999999999999999999", 6, 24) == Decimal("999999999999999999.000000")
    assert money.to_decimal("1000000000000000000", 6, 24) is None
    assert money.to_decimal(1e18, 6, 24) is None


def test_to_decimal_agrees_with_round_money_on_ledger_values():
    for value in (0.1, 2.675, 1234.565, 99.995, 0.005, 1e-7, 123456.785):
        assert float(money.to_decimal(money.round_money(value), 2, 24)) == money.round_money(value)


# --- dual write ------------------------------------------------------------------

def _txn(db, **kw):
    row = make_txn(**kw)
    db.add(row)
    db.flush()
    return row


def test_insert_fills_every_transaction_shadow(db_session):
    row = _txn(db_session, shares=1.5, price=123.456789, amount=150.5, cash_amount=3250.125,
               fx_to_czk=21.123456789012345)
    assert row.shares_num == Decimal("1.5000000000")
    assert row.price_num == Decimal("123.4567890000")
    assert row.amount_num == Decimal("150.500000")
    assert row.cash_amount_num == Decimal("3250.125000")
    assert row.fx_to_czk_num == Decimal("21.123456789012")
    db_session.commit()
    db_session.expire_all()
    stored = db_session.get(Transaction, row.id)
    assert stored.price_num == Decimal("123.456789")  # round trip through the database


def test_null_float_stays_null_shadow(db_session):
    row = _txn(db_session, amount=None, cash_amount=None, fx_to_czk=None)
    assert row.amount_num is None and row.cash_amount_num is None and row.fx_to_czk_num is None
    assert row.shares_num is not None


def test_update_recomputes_only_what_changed(db_session):
    row = _txn(db_session, shares=2, price=10.0, fx_to_czk=22.0)
    db_session.commit()
    row.price = 11.25
    row.fx_to_czk = None
    db_session.flush()
    assert row.price_num == Decimal("11.2500000000")
    assert row.fx_to_czk_num is None
    assert row.shares_num == Decimal("2.0000000000")


def test_update_to_a_value_after_null_fills_the_shadow(db_session):
    row = _txn(db_session, amount=None)
    db_session.commit()
    row.amount = 99.99
    db_session.flush()
    assert row.amount_num == Decimal("99.990000")


def test_update_heals_a_shadow_left_null_by_old_code(db_session):
    row = _txn(db_session, shares=3, price=7.5)
    row.price_num = None  # what a row written by the previous release looks like
    db_session.commit()
    row.notes = "touched"
    db_session.flush()
    assert row.price_num == Decimal("7.5000000000")


def test_flush_without_changes_issues_no_update(db_session):
    row = _txn(db_session)
    db_session.commit()
    statements = []
    from sqlalchemy import event
    engine = db_session.get_bind()
    event.listen(engine, "before_cursor_execute", lambda *a: statements.append(a[2]))
    db_session.flush()
    assert not [s for s in statements if s.lstrip().upper().startswith("UPDATE")]


def test_update_of_an_expired_row_writes_the_shadow_without_loading_it_first(db_session):
    row = _txn(db_session, shares=2, price=10.0)
    db_session.commit()  # expires every attribute
    from sqlalchemy import event
    statements = []
    event.listen(db_session.get_bind(), "before_cursor_execute", lambda *a: statements.append(a[2]))
    row.price = 12.5
    db_session.flush()
    # (SQLAlchemy itself refreshes an expired row once before any UPDATE, with or
    # without the hook; the hook must not add loads of its own, one per column.)
    assert len([s for s in statements if s.lstrip().upper().startswith("SELECT")]) <= 1
    updates = [s for s in statements if s.lstrip().upper().startswith("UPDATE")]
    assert updates and "price_num" in updates[0]
    db_session.commit()
    assert row.price_num == Decimal("12.5000000000")


def test_scalar_python_default_is_mirrored(db_session):
    option = OptionsTrade(
        workspace_id=TEST_WORKSPACE_ID, portfolio_id=1, underlying="AAPL", strike=150.0,
        expiry=date(2027, 1, 15), put_call="call", quantity=1, open_price=2.5,
        open_date=date(2026, 12, 1),
    )
    db_session.add(option)
    db_session.flush()
    assert option.commission is None or option.commission == 0.0
    assert option.commission_num == Decimal("0.000000")
    assert option.strike_num == Decimal("150.0000000000")
    assert option.close_price_num is None


def test_out_of_range_value_leaves_shadow_null_and_does_not_break_the_write(db_session, caplog):
    row = _txn(db_session, amount=1e30)
    assert row.amount == 1e30
    assert row.amount_num is None
    assert "does not fit Numeric(24,6)" in caplog.text


@pytest.mark.parametrize("build", [
    lambda: BrokerBalance(workspace_id=TEST_WORKSPACE_ID, portfolio_id=1, broker="t212",
                          cash=100.5, net_liquidation=2000.25, cash_in_pies=None),
    lambda: BrokerPosition(workspace_id=TEST_WORKSPACE_ID, portfolio_id=1, broker="t212",
                           provider_ticker="AAPL_US_EQ", ticker="AAPL", quantity=1.5,
                           avg_price=100.1, current_price=101.2, ppl=1.65, fx_ppl=0.0,
                           as_of=__import__("datetime").datetime(2026, 12, 1)),
    lambda: PolymarketPosition(workspace_id=TEST_WORKSPACE_ID, portfolio_id=1,
                               condition_id="c", asset_id="a", question="q", outcome="Yes",
                               size=10.5, avg_price=0.41, current_price=0.5, pnl=0.945),
    lambda: BrokerCorporateActionApplication(workspace_id=TEST_WORKSPACE_ID, action_id=1,
                                             transaction_id=1, shares_before=1, price_before=100,
                                             shares_after=10, price_after=10),
])
def test_every_shadowed_model_dual_writes(db_session, build):
    row = build()
    db_session.add(row)
    db_session.flush()
    table = type(row).__tablename__
    for spec in mn.columns_for(table):
        assert getattr(row, spec.numeric_col) == mn.convert(spec, getattr(row, spec.float_col)), (
            table, spec.float_col)
    assert mn.columns_for(table)


def test_all_registered_tables_are_covered_by_the_parametrised_test():
    assert set(mn.TABLES) == {
        Transaction.__tablename__, OptionsTrade.__tablename__, BrokerBalance.__tablename__,
        BrokerPosition.__tablename__, PolymarketPosition.__tablename__,
        BrokerCorporateActionApplication.__tablename__,
    }


# --- no write path around the ORM -------------------------------------------------

_MODEL_NAMES = "|".join(sorted(cls.__name__ for cls in (
    Transaction, OptionsTrade, BrokerBalance, BrokerPosition, PolymarketPosition,
    BrokerCorporateActionApplication)))
_TABLE_NAMES = "|".join(mn.TABLES)


def _source_files():
    for path in BACKEND.rglob("*.py"):
        parts = set(path.relative_to(BACKEND).parts)
        if parts & {"tests", ".venv", "alembic", "migrations", "__pycache__", "scripts"}:
            continue
        yield path


_BYPASS_PATTERNS = [
    re.compile(r"bulk_(insert|save|update)_(mappings|objects)"),
    re.compile(rf"\b(insert|update|pg_insert)\(\s*(models\.)?({_MODEL_NAMES})\b"),
    re.compile(rf"\b(INSERT\s+INTO|UPDATE)\s+\"?({_TABLE_NAMES})\b", re.IGNORECASE),
    re.compile(rf"query\(\s*(models\.)?({_MODEL_NAMES})\s*\)[^;]{{0,600}}?\.update\(", re.DOTALL),
]


def _bypasses(text: str) -> bool:
    return any(pattern.search(text) for pattern in _BYPASS_PATTERNS)


@pytest.mark.parametrize("snippet", [
    "session.bulk_insert_mappings(Transaction, rows)",
    "db.execute(insert(Transaction).values(x=1))",
    "db.execute(update(models.BrokerBalance).values(cash=1))",
    'db.execute(text("UPDATE transactions SET price = 1"))',
    "db.query(Transaction).filter(Transaction.id == 1).update({'price': 2})",
])
def test_bypass_detector_catches_each_form(snippet):
    assert _bypasses(snippet)


# The raw writers that fill the Numeric shadow themselves: the backfill, and the
# hourly FX fill (its UPDATE sets fx_to_czk AND fx_to_czk_num, and a test in
# test_import_offload.py pins that).
_DELIBERATE_RAW_WRITERS = {"money_numeric.py", "fx_backfill.py"}


def test_no_bulk_or_core_writes_bypass_the_mapper_hook():
    offenders = [
        str(path.relative_to(BACKEND)) for path in _source_files()
        if path.name not in _DELIBERATE_RAW_WRITERS
        and _bypasses(path.read_text(encoding="utf-8"))
    ]
    assert not offenders, offenders
