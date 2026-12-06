"""Shared test helpers — reusable without depending on conftest fixtures."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timezone
from uuid import UUID

from sqlalchemy import event

from models import BrokerConnection, Transaction


TEST_WORKSPACE_ID = UUID("11111111-1111-4111-8111-111111111111")

# The per-connection history-coverage checkpoints (plan 2026-09-24, Task C1).
T212_COVERAGE_FIELDS = (
    "history_complete_at",
    "orders_frontier_at",
    "orders_frontier_event_id",
    "dividends_frontier_at",
    "dividends_frontier_event_id",
    "cash_frontier_at",
    "cash_frontier_event_id",
    "last_full_audit_at",
)


def make_t212_connection_with_coverage(db, portfolio) -> BrokerConnection:
    """A Trading 212 connection with every history-coverage field set."""
    when = datetime(2024, 6, 1, tzinfo=timezone.utc)
    conn = BrokerConnection(
        workspace_id=portfolio.workspace_id, portfolio_id=portfolio.id,
        broker="trading212", api_key="k" * 20,
        history_complete_at=when,
        orders_frontier_at=when, orders_frontier_event_id="fill:9",
        dividends_frontier_at=when, dividends_frontier_event_id="dividend:9",
        cash_frontier_at=when, cash_frontier_event_id="cash:9",
        last_full_audit_at=when,
    )
    db.add(conn)
    db.commit()
    return conn


def cap_free_limits(monkeypatch, **caps) -> None:
    """Give the Free plan test-only caps (e.g. transactions=250).

    Free has no position/transaction limit, but the capacity machinery that
    enforces such limits is still exercised through these caps.
    """
    import entitlements
    from plans import PlanTier

    real = entitlements.plan_limits

    def capped(env=None):
        limits = dict(real(env))
        limits[PlanTier.FREE] = replace(limits[PlanTier.FREE], **caps)
        return limits

    monkeypatch.setattr(entitlements, "plan_limits", capped)


def make_txn(
    ticker: str | None = "AAPL",
    type: str = "buy",
    shares: float | None = 10,
    price: float | None = 150.0,
    currency: str = "USD",
    date: date | None = None,
    fx_to_czk: float | None = None,
    name: str | None = None,
    notes: str | None = None,
    source: str | None = "manual",
    portfolio_id: int = 1,
    amount: float | None = None,
    cash_amount: float | None = None,
    cash_currency: str | None = None,
    workspace_id: UUID = TEST_WORKSPACE_ID,
) -> Transaction:
    return Transaction(
        workspace_id=workspace_id,
        portfolio_id=portfolio_id,
        ticker=ticker.upper() if ticker else None,
        name=name or (ticker.upper() if ticker else None),
        type=type,
        shares=shares,
        price=price,
        amount=amount,
        currency=currency,
        date=date or __import__("datetime").date(2024, 1, 15),
        fx_to_czk=fx_to_czk,
        notes=notes,
        source=source,
        cash_amount=cash_amount,
        cash_currency=cash_currency,
    )


# ---------------------------------------------------------------------------
# SQL statement counting (N+1 guard)
# ---------------------------------------------------------------------------


@dataclass
class QueryLog:
    """The SQL statements one `count_queries` block sent to the database."""

    statements: list[str] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.statements)

    def describe(self) -> str:
        return "\n".join(f"{i + 1}. {s[:160]}" for i, s in enumerate(self.statements))


@contextmanager
def count_queries(db):
    """Count every SQL statement a block sends through `db`'s engine.

    `db` is a Session (or Engine). Use it to pin an endpoint's query count so
    an N+1 regression (one extra query per row) fails a test::

        with count_queries(db_session) as q:
            list_cash(db_session, scope)
        assert q.count <= 3, q.describe()

    SAVEPOINT / transaction-control statements are not counted; they are not
    queries a page load pays for.
    """
    engine = db.get_bind() if hasattr(db, "get_bind") else db
    log = QueryLog()

    def _record(conn, cursor, statement, parameters, context, executemany):
        head = statement.lstrip()[:12].upper()
        if head.startswith(("SAVEPOINT", "RELEASE", "BEGIN", "COMMIT", "ROLLBACK")):
            return
        log.statements.append(" ".join(statement.split()))

    event.listen(engine, "before_cursor_execute", _record)
    try:
        yield log
    finally:
        event.remove(engine, "before_cursor_execute", _record)


def query_count_growth(db, build, run, small: int = 2, large: int = 8) -> tuple[int, int]:
    """Run `run()` over `small` and `large` rows and return both query counts.

    `build(n)` seeds the database so the endpoint sees n rows (additively, so
    it receives only the number of rows still missing). An endpoint without an
    N+1 sends the same number of statements for both sizes.
    """
    build(small)
    with count_queries(db) as first:
        run()
    build(large - small)
    with count_queries(db) as second:
        run()
    return first.count, second.count
