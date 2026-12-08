"""Daily consistency check: the ledger against the broker snapshots (W4 item 86).

Read-only. For every active workspace and each of its portfolios it compares
sums that must agree and counts the disagreements:

* ``position_mismatches``: tickers whose open shares in the transaction ledger
  differ from the broker's position snapshot (``broker_positions``) by more
  than ``POSITION_TOLERANCE`` shares. Only checked when the snapshot is fresh
  (25 h, the rule ``t212_sync.is_snapshot_fresh`` applies to positions; a balance
  carries only a day, so today or yesterday) and the
  latest history run of the connection completed, i.e. when the ledger is
  supposed to be whole; otherwise the portfolio is skipped, not flagged.
* ``cash_mismatches`` (0 or 1 per portfolio): the cash balance the ledger
  implies in the account currency against the broker's cash snapshot
  (``broker_balances``), beyond ``max(CASH_TOLERANCE_ABS, CASH_TOLERANCE_REL *
  |broker cash|)``. Only checked with the same freshness and completeness
  rules, and only for a portfolio whose ledger carries deposit/withdrawal rows
  (the app's own gate for a cash-aware portfolio, ``has_external_cashflows``);
  a trades-only ledger has no cash story to compare.
* ``negative_positions``: sells in the ledger that exceed the shares held at
  that moment (an oversell: a missing buy, a duplicate sell). Needs no broker.

Nothing is repaired and nothing is written: a mismatch is a hint that an
import lost or doubled a row, never a reason to change data (the same rule as
``broker_reconciliation``).

What leaves this module is counts and the workspace's public id, in one log
line (``consistency_check_mismatch``), never a ticker, an amount, a name or an
e-mail. The pass raises when a workspace could not be checked, so the job's
heartbeat (``job_runs``, shown by ``/health``) goes stale instead of a silent
"all fine".
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Iterable, Mapping
from uuid import UUID

from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from broker_reconciliation import QUANTITY_TOLERANCE, reconcile_positions
from cash_ledger import POSITION_TYPES, cash_balance_by_currency, has_external_cashflows
from models import (
    BrokerBalance,
    BrokerConnection,
    BrokerPosition,
    BrokerSyncRun,
    Portfolio,
    Transaction,
    Workspace,
)
from transaction_ordering import chronological_key

log = logging.getLogger("portfyl.consistency_check")

# Off until the owner has created the Cloud Scheduler job and read the first
# findings (CHECK.md). While off the endpoint does nothing and /health does not
# expect a heartbeat, so deploying this code can never turn /health degraded.
ENABLED_ENV = "PORTFYL_CONSISTENCY_CHECK"


def consistency_check_enabled(env: Mapping[str, str] | None = None) -> bool:
    env = os.environ if env is None else env
    return env.get(ENABLED_ENV, "").strip() == "1"

# Shares: the same epsilon the broker reconciliation and the holdings math use.
POSITION_TOLERANCE = QUANTITY_TOLERANCE
# Cash, in the account currency: whole units for rounding and FX-fee noise, and
# a share of the balance for interest the broker posts and the ledger lags.
CASH_TOLERANCE_ABS = 1.0
CASH_TOLERANCE_REL = 0.01

# The Trading 212 snapshots are the only broker positions/balances Portfyl keeps.
SNAPSHOT_BROKER = "trading212"


@dataclass(frozen=True)
class PortfolioCheck:
    """What one portfolio's check found. Counts only."""

    position_mismatches: int = 0
    cash_mismatches: int = 0
    negative_positions: int = 0
    positions_compared: bool = False
    cash_compared: bool = False

    @property
    def mismatches(self) -> int:
        return self.position_mismatches + self.cash_mismatches + self.negative_positions


