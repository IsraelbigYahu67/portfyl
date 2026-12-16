"""CHECK constraint: the five float ledger numbers of `transactions` are finite.

Plan 2026-10-14 code-review-fixes, task C1 (finding N5). One NaN or Infinity in
`transactions` breaks every holdings/summary calculation over the portfolio, so
the database refuses them as a last line of defence. The application rejects
them first (`schemas.py`, `money.require_finite_ledger_row`, the importers),
so this constraint is not meant to be reachable from the UI.

`ck_transactions_finite_numbers`: `shares` and `price` (NOT NULL) and the
nullable `amount`, `cash_amount`, `fx_to_czk` are none of NaN, +Infinity,
-Infinity. In PostgreSQL `'NaN'::float8 = 'NaN'::float8` is true, so `NOT IN`
catches NaN too; a NULL passes a CHECK, which is what the nullable columns need.

Live-table safety (Cloud Run runs old and new instances while this applies):

* Step 1, in the migration transaction: `ADD CONSTRAINT ... NOT VALID` with a
  `lock_timeout`. It is a catalog-only change (no scan) but needs a brief
  ACCESS EXCLUSIVE lock, so it gives up instead of queueing behind a long
  transaction. From that moment every new write is checked; valid writes of old
  instances still pass, a NaN is refused (which is what we want).
* Step 2, in its own transaction (`autocommit_block`): `VALIDATE CONSTRAINT`
  scans the existing rows holding only SHARE UPDATE EXCLUSIVE, so reads and
  writes continue. Running it in the same transaction as step 1 would keep the
  ACCESS EXCLUSIVE lock for the whole scan.
* If validation finds a bad row the migration fails and the version stays
  0036. The constraint then exists as NOT VALID (still protecting new writes);
  step 1 is idempotent, so after the owner fixes the rows the migration can be
  run again. Production was checked on 2026-12-13: 0 such rows.

Only the five Float columns are covered. The `<column>_num` Numeric shadow
columns from 0035 get no constraint: they are written only by
`money.to_decimal`, which returns NULL for NaN/Infinity (see
`docs/operations/money-numeric-migration.md`), and wave 3 of the Numeric
migration will carry an equivalent check when it promotes them. The constraint
is not declared in `models.py` (the SQLite fast suite cannot run the
PostgreSQL form), same pattern as the partial index in 0015.

Downgrade drops the constraint.

Revision ID: 0037_transactions_finite_numbers
Revises: 0036_w10_notifications_feedback
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op


revision: str = "0037_transactions_finite_numbers"
down_revision: Union[str, Sequence[str], None] = "0036_w10_notifications_feedback"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_CONSTRAINT = "ck_transactions_finite_numbers"
_NON_FINITE = "('NaN'::float8, 'Infinity'::float8, '-Infinity'::float8)"
_CONDITION = (
    f"shares NOT IN {_NON_FINITE} AND price NOT IN {_NON_FINITE}"
    f" AND (amount IS NULL OR amount NOT IN {_NON_FINITE})"
    f" AND (cash_amount IS NULL OR cash_amount NOT IN {_NON_FINITE})"
    f" AND (fx_to_czk IS NULL OR fx_to_czk NOT IN {_NON_FINITE})"
)


def upgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '10s'")
    # Idempotent: a previous run may have added the constraint and then failed
    # on validation (bad rows); ADD CONSTRAINT has no IF NOT EXISTS.
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                WHERE conname = '{_CONSTRAINT}'
                  AND conrelid = 'public.transactions'::regclass
            ) THEN
                ALTER TABLE transactions
                    ADD CONSTRAINT {_CONSTRAINT} CHECK ({_CONDITION}) NOT VALID;
            END IF;
        END
        $$
        """
    )
    with op.get_context().autocommit_block():
        op.execute(f"ALTER TABLE transactions VALIDATE CONSTRAINT {_CONSTRAINT}")


def downgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '10s'")
    op.execute(f"ALTER TABLE transactions DROP CONSTRAINT IF EXISTS {_CONSTRAINT}")
