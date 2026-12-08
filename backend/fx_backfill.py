"""Fill `fx_to_czk` on ledger rows that were stored without a rate.

A file import must not wait on Yahoo for as long as Yahoo takes: the commit
asks for the missing rates within a small budget (`fx.fetch_fx_bounded`) and,
when Yahoo is slow or has nothing yet, stores the row with `fx_to_czk` empty.
Until this pass completes it, such a row is valued at today's rate when read
(`money.py`, "Value at today's rate on read"). This is the "fill later" half of
"fill on write": it runs inside the hourly `broker_backfill` job (cloud
scheduler endpoint and the local poller), one workspace at a time.

Rules:

* Only rows with no usable rate (`NULL` or `0`) are touched, and only their
  `fx_to_czk`; a rate already on a row (exact from the export) is never
  replaced. Nothing else on the row changes, so no dedup key is affected; an
  import's live 24-hour undo point is re-based onto the filled data
  (`import_undo.undo_points_at_rest` / `rebase_undo_after`) so the undo stays
  available, and the fill takes the workspace ledger lock like every other
  ledger write.
* One lookup per `(currency, date)` pair, at most `PORTFYL_FX_BACKFILL_MAX_PAIRS`
  (default 200) pairs per workspace and pass; the lookup is bounded by the
  pass's shared deadline (`PORTFYL_FX_BACKFILL_BUDGET_SECONDS`, default 60 s for
  the whole job run), so a stalled Yahoo cannot stretch the job.
* A pair that Yahoo could not resolve is not asked again for 6 hours (per
  process), so an exotic currency or a date before Yahoo's history does not
  burn the budget every hour.
* Never raises: a failure is logged and the next hourly pass tries again.
"""
from __future__ import annotations

import logging
import os
import time
from datetime import date
from typing import Mapping
from uuid import UUID

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session

import fx
import money
from cache import BoundedTTLCache
from import_undo import rebase_undo_after, undo_points_at_rest
from ledger_mutation import acquire_workspace_ledger_lock
from models import Transaction

logger = logging.getLogger("portfyl.fx_backfill")

MAX_PAIRS_ENV = "PORTFYL_FX_BACKFILL_MAX_PAIRS"
BUDGET_ENV = "PORTFYL_FX_BACKFILL_BUDGET_SECONDS"
DEFAULT_MAX_PAIRS = 200
DEFAULT_BUDGET_SECONDS = 60.0
RETRY_AFTER_SECONDS = 6 * 3600.0

# (normalized currency, date) -> True while the pair is parked after a miss.
_unresolved: BoundedTTLCache = BoundedTTLCache(4096, ttl=RETRY_AFTER_SECONDS)


def _positive_number(env: Mapping[str, str], name: str, default: float) -> float:
    raw = (env.get(name) or "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError:
        value = 0.0
    if not value > 0:
        logger.warning("%s is not a positive number; using %s", name, default)
        return default
    return value


def max_pairs(env: Mapping[str, str] | None = None) -> int:
    return int(_positive_number(os.environ if env is None else env, MAX_PAIRS_ENV, DEFAULT_MAX_PAIRS))


def budget_seconds(env: Mapping[str, str] | None = None) -> float:
    return _positive_number(os.environ if env is None else env, BUDGET_ENV, DEFAULT_BUDGET_SECONDS)


def forget_unresolved() -> None:
    """Clear the parked pairs. For tests."""
    _unresolved.clear()


def _missing_rate():
    return or_(Transaction.fx_to_czk.is_(None), Transaction.fx_to_czk == 0)


def _pending_pairs(db: Session, workspace_id: UUID) -> list[tuple[str, date]]:
    rows = db.execute(
        select(Transaction.currency, Transaction.date)
        .where(Transaction.workspace_id == workspace_id, _missing_rate(),
               Transaction.currency.is_not(None))
        .distinct()
        .order_by(Transaction.date.desc(), Transaction.currency)
    ).all()
    return [(currency, day) for currency, day in rows]


def fill_missing_rates(
    db: Session,
    workspace_id: UUID,
    *,
    deadline: float | None = None,
    limit: int | None = None,
) -> dict:
    """Complete the empty `fx_to_czk` of one workspace's ledger rows.

    Plain `def` (database work plus a bounded Yahoo wait): async callers run
    it with `asyncio.to_thread`, never on the event loop.

    `deadline` is a `time.monotonic()` value shared by the whole job run
    (default: `budget_seconds()` from now). Returns
    `{"workspace_id", "pairs", "filled_rows"}`; never raises.
    """
    from jobs import _set_job_workspace_context  # lazy: jobs imports this module

    result = {"workspace_id": str(workspace_id), "pairs": 0, "filled_rows": 0}
    try:
        if deadline is None:
            deadline = time.monotonic() + budget_seconds()
        _set_job_workspace_context(db, workspace_id)
        pending = _pending_pairs(db, workspace_id)
        db.commit()  # end the read transaction before the outbound call
        wanted: list[tuple[str, date]] = []
        for currency, day in pending:
            if _unresolved.get((fx.normalize_currency(currency), day)) is not None:
                continue
            wanted.append((currency, day))
            if len(wanted) >= (limit if limit is not None else max_pairs()):
                break
        remaining = deadline - time.monotonic()
        if not wanted or remaining <= 0:
            return result

        failures: list[str] = []
        rates = fx.fetch_fx_bounded(wanted, budget_seconds=remaining, failures=failures)
        result["pairs"] = len(wanted)
        if failures:
            return result  # Yahoo did not answer: nothing is known, try again next pass

        resolved: list[tuple[str, date, float]] = []
        for currency, day in wanted:
            normalized = fx.normalize_currency(currency)
            rate = money.lookup_fx(rates, normalized, day)
            if rate:
                resolved.append((currency, day, rate))
            else:
                _unresolved.set((normalized, day), True)
        if not resolved:
            return result

        _set_job_workspace_context(db, workspace_id)
        # Same lock as import commit/undo and manual edits, so this cannot
        # interleave with them; held until the commit below.
        acquire_workspace_ledger_lock(db, workspace_id)
        # The import's 24-hour undo is only offered while the data still equals
        # what the import left. Filling a rate is not a change the user made, so
        # an undo point that is at rest now is re-based onto the filled data.
        at_rest = undo_points_at_rest(db, workspace_id)
        filled = 0
        for currency, day, rate in resolved:
            outcome = db.execute(
                update(Transaction)
                .where(Transaction.workspace_id == workspace_id,
                       Transaction.currency == currency,
                       Transaction.date == day,
                       _missing_rate())
                # A Core UPDATE bypasses the mapper's dual-write hook, so the Numeric
                # shadow of the rate is written here, with the same conversion
                # (FX = Numeric(24, 12), see money_numeric.py).
                .values(fx_to_czk=rate, fx_to_czk_num=money.to_decimal(rate, 12, 24))
                .execution_options(synchronize_session=False)
            )
            filled += outcome.rowcount or 0
        if filled:
            db.flush()
            for portfolio in at_rest:
                rebase_undo_after(db, portfolio)
        db.commit()
        result["filled_rows"] = filled
        if filled:
            logger.info("fx fill: workspace=%s pairs=%d rows=%d", workspace_id, len(wanted), filled)
    except Exception:
        logger.warning("fx fill failed for workspace %s; the next pass retries", workspace_id,
                       exc_info=True)
        try:
            db.rollback()
        except Exception:
            pass
    return result