def ledger_open_shares(transactions: Iterable) -> tuple[dict[str, float], int]:
    """(open shares per ticker, number of oversells) from one portfolio's rows.

    Mirrors the share arithmetic of ``routers.portfolio._build_holdings_single``
    (chronological order, a sell larger than the position only closes it) but
    counts such a sell instead of hiding it."""
    shares: dict[str, float] = {}
    oversells = 0
    for txn in sorted(transactions, key=chronological_key):
        if txn.type not in POSITION_TYPES or not txn.ticker:
            continue
        held = shares.get(txn.ticker, 0.0)
        quantity = float(txn.shares or 0.0)
        if txn.type in ("buy", "split_open"):
            held += quantity
        elif txn.type == "sell":
            if quantity > held + POSITION_TOLERANCE:
                oversells += 1
            held = max(0.0, held - quantity)
        elif txn.type == "split_close":
            held = max(0.0, held - quantity)
        shares[txn.ticker] = held
    return shares, oversells


def cash_differs(ledger_cash: float, broker_cash: float) -> bool:
    """Beyond the documented cash tolerance?"""
    tolerance = max(CASH_TOLERANCE_ABS, CASH_TOLERANCE_REL * abs(broker_cash))
    return abs(ledger_cash - broker_cash) > tolerance


def _balance_is_fresh(as_of: date | None, now: datetime | None) -> bool:
    """The balance snapshot carries a calendar day (``as_of``, the day of the
    last successful sync), not an instant: fresh is today or yesterday."""
    if as_of is None:
        return False
    today = (now or datetime.now(timezone.utc)).date()
    return timedelta(0) <= today - as_of <= timedelta(days=1)


def check_portfolio(
    transactions: list,
    positions: list[BrokerPosition],
    balance: BrokerBalance | None,
    *,
    history_complete: bool,
    now: datetime | None = None,
) -> PortfolioCheck:
    """Compare one portfolio's ledger with its broker snapshots (pure)."""
    from t212_sync import is_snapshot_fresh

    shares, oversells = ledger_open_shares(transactions)

    position_mismatches = 0
    positions_compared = False
    if history_complete and positions:
        as_of = max((p.as_of for p in positions), default=None)
        if is_snapshot_fresh(as_of, now=now):
            positions_compared = True
            result = reconcile_positions(
                ledger_shares=shares,
                positions=positions,
                snapshot_available=True,
                history_complete=True,
            )
            position_mismatches = len(result["different"])

    cash_mismatches = 0
    cash_compared = False
    if (
        history_complete
        and balance is not None
        and balance.cash is not None
        and _balance_is_fresh(balance.as_of, now)
        and has_external_cashflows(transactions)
    ):
        currency = (balance.base_currency or "").upper()
        ledger = cash_balance_by_currency(transactions)
        if currency and currency in ledger:
            cash_compared = True
            cash_mismatches = int(cash_differs(ledger[currency], float(balance.cash)))

    return PortfolioCheck(
        position_mismatches=position_mismatches,
        cash_mismatches=cash_mismatches,
        negative_positions=oversells,
        positions_compared=positions_compared,
        cash_compared=cash_compared,
    )


def _completed_history_portfolios(db: Session, workspace_id: UUID) -> set[int]:
    """Portfolio ids whose broker connection's latest sync run completed."""
    latest = (
        select(
            BrokerSyncRun.connection_id.label("connection_id"),
            func.max(BrokerSyncRun.created_at).label("created_at"),
        )
        .where(BrokerSyncRun.workspace_id == workspace_id)
        .group_by(BrokerSyncRun.connection_id)
        .subquery()
    )
    completed = {
        connection_id
        for connection_id, state in db.execute(
            select(BrokerSyncRun.connection_id, BrokerSyncRun.state).join(
                latest,
                and_(
                    BrokerSyncRun.connection_id == latest.c.connection_id,
                    BrokerSyncRun.created_at == latest.c.created_at,
                ),
            ).where(BrokerSyncRun.workspace_id == workspace_id)
        )
        if state == "completed"
    }
    if not completed:
        return set()
    return {
        portfolio_id
        for portfolio_id, in db.execute(
            select(BrokerConnection.portfolio_id).where(
                BrokerConnection.workspace_id == workspace_id,
                BrokerConnection.broker == SNAPSHOT_BROKER,
                BrokerConnection.id.in_(completed),
            )
        )
    }


