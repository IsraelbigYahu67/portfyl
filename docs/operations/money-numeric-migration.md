# Money columns: Float to Numeric (plan W4 item 82)

Money, quantities, prices and FX rates are stored as binary `Float`
(PostgreSQL `double precision`). `0.1 + 0.2` is not `0.3`, so sums and
round-trips can drift in the last digits. The fix is `Numeric` columns,
done as **expand, migrate, contract** in three waves so that no deploy ever
needs the old and the new code to agree on a column type at the same moment.

| Wave | What | Status |
| --- | --- | --- |
| 1 | New nullable shadow columns `<column>_num`, dual write, backfill, mismatch finder | **built** (migration `0035_money_numeric_shadow`) |
| 2 | Switch every read to the `_num` columns (writes stay dual) | not started |
| 3 | Stop writing Float, relax the Float columns, finally drop them | not started |

Nothing in wave 1 changes what any screen, report or export shows: the Float
column stays authoritative and every read still uses it.

## Which columns get a shadow

The rule: a column gets a `Numeric` shadow when it holds a stored **amount,
price, quantity or FX rate** that is added, multiplied or compared in ledger
arithmetic, so binary rounding can show up in a total. Percentages and
user-entered alert thresholds stay `Float`.

Four families, each with the precision the data needs:

| Family | `Numeric` | Why this size |
| --- | --- | --- |
| amount | `(24, 6)` | 18 integer digits. 6 places is `money.PRECISE_DP`, the precision of ledger amounts and dedup keys; settled cash is rounded to 2 (`round_money`), provider balances arrive with 2 to 4. |
| price | `(24, 10)` | File imports store prices unrounded and sub-cent instruments have 6 to 8 places; 10 places is far below float noise, so nothing real is cut. |
| qty | `(24, 10)` | Fractional shares: `money.QTY_DP` is 8, plus 2 places of headroom. |
| fx | `(24, 12)` | `fx_to_czk` is often `1 / exchange_rate`, never a short decimal, and small-unit currencies have rates near 0.001 (IDR, VND), so the scale is high enough to keep 9 significant digits there. 12 integer digits cover crypto. |

Conversion (`money.to_decimal`): the float is read through its shortest
round-trip text (`Decimal(repr(x))`, so `0.1` is exactly `0.1`), rounded
half-even to the column's scale. NaN, infinity or a value too large for the
column gives NULL (logged); the Float write is never blocked, and the
mismatch finder reports such a row.

### Shadowed columns (36)

| Table | Column (all `<column>_num`) | Family |
| --- | --- | --- |
| `transactions` | `shares` | qty |
| | `price` | price |
| | `amount`, `cash_amount` | amount |
| | `fx_to_czk` | fx |
| `options_trades` | `strike`, `open_price`, `close_price` | price |
| | `pnl`, `commission` | amount |
| | `fx_to_czk` | fx |
| `broker_balances` | `cash`, `stock`, `options_value`, `net_liquidation`, `cash_available`, `cash_in_pies`, `cash_reserved`, `stock_total_cost`, `stock_unrealized_pnl`, `broker_realized_pnl` | amount |
| `broker_positions` | `quantity`, `pie_quantity` | qty |
| | `avg_price`, `current_price` | price |
| | `ppl`, `fx_ppl` | amount |
| `polymarket_positions` | `size` | qty |
| | `avg_price`, `current_price`, `resolved_price` | price |
| | `pnl` | amount |
| `broker_corporate_action_applications` | `shares_before`, `shares_after` | qty |
| | `price_before`, `price_after` | price |

Cash entries, deposits, withdrawals, interest and dividends are all
`transactions` rows, so the first block covers them. There is no separate
snapshot table with a Float column.

### Float columns deliberately left alone (4)

| Table.column | Why |
| --- | --- |
| `benchmark_components.weight` | A percentage weight of a benchmark basket, normalised at read time; not ledger money. |
| `cash_interest_rates.annual_rate` | A user-entered percentage; the interest it produces is computed and not stored. |
| `price_alerts.target_price`, `.triggered_price` | A user-entered threshold compared with a live quote (itself a float); never summed or stored as a ledger value. |

