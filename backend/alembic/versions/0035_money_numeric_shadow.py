"""Money Float -> Numeric, wave 1 (expand): nullable shadow `<column>_num` columns.

Plan W4 item 82 (`docs/operations/money-numeric-migration.md` has the column
decisions and the order of waves 2 and 3). This migration only ADDS 36 nullable
`Numeric` columns next to the existing `Float` ones:

* `ADD COLUMN ... NULL` with no default is a catalog-only change on
  PostgreSQL 11+ (no table rewrite, no scan), so it is safe on the hot
  `transactions` table. `lock_timeout` makes it give up instead of queueing
  behind a long transaction and blocking every query behind itself.
* Nothing is dropped, retyped or made NOT NULL. The Float columns stay
  authoritative and every read still uses them.
* RLS and grants need no change: policies are per row, and the runtime role's
  table-level SELECT/INSERT/UPDATE (0002, 0014, 0020) cover new columns.
* Existing rows keep NULL shadows until the operator runs
  `python manage_money_numeric.py backfill` (a batched, re-runnable tool, NOT
  part of this transaction: it would hold locks on large tables). Old
  instances that still run the previous code keep working, they just leave the
  shadows NULL, and the backfill fills those too.

The column list is deliberately a literal copy of
`money_numeric.SHADOW_COLUMNS` (a migration must not change when app code
does); `tests/test_money_numeric.py` fails if the two ever differ.

Downgrade drops only the shadow columns, which hold nothing the Float columns
do not.

Revision ID: 0035_money_numeric_shadow
Revises: 0034_retention_grants
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0035_money_numeric_shadow"
down_revision: Union[str, Sequence[str], None] = "0034_retention_grants"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (table, float column, precision, scale); the new column is "<float column>_num".
_SHADOWS: tuple[tuple[str, str, int, int], ...] = (
    ("transactions", "shares", 24, 10),
    ("transactions", "price", 24, 10),
    ("transactions", "amount", 24, 6),
    ("transactions", "cash_amount", 24, 6),
    ("transactions", "fx_to_czk", 24, 12),
    ("options_trades", "strike", 24, 10),
    ("options_trades", "open_price", 24, 10),
    ("options_trades", "close_price", 24, 10),
    ("options_trades", "pnl", 24, 6),
    ("options_trades", "commission", 24, 6),
    ("options_trades", "fx_to_czk", 24, 12),
    ("broker_balances", "cash", 24, 6),
    ("broker_balances", "stock", 24, 6),
    ("broker_balances", "options_value", 24, 6),
    ("broker_balances", "net_liquidation", 24, 6),
    ("broker_balances", "cash_available", 24, 6),
    ("broker_balances", "cash_in_pies", 24, 6),
    ("broker_balances", "cash_reserved", 24, 6),
    ("broker_balances", "stock_total_cost", 24, 6),
    ("broker_balances", "stock_unrealized_pnl", 24, 6),
    ("broker_balances", "broker_realized_pnl", 24, 6),
    ("broker_positions", "quantity", 24, 10),
    ("broker_positions", "pie_quantity", 24, 10),
    ("broker_positions", "avg_price", 24, 10),
    ("broker_positions", "current_price", 24, 10),
    ("broker_positions", "ppl", 24, 6),
    ("broker_positions", "fx_ppl", 24, 6),
    ("polymarket_positions", "size", 24, 10),
    ("polymarket_positions", "avg_price", 24, 10),
    ("polymarket_positions", "current_price", 24, 10),
    ("polymarket_positions", "resolved_price", 24, 10),
    ("polymarket_positions", "pnl", 24, 6),
    ("broker_corporate_action_applications", "shares_before", 24, 10),
    ("broker_corporate_action_applications", "shares_after", 24, 10),
    ("broker_corporate_action_applications", "price_before", 24, 10),
    ("broker_corporate_action_applications", "price_after", 24, 10),
)


def upgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '10s'")
    for table, column, precision, scale in _SHADOWS:
        op.add_column(
            table,
            sa.Column(f"{column}_num", sa.Numeric(precision, scale), nullable=True),
        )


def downgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '10s'")
    for table, column, _precision, _scale in reversed(_SHADOWS):
        op.drop_column(table, f"{column}_num")