def check_workspace(db: Session, workspace_id: UUID, *, now: datetime | None = None) -> dict:
    """Check every portfolio of one workspace. A fixed number of statements however many
    portfolios, positions or transactions there are (six). Returns counts only."""
    portfolio_ids = list(db.scalars(
        select(Portfolio.id).where(Portfolio.workspace_id == workspace_id)
    ).all())

    by_portfolio: dict[int, list] = {pid: [] for pid in portfolio_ids}
    for txn in db.scalars(select(Transaction).where(Transaction.workspace_id == workspace_id)).all():
        by_portfolio.setdefault(txn.portfolio_id, []).append(txn)

    positions: dict[int, list] = {}
    for position in db.scalars(select(BrokerPosition).where(
        BrokerPosition.workspace_id == workspace_id,
        BrokerPosition.broker == SNAPSHOT_BROKER,
    )).all():
        positions.setdefault(position.portfolio_id, []).append(position)

    balances = {
        balance.portfolio_id: balance
        for balance in db.scalars(select(BrokerBalance).where(
            BrokerBalance.workspace_id == workspace_id,
            BrokerBalance.broker == SNAPSHOT_BROKER,
        )).all()
    }
    complete = _completed_history_portfolios(db, workspace_id)

    totals = {"position_mismatches": 0, "cash_mismatches": 0, "negative_positions": 0}
    compared = {"positions": 0, "cash": 0}
    flagged_portfolios = 0
    for portfolio_id, rows in by_portfolio.items():
        result = check_portfolio(
            rows,
            positions.get(portfolio_id, []),
            balances.get(portfolio_id),
            history_complete=portfolio_id in complete,
            now=now,
        )
        totals["position_mismatches"] += result.position_mismatches
        totals["cash_mismatches"] += result.cash_mismatches
        totals["negative_positions"] += result.negative_positions
        compared["positions"] += int(result.positions_compared)
        compared["cash"] += int(result.cash_compared)
        flagged_portfolios += int(result.mismatches > 0)

    return {
        "portfolios": len(portfolio_ids),
        "flagged_portfolios": flagged_portfolios,
        "positions_compared": compared["positions"],
        "cash_compared": compared["cash"],
        **totals,
    }


class ConsistencyCheckError(RuntimeError):
    """At least one workspace could not be checked (the job must not report success)."""


def _public_id(db: Session, workspace_id: UUID) -> str:
    public_id = db.scalar(select(Workspace.public_id).where(Workspace.id == workspace_id))
    return str(public_id) if public_id is not None else "unknown"


async def consistency_check_all_workspaces(db: Session, now: datetime | None = None) -> list[dict]:
    """Job pass: check every active workspace; one event per workspace that has
    a finding. Logs one ``consistency_check_mismatch`` record (the alert key)
    per flagged workspace and raises ``ConsistencyCheckError`` at the end when
    any workspace failed, so a broken check can never look like a clean one."""
    from jobs import _active_workspace_ids, _set_job_workspace_context

    now = now or datetime.now(timezone.utc)
    events: list[dict] = []
    failed = 0
    for workspace_id in _active_workspace_ids(db):
        public_id = "unknown"
        try:
            _set_job_workspace_context(db, workspace_id)
            public_id = _public_id(db, workspace_id)
            summary = check_workspace(db, workspace_id, now=now)
        except Exception as exc:
            failed += 1
            # The error text can carry row data; the type and the id suffice.
            log.error(
                "consistency_check_failed workspace=%s error_type=%s",
                public_id, type(exc).__name__,
            )
            db.rollback()
            continue
        db.rollback()  # read-only: end the transaction (and its RLS scope)
        if summary["flagged_portfolios"]:
            log.warning(
                "consistency_check_mismatch workspace=%s portfolios=%d flagged_portfolios=%d "
                "position_mismatches=%d cash_mismatches=%d negative_positions=%d",
                public_id, summary["portfolios"], summary["flagged_portfolios"],
                summary["position_mismatches"], summary["cash_mismatches"],
                summary["negative_positions"],
            )
            events.append({"workspace": public_id, **summary})
    if failed:
        raise ConsistencyCheckError(f"{failed} workspace(s) could not be checked")
    return events