`tests/test_money_numeric.py` fails when a new `Float` column appears that is
in neither list, so the decision cannot be skipped silently.

## Wave 1 (built)

Pieces, all in `backend/`:

* `alembic/versions/0035_money_numeric_shadow.py`: `ADD COLUMN ... NULL`, no
  default. On PostgreSQL 11+ that is a catalog-only change (no rewrite, no
  scan), so it is safe on the hot `transactions` table; it runs with
  `lock_timeout = 10s` so it fails fast instead of queueing behind a long
  transaction. RLS and grants need no change: the policies are per row and the
  runtime role's table-level `SELECT, INSERT, UPDATE` (0002, 0014, 0020) cover
  new columns. Downgrade drops only the shadows.
* `money_numeric.py`: the registry (`SHADOW_COLUMNS`), the dual write, the
  backfill and the mismatch finder.
* `manage_money_numeric.py`: operator CLI (`backfill`, `check`).
* `models.py`: the `<column>_num` attributes and the hook registration.

**Dual write** is one SQLAlchemy mapper event (`before_insert` and
`before_update`) per model, not edits at the ~30 write sites. Every write to the
six tables goes through the ORM (imports, undo, T212/IBKR/eToro sync,
manual entry, the SQLite migration), and a fast-suite test scans the code base
for `bulk_*`, Core `insert()/update()` and raw SQL against these tables so a
future bypass fails CI. The hook also (a) mirrors a Python-side scalar default
(`commission` defaults to `0.0`, applied only after `before_insert`), (b)
recomputes a shadow only when its Float changed and otherwise only when the
shadow is wrong or NULL, so an update with no net change stays a no-op, and
(c) heals shadows that the previous release left NULL whenever the row is next
saved. A database trigger was rejected: it would need its own migration that
wave 3 must drop and the fast suite could not exercise it.

**Backfill** (`python manage_money_numeric.py backfill`): fills shadows of
rows that existed before the dual write.

* Batched (`--batch-size`, default 500 rows), each batch its own short
  transaction, key-set paginated by `id`; never one long lock.
* Idempotent: touches a row only where a shadow is NULL while its Float is
  set; a second run updates 0 rows. `--overwrite` additionally rewrites a
  shadow that disagrees with its Float (repair).
* Uses the same conversion function as the dual write.
* Works under forced RLS: it enumerates workspaces through
  `portfyl.job_context` (migration 0003) and sets `portfyl.workspace_id` per
  batch, plus an explicit `workspace_id` filter so it is also correct on a
  credential that bypasses RLS. Run it with the migration-owner
  `DATABASE_URL`, like `manage_beta.py`, never from the HTTP app.
* Rows whose Float does not fit the column are skipped (never loop) and stay
  reported by `check`.

**Mismatch finder** (`python manage_money_numeric.py check`, exit code 1 on
any mismatch): per column, counts rows where exactly one of Float/shadow is
NULL, or where they differ by more than half a unit of the shadow's last
place (plus a `1e-14` relative allowance, because PostgreSQL casts a double to
numeric through 15 significant digits). The SQL for one column, for a manual
look in the Neon console (run it with the workspace set, or as a role that
bypasses RLS):

```sql
SELECT count(*) FROM transactions
WHERE (price IS NULL) <> (price_num IS NULL)
   OR (price IS NOT NULL AND price_num IS NOT NULL
       AND abs(price_num - price::numeric) > 0.5 * (10::numeric ^ (-10)) + abs(price::numeric) * 1e-14);
```

### Deploy order for wave 1

1. Merge, build the image.
2. Run the migration Job (`deploy/run-migrations.ps1`) **before** the service
   deploy, as always: `0035` only adds nullable columns, so the old revision
   keeps serving.
3. Deploy the service. From now on every insert/update fills the shadows.
4. Run the backfill once (one-off Cloud Run Job with the migration `DATABASE_URL`
   secret, command `python manage_money_numeric.py backfill`).
