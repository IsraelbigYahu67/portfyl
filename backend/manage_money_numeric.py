"""Operator CLI for the Float -> Numeric money migration (plan W4 item 82).

    python manage_money_numeric.py backfill [--table T ...] [--batch-size N] [--overwrite]
    python manage_money_numeric.py check [--table T ...]

Run it with the migration-owner `DATABASE_URL` (normally a one-off Cloud Run
Job, like `manage_beta.py`), never the restricted runtime credential: the
runtime role is fine for RLS, but only the owner credential is meant for
operator work. Neither command is exposed over HTTP.

`backfill` fills shadow columns of rows written before the dual write
existed; it is batched, re-runnable and safe while the app serves traffic.
`check` prints every column whose shadow disagrees with its Float and exits 1
if there is any: zero output and exit 0 is the gate for waves 2 and 3
(`docs/operations/money-numeric-migration.md`).
"""

from __future__ import annotations

import argparse
import sys

import money_numeric
from database import engine


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("backfill", "check"):
        sub = commands.add_parser(name)
        sub.add_argument("--table", action="append", choices=money_numeric.TABLES,
                         help="limit to this table (repeatable); default: all")
        if name == "backfill":
            sub.add_argument("--batch-size", type=int, default=500)
            sub.add_argument("--overwrite", action="store_true",
                             help="also rewrite shadows that disagree with their Float")
    args = parser.parse_args(argv)

    if args.command == "backfill":
        counts = money_numeric.backfill(
            engine, tables=args.table, batch_size=args.batch_size, overwrite=args.overwrite,
        )
        for table, rows in counts.items():
            print(f"{table}: {rows} rows updated")
        return 0

    mismatches = money_numeric.find_mismatches(engine, tables=args.table)
    for item in mismatches:
        print(f"MISMATCH {item.table}.{item.column}: {item.rows} rows, e.g. ids {list(item.sample_ids)}")
    if not mismatches:
        print("OK: every shadow column agrees with its Float column")
    return 1 if mismatches else 0


if __name__ == "__main__":
    sys.exit(main())
