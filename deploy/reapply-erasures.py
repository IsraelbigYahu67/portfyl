"""Repeat account erasures on a restored database.

A Neon point-in-time restore brings back workspaces and users that were erased
after the restore point. Every erasure writes a row to ``erasure_records`` in
the same transaction, so the old production branch still lists them. This
script copies the records with ``erased_at >= --since - 1 hour`` from that branch (the
source, only read) into the recovery branch (the target) and deletes those
workspaces and users there again. Matching is by the internal UUIDs only,
never by e-mail: a restored branch is an exact copy, so the ids are identical.

Without ``--apply`` it only counts (dry run). The target changes happen in one
transaction. Only environment variable *names* are accepted, and the output is
one JSON line with counts: no URL, e-mail or other personal data is printed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import bindparam, create_engine, delete, func, select, text
from sqlalchemy.engine import Connection

BACKEND_ROOT = Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

# models imports database.py, which validates DATABASE_URL at import time; this
# script uses its own *-url-env indirection, so a placeholder satisfies that
# check without ever being connected to (engines are lazy).
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://unused:unused@localhost/unused")

from models import ErasureRecord, User, UsageReservation, Workspace  # noqa: E402

_RECORDS = ErasureRecord.__table__
_WORKSPACES = Workspace.__table__
_USERS = User.__table__
_RESERVATIONS = UsageReservation.__table__

# ``erased_at`` is taken when a deletion starts, before the Stripe teardown, the
# Firebase delete and the commit, so a deletion that began just before the
# restore point can be committed after it and exist in the restored branch.
# Looking this far back catches it; matching by UUID makes extra rows harmless.
SINCE_MARGIN = timedelta(hours=1)


class TargetRoleError(RuntimeError):
    """The target connection cannot see every workspace (forced RLS)."""


class ErasureIncompleteError(RuntimeError):
    """Rows were still present after the delete; the transaction must roll back."""


def _ids(column):
    return column.in_(bindparam("ids", expanding=True))


def _count_existing(target: Connection, table, ids: list) -> int:
    if not ids:
        return 0
    return int(
        target.execute(
            select(func.count()).select_from(table).where(_ids(table.c.id)),
            {"ids": ids},
        ).scalar_one()
    )


def _require_rls_bypass(target: Connection) -> None:
    """On PostgreSQL the target role must bypass the forced RLS on tenant tables.

    ``workspaces`` has forced RLS, ``users`` has none: without BYPASSRLS the
    workspace count and DELETE would see 0 rows while the users DELETE still
    worked, a silent half-erasure. Refuse before anything is written.
    """
    if target.dialect.name != "postgresql":
        return
    allowed = target.execute(
        text("SELECT rolbypassrls OR rolsuper FROM pg_roles WHERE rolname = current_user")
    ).scalar()
    if not allowed:
        raise TargetRoleError(
            "the target database role must be the owner/migration role "
            "(BYPASSRLS or superuser); a runtime role cannot see tenant rows"
        )


def reapply_erasures(
    source: Connection, target: Connection, *, since: datetime, apply: bool
) -> dict[str, int | bool]:
    """Repeat the erasures recorded in ``source`` since ``since`` on ``target``.

    The caller owns the target transaction. With ``apply=False`` nothing is
    written; the counts say what ``apply=True`` would delete. Records are taken
    from ``since - SINCE_MARGIN``. Raises ``TargetRoleError`` (before any write)
    for a PostgreSQL role without BYPASSRLS, and ``ErasureIncompleteError`` when
    rows survive the delete; the caller's transaction then rolls back.
    """
    _require_rls_bypass(target)
    rows = source.execute(
        select(_RECORDS).where(_RECORDS.c.erased_at >= since - SINCE_MARGIN)
    ).mappings().all()
    record_ids = [row["id"] for row in rows]
    workspace_ids = [row["workspace_id"] for row in rows]
    user_ids = [row["user_id"] for row in rows if row["user_id"] is not None]

    workspaces_deleted = _count_existing(target, _WORKSPACES, workspace_ids)
    users_deleted = _count_existing(target, _USERS, user_ids)

    if apply and rows:
        present = set(
            target.execute(
                select(_RECORDS.c.id).where(_ids(_RECORDS.c.id)), {"ids": record_ids}
            ).scalars()
        )
        missing = [dict(row) for row in rows if row["id"] not in present]
        if missing:
            target.execute(_RECORDS.insert(), missing)
        # Reservations are RESTRICT-bound to their counters while both cascade
        # from the workspace; remove them first so PostgreSQL's delete order
        # cannot trip over it.
        target.execute(
            delete(_RESERVATIONS).where(_ids(_RESERVATIONS.c.workspace_id)),
            {"ids": workspace_ids},
        )
        # Every other FK to workspaces.id / users.id is ON DELETE CASCADE or
        # SET NULL (backend/models.py), which erases the rest of the data.
        target.execute(delete(_WORKSPACES).where(_ids(_WORKSPACES.c.id)), {"ids": workspace_ids})
        if user_ids:
            target.execute(delete(_USERS).where(_ids(_USERS.c.id)), {"ids": user_ids})
        if _count_existing(target, _WORKSPACES, workspace_ids) or _count_existing(
            target, _USERS, user_ids
        ):
            raise ErasureIncompleteError(
                "workspaces or users were still present after the delete"
            )

    return {
        "apply": apply,
        "records": len(rows),
        "workspaces_deleted": workspaces_deleted,
        "users_deleted": users_deleted,
    }


def _normalize_url(url: str) -> str:
    normalized = url.strip()
    if normalized.startswith("postgres://"):
        normalized = "postgresql+psycopg://" + normalized.removeprefix("postgres://")
    elif normalized.startswith("postgresql://"):
        normalized = "postgresql+psycopg://" + normalized.removeprefix("postgresql://")
    return normalized


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Repeat account erasures on a restored Portfyl database"
    )
    parser.add_argument(
        "--source-url-env", required=True,
        help="Name of the environment variable holding the OLD production database URL (read only)",
    )
    parser.add_argument(
        "--target-url-env", required=True,
        help="Name of the environment variable holding the restored database URL (changed with --apply)",
    )
    parser.add_argument(
        "--since", required=True,
        help="ISO 8601 time with a time zone (the restore point); erasures at or after it, minus a built-in 1-hour margin, are repeated",
    )
    parser.add_argument(
        "--apply", action="store_true",
        help="Delete in the target. Without it nothing is changed and only counts are printed.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    try:
        since = datetime.fromisoformat(args.since)
    except ValueError:
        print("--since is not an ISO 8601 timestamp", file=sys.stderr)
        return 2
    if since.tzinfo is None:
        print("--since needs a time zone, e.g. 2026-12-06T10:00:00+00:00", file=sys.stderr)
        return 2

    urls = {}
    for label, env_name in (("source", args.source_url_env), ("target", args.target_url_env)):
        value = os.environ.get(env_name)
        if not value:
            print(f"environment variable {env_name} is not set", file=sys.stderr)
            return 2
        urls[label] = _normalize_url(value)
    if urls["source"] == urls["target"]:
        print("source and target must be different databases", file=sys.stderr)
        return 2

    # hide_parameters keeps customer ids and UUIDs out of any traceback.
    source_engine = create_engine(urls["source"], pool_pre_ping=True, hide_parameters=True)
    target_engine = create_engine(urls["target"], pool_pre_ping=True, hide_parameters=True)
    try:
        with source_engine.connect() as source, target_engine.begin() as target:
            result = reapply_erasures(source, target, since=since, apply=args.apply)
    except TargetRoleError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except ErasureIncompleteError as exc:
        print(f"{exc}; the target was rolled back, nothing was changed", file=sys.stderr)
        return 1
    finally:
        source_engine.dispose()
        target_engine.dispose()

    result["since_margin_seconds"] = int(SINCE_MARGIN.total_seconds())
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
