"""Float -> Numeric money migration, wave 1 (plan W4 item 82).

Wave 1 only EXPANDS: every money-like `Float` column listed in `SHADOW_COLUMNS`
has a nullable shadow `Numeric` column named `<column>_num` (migration
`0035_money_numeric_shadow`). The Float column stays authoritative and every
read keeps using it. This module owns the three things wave 1 needs:

* the registry of shadow columns (the single list the model, the migration
  test, the backfill and the mismatch finder all share);
* the dual write: a mapper event that fills each shadow from its Float column
  whenever a row is inserted or updated through the ORM (`install_dual_write`);
* the operator tools: `backfill` (fill shadows of existing rows, batched and
  idempotent) and `find_mismatches` (the zero-mismatch gate for waves 2 and 3).

The column decisions and the deploy order of all three waves are written down
in `docs/operations/money-numeric-migration.md`. Run the tools with
`python manage_money_numeric.py backfill|check`.

Why a mapper event and not call-site edits or a database trigger: every write
to these six tables goes through the ORM (`Session.add` / attribute
assignment, also in the import, undo, sync and migration code); there is no
Core `insert()`, `bulk_*` or raw SQL write, which `test_money_numeric.py`
guards by scanning the code base. One mapper-level hook therefore covers all of
the ~30 write sites, runs in the fast SQLite suite as well as on PostgreSQL,
and is deleted in one place in wave 3. A trigger would need its own migration
that wave 3 has to drop and could not be exercised by the fast suite.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable, Sequence
from uuid import UUID

from sqlalchemy import event, inspect, text
from sqlalchemy.engine import Connection, Engine

import money

logger = logging.getLogger("portfyl.money_numeric")

# Numeric families (precision, scale). Rationale per family is in the doc.
AMOUNT = ("amount", 24, 6)   # money in some currency; ledger amounts are rounded to 6 places
PRICE = ("price", 24, 10)    # per-share / per-contract price levels (imports are not rounded)
QTY = ("qty", 24, 10)        # share / contract quantities (fractional shares, 8 places + headroom)
FX = ("fx", 24, 12)          # currency -> CZK rate (1 / exchange_rate is not a short decimal)

SUFFIX = "_num"


@dataclass(frozen=True)
class ShadowColumn:
    table: str
    float_col: str
    family: str
    precision: int
    scale: int

    @property
    def numeric_col(self) -> str:
        return self.float_col + SUFFIX


def _cols(table: str, family: tuple[str, int, int], *names: str) -> tuple[ShadowColumn, ...]:
    kind, precision, scale = family
    return tuple(ShadowColumn(table, name, kind, precision, scale) for name in names)


SHADOW_COLUMNS: tuple[ShadowColumn, ...] = (
    *_cols("transactions", QTY, "shares"),
    *_cols("transactions", PRICE, "price"),
    *_cols("transactions", AMOUNT, "amount", "cash_amount"),
    *_cols("transactions", FX, "fx_to_czk"),
    *_cols("options_trades", PRICE, "strike", "open_price", "close_price"),
    *_cols("options_trades", AMOUNT, "pnl", "commission"),
    *_cols("options_trades", FX, "fx_to_czk"),
    *_cols(
        "broker_balances", AMOUNT,
        "cash", "stock", "options_value", "net_liquidation",
        "cash_available", "cash_in_pies", "cash_reserved",
        "stock_total_cost", "stock_unrealized_pnl", "broker_realized_pnl",
    ),
    *_cols("broker_positions", QTY, "quantity", "pie_quantity"),
    *_cols("broker_positions", PRICE, "avg_price", "current_price"),
    *_cols("broker_positions", AMOUNT, "ppl", "fx_ppl"),
    *_cols("polymarket_positions", QTY, "size"),
    *_cols("polymarket_positions", PRICE, "avg_price", "current_price", "resolved_price"),
    *_cols("polymarket_positions", AMOUNT, "pnl"),
    *_cols("broker_corporate_action_applications", QTY, "shares_before", "shares_after"),
    *_cols("broker_corporate_action_applications", PRICE, "price_before", "price_after"),
)

# Float columns deliberately NOT given a shadow (reason in the doc): percentages
# and user-entered alert thresholds, not ledger money.
UNCHANGED_FLOAT_COLUMNS: frozenset[tuple[str, str]] = frozenset({
    ("benchmark_components", "weight"),
    ("cash_interest_rates", "annual_rate"),
    ("price_alerts", "target_price"),
    ("price_alerts", "triggered_price"),
})

TABLES: tuple[str, ...] = tuple(dict.fromkeys(spec.table for spec in SHADOW_COLUMNS))


def columns_for(table: str) -> tuple[ShadowColumn, ...]:
    return tuple(spec for spec in SHADOW_COLUMNS if spec.table == table)


def convert(spec: ShadowColumn, value) -> Decimal | None:
    """The shadow value for a Float value: the one conversion rule that the
    dual write, the backfill and the tests all use (`money.to_decimal`)."""
    return money.to_decimal(value, spec.scale, spec.precision)


# --- dual write ---------------------------------------------------------------

def _scalar_default(mapper, column: str):
    """The Python-side scalar default of a Float column (e.g. `commission`
    defaults to 0.0), which SQLAlchemy applies only after `before_insert`."""
    default = mapper.columns[column].default
    if default is not None and getattr(default, "is_scalar", False):
        return default.arg
    return None


def sync_shadows(mapper, target, specs: Sequence[ShadowColumn], *, inserting: bool) -> None:
    """Set each shadow attribute of `target` from its Float attribute.

    On insert every shadow is computed. On update a shadow is recomputed when
    its Float changed, and also (healing) when both attributes are already
    loaded and the shadow is wrong or NULL; an attribute is assigned only when
    its value really differs, so an update with no net change stays a no-op.
    The update path reads `state.dict`, never a plain attribute, so it cannot
    trigger a lazy load (an extra SELECT per row) from inside the flush."""
    state = inspect(target)
    loaded = state.dict
    for spec in specs:
        if inserting:
            value = loaded.get(spec.float_col)
            if value is None:
                value = _scalar_default(mapper, spec.float_col)
        else:
            changed = state.attrs[spec.float_col].history.has_changes()
            if not changed and not (spec.float_col in loaded and spec.numeric_col in loaded):
                continue  # untouched and not loaded: nothing to do, nothing to load
            value = loaded.get(spec.float_col)
            if value is None and not changed and loaded.get(spec.numeric_col) is None:
                continue
        shadow = convert(spec, value)
        if shadow is None and value is not None:
            logger.warning(
                "money_numeric: %s.%s=%r does not fit Numeric(%d,%d); shadow left NULL",
                spec.table, spec.float_col, value, spec.precision, spec.scale,
            )
        # A shadow that is not loaded (expired) is written blind: comparing it
        # would need the very load this function avoids.
        if spec.numeric_col not in loaded or loaded[spec.numeric_col] != shadow:
            setattr(target, spec.numeric_col, shadow)


_installed = False


def install_dual_write(base) -> None:
    """Register the insert/update hooks on every model that owns shadow
    columns. Called once from `models.py` after all classes exist."""
    global _installed
    if _installed:
        return
    by_table = {mapper.class_.__tablename__: mapper.class_
                for mapper in base.registry.mappers
                if hasattr(mapper.class_, "__tablename__")}
    for table in TABLES:
        model = by_table[table]
        specs = columns_for(table)

        def before_insert(mapper, _connection, target, _specs=specs):
            sync_shadows(mapper, target, _specs, inserting=True)

        def before_update(mapper, _connection, target, _specs=specs):
            sync_shadows(mapper, target, _specs, inserting=False)

        event.listen(model, "before_insert", before_insert)
        event.listen(model, "before_update", before_update)
    _installed = True


# --- operator tools: backfill and mismatch finder -------------------------------

_JOB_CONTEXT = "SELECT set_config('portfyl.job_context', :v, true)"
_WORKSPACE_CONTEXT = "SELECT set_config('portfyl.workspace_id', :v, true)"


def _is_postgres(connection: Connection) -> bool:
    return connection.dialect.name == "postgresql"


def _workspace_ids(connection: Connection) -> list[UUID | None]:
    """Every workspace, archived ones included (their rows hold money too).
    Under forced RLS the enumeration needs `portfyl.job_context` (migration
    0003), exactly as the background jobs do. On a non-RLS database (the fast
    suite) the single `None` entry means "no workspace filter"."""
    if not _is_postgres(connection):
        return [None]
    connection.execute(text(_JOB_CONTEXT), {"v": "true"})
    try:
        rows = connection.execute(text("SELECT id FROM workspaces ORDER BY id")).all()
    finally:
        connection.execute(text(_JOB_CONTEXT), {"v": ""})
    return [row[0] for row in rows]


def _quote(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def backfill(
    engine: Engine,
    *,
    tables: Iterable[str] | None = None,
    batch_size: int = 500,
    overwrite: bool = False,
) -> dict[str, int]:
    """Fill the shadow columns of rows written before the dual write existed.

    Safe to run at any time, repeatedly, and while the app is serving:

    * each batch is its own short transaction (`batch_size` rows, key-set
      paginated by `id`), never one long lock on a hot table;
    * it touches a row only when a shadow is NULL while its Float is set (with
      `overwrite=True`: also when they disagree), so a second run changes
      nothing and rows the dual write already filled are skipped;
    * values come from `convert`, the same function as the dual write;
    * it works under forced RLS: it sets `portfyl.workspace_id` per workspace
      in every batch transaction, so it needs no BYPASSRLS role. Run it with
      the migration-owner credential, not the restricted runtime one.

    Returns `{table: rows_updated}`."""
    if batch_size < 1:
        raise ValueError("batch_size must be >= 1")
    selected = list(tables) if tables is not None else list(TABLES)
    unknown = set(selected) - set(TABLES)
    if unknown:
        raise ValueError(f"no shadow columns for: {', '.join(sorted(unknown))}")
    updated: dict[str, int] = {table: 0 for table in selected}
    with engine.connect() as connection:
        if not _is_postgres(connection):
            raise RuntimeError("backfill needs PostgreSQL (numeric binds and RLS)")
        workspaces = _workspace_ids(connection)
        connection.rollback()
    for table in selected:
        specs = columns_for(table)
        for workspace_id in workspaces:
            updated[table] += _backfill_table(
                engine, table, specs, workspace_id, batch_size, overwrite,
            )
    return updated


def _backfill_table(engine, table, specs, workspace_id, batch_size, overwrite) -> int:
    select_cols = ", ".join(_quote(c) for s in specs for c in (s.float_col, s.numeric_col))
    scope = "" if workspace_id is None else " AND workspace_id = CAST(:ws AS uuid)"
    total = 0
    last_id = 0
    while True:
        with engine.begin() as connection:
            if workspace_id is not None:
                connection.execute(text(_WORKSPACE_CONTEXT), {"v": str(workspace_id)})
            params = {"after": last_id, "n": batch_size}
            if workspace_id is not None:
                params["ws"] = str(workspace_id)
            rows = connection.execute(
                text(f"SELECT id, {select_cols} FROM {_quote(table)} "
                     f"WHERE id > :after{scope} ORDER BY id LIMIT :n"),
                params,
            ).all()
            if not rows:
                return total
            grouped: dict[tuple[str, ...], list[dict]] = {}
            for row in rows:
                values = row._mapping
                changes = {}
                for spec in specs:
                    float_value = values[spec.float_col]
                    current = values[spec.numeric_col]
                    if float_value is None:
                        continue
                    wanted = convert(spec, float_value)
                    if wanted is None:
                        continue
                    if current is None or (overwrite and current != wanted):
                        changes[spec.numeric_col] = wanted
                if changes:
                    grouped.setdefault(tuple(changes), []).append({**changes, "id": values["id"]})
            for columns, params_list in grouped.items():
                assignments = ", ".join(f"{_quote(c)} = :{c}" for c in columns)
                connection.execute(
                    text(f"UPDATE {_quote(table)} SET {assignments} WHERE id = :id"),
                    params_list,
                )
                total += len(params_list)
            last_id = rows[-1]._mapping["id"]


@dataclass(frozen=True)
class Mismatch:
    table: str
    column: str
    rows: int
    sample_ids: tuple[int, ...]


def mismatch_predicate(spec: ShadowColumn) -> str:
    """SQL (PostgreSQL) that is true for a row whose shadow does not agree with
    its Float: exactly one of them NULL, or the two differ by more than half a
    unit in the last place of the shadow's scale (PostgreSQL casts a double to
    numeric through 15 significant digits, hence the tiny relative allowance)."""
    f, n = _quote(spec.float_col), _quote(spec.numeric_col)
    half_ulp = f"0.5 * (10::numeric ^ (-{spec.scale}))"
    return (
        f"(({f} IS NULL) <> ({n} IS NULL)"
        f" OR ({f} IS NOT NULL AND {n} IS NOT NULL"
        f" AND abs({n} - {f}::numeric) > {half_ulp} + abs({f}::numeric) * 1e-14))"
    )


def find_mismatches(
    engine: Engine,
    *,
    tables: Iterable[str] | None = None,
    sample: int = 5,
) -> list[Mismatch]:
    """Every (table, column) where some row's shadow disagrees with its Float.
    An empty list is the gate that lets wave 2 (switch reads) and wave 3 (drop
    the Float columns) proceed. PostgreSQL only. Runs per workspace under
    forced RLS like `backfill`."""
    selected = list(tables) if tables is not None else list(TABLES)
    found: list[Mismatch] = []
    with engine.connect() as connection:
        if not _is_postgres(connection):
            raise RuntimeError("find_mismatches needs PostgreSQL (numeric casts and RLS)")
        workspaces = _workspace_ids(connection)
        connection.rollback()
    for table in selected:
        for spec in columns_for(table):
            count = 0
            ids: list[int] = []
            predicate = mismatch_predicate(spec)
            for workspace_id in workspaces:
                # The explicit workspace filter matters on a credential that
                # bypasses RLS: without it every workspace pass would count all rows.
                where = f"workspace_id = CAST(:ws AS uuid) AND {predicate}"
                with engine.begin() as connection:
                    connection.execute(text(_WORKSPACE_CONTEXT), {"v": str(workspace_id)})
                    count += connection.execute(
                        text(f"SELECT count(*) FROM {_quote(table)} WHERE {where}"),
                        {"ws": str(workspace_id)},
                    ).scalar_one()
                    if len(ids) < sample and count:
                        ids += [r[0] for r in connection.execute(
                            text(f"SELECT id FROM {_quote(table)} WHERE {where} "
                                 f"ORDER BY id LIMIT :n"),
                            {"ws": str(workspace_id), "n": sample - len(ids)})]
            if count:
                found.append(Mismatch(table, spec.float_col, count, tuple(ids)))
    return found