5. Wait until no instance of an older revision is serving (they leave shadows
   NULL), run the backfill again, then `python manage_money_numeric.py check`.
   Zero output and exit code 0 is the gate for wave 2.

Wave 1 on the local edition: the same migration runs with
`alembic upgrade head`, then `python manage_money_numeric.py backfill` once.

## Wave 2: switch reads (not built)

Goal: every read of a money column uses `<column>_num`; writes stay dual so a
rollback to the previous release is still safe.

* Gate before deploying: `check` is clean, and again right after the deploy.
* One release, no migration. Put the switch behind one flag (for example
  `PORTFYL_MONEY_READ_NUMERIC`, default off) so rolling back is a config
  change, not a redeploy. Read at the ORM boundary (for example a
  `hybrid_property` or a helper that returns `float(row.price_num)`), so
  analytics, FX and import code keep working on floats first; mixing `Decimal`
  and `float` raises `TypeError`, so a bulk switch to Decimal arithmetic is a
  separate, later step. Storage is then exact; computation precision is
  unchanged until that step.
* Add a parity test that runs the analytics and portfolio endpoints on the
  seeded Alice/Bob data with the flag off and on and compares the responses.
* Leave the flag on for at least one full release cycle with `check` clean
  before wave 3.

## Wave 3: stop writing Float, then drop it (not built)

Three separate releases, in this order; never combine them.

1. **Relax** (expand, migration `0038`; 0036 is taken by W10, 0037 by the finite-number CHECK of the code-review plan C1): `DROP NOT NULL` on the Float columns
   that have it (`transactions.shares/price`, `options_trades.strike/open_price`,
   `broker_positions.quantity/avg_price`, `polymarket_positions.size/avg_price`,
   `broker_corporate_action_applications.*`). Add
   `CHECK (<col>_num IS NOT NULL) NOT VALID`, then `VALIDATE CONSTRAINT`, for
   the columns that were NOT NULL, instead of a locking `SET NOT NULL`.
   Backward compatible: old code still writes both.
   Migration `0037` put `ck_transactions_finite_numbers` (NaN/Infinity refused) on the five
   Float columns of `transactions`; step 3 drops those columns and PostgreSQL drops the
   constraint with them, so step 1 must first add the equivalent check on the `_num` columns
   (`<col>_num <> 'NaN'::numeric`; Numeric cannot hold Infinity), `NOT VALID` then `VALIDATE`.
2. **Stop writing Float** (code only): the model attribute keeps its name but
   maps to the new column, `price = Column("price_num", Numeric(24, 10))`, so
   call sites do not change and no column is renamed while old instances run.
   The Float columns are no longer written and stay readable for a rollback.
   Gate: `check` clean before; after at least one release cycle, no reader of
   the Float columns (grep plus a `pg_stat_statements` look).
3. **Contract** (destructive, explicit owner approval, take a Neon branch /
   PITR point first): migration `0039` drops the Float columns. It is the only
   step that cannot be undone by a rollback; do it only after step 2 has run in
   production with no incident. Renaming `<column>_num` back to the original
   name is optional and not recommended (a rename breaks any instance still
   running the previous release); keeping `price_num` is fine.

Order across waves: 1 -> (gate: `check` clean) -> 2 -> (gate: one cycle, flag
on, `check` clean) -> 3.1 -> 3.2 -> (gate: one cycle) -> 3.3.

## Risks and notes

* An older instance writing during step 3 of the wave-1 deploy leaves NULL
  shadows; that is why the backfill is repeated once the old revision is gone.
* The dual write adds up to a few `Numeric` assignments per ORM write; the
  cost is negligible next to the existing per-row flush.
* `0035` assumes PostgreSQL 11+ (Neon runs 16). On older versions `ADD COLUMN`
  with no default is still cheap; the only lock needed is the brief catalog one.
* `find_mismatches` and `backfill` are PostgreSQL only (they raise elsewhere);
  the fast SQLite suite covers the dual write and the registry.

## Related

- Architecture: [[Database and migrations]]
- Architecture: [[Portfolio analytics]]
- Architecture: [[Tenancy and RLS]]
