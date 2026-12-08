from collections import defaultdict
from datetime import date as date_type
from typing import Annotated, Literal, Optional, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, model_serializer
from sqlalchemy.orm import Session

from list_paging import expose_total
import money
from database import get_db, release_connection
from entitlements import enforce_capacity_locked, require_capacity
from models import Portfolio, Transaction, CashInterestRate
from routers.portfolios import require_portfolio
from fx import fetch_fx_to_czk, cash_amount_to_display, cash_total_from_transactions
from broker_cash import current_t212_cash
from cash_ledger import CASH_TYPES, cash_balance_by_currency, accrued_interest, has_external_cashflows, signed_cash
from ledger_mutation import acquire_workspace_ledger_lock, is_broker_managed
from tenancy import PortfolioScope, require_portfolio_scope

router = APIRouter(prefix="/cash", tags=["cash"])


class CashCreate(BaseModel):
    # Manual entry uses the first four; the rest exist so imported rows
    # (card debits, cashback, FX legs, fee refunds) can be edited without a 422.
    type: str = Field(pattern="^(deposit|withdrawal|fee|fee_refund|interest|card_debit|cashback|fx_in|fx_out)$")
    # allow_inf_nan=False: Starlette parses JSON with json.loads, which accepts
    # the literals NaN and Infinity; without it they would reach the ledger.
    amount: float = Field(gt=0, allow_inf_nan=False)
    currency: str = Field(min_length=3, max_length=3)
    date: date_type
    note: Optional[str] = None


class CashRow(BaseModel):
    # Public API identifier: the row's internal integer PK is never
    # serialized -- this reads the ORM Transaction's `public_id` column.
    id: UUID
    type: str
    amount: float
    currency: str
    date: date_type
    note: Optional[str] = None
    fx_to_czk: Optional[float] = None

    model_config = {"from_attributes": True}


def _to_row(t: Transaction) -> CashRow:
    return CashRow(id=t.public_id, type=t.type, amount=t.amount, currency=t.currency,
                   date=t.date, note=t.notes, fx_to_czk=t.fx_to_czk)


def _portfolio_cash_rows(db: Session, portfolio: Portfolio):
    return db.query(Transaction).filter(
        Transaction.portfolio_id == portfolio.id,
        Transaction.workspace_id == portfolio.workspace_id,
        Transaction.type.in_(list(CASH_TYPES)),
    )


def _scope_cash_rows(db: Session, scope: PortfolioScope):
    return db.query(Transaction).filter(
        Transaction.portfolio_id.in_(scope.ids),
        Transaction.workspace_id == scope.workspace_id,
        Transaction.type.in_(list(CASH_TYPES)),
    )


def _scope_txns(db: Session, scope: PortfolioScope) -> dict[int, list]:
    """Every ledger row of the scope, grouped by portfolio id. A portfolio's
    cash is always computed from its own rows, then added up."""
    grouped: dict[int, list] = {p.id: [] for p in scope.portfolios}
    for txn in db.query(Transaction).filter(
        Transaction.portfolio_id.in_(scope.ids),
        Transaction.workspace_id == scope.workspace_id,
    ).all():
        grouped[txn.portfolio_id].append(txn)
    return grouped


class PortfolioRef(BaseModel):
    id: str  # the portfolio's public UUID
    name: str
    color: Optional[str] = None


def _ref(portfolio: Portfolio) -> PortfolioRef:
    return PortfolioRef(id=str(portfolio.public_id), name=portfolio.name, color=portfolio.color)


def _ref_dict(portfolio: Portfolio) -> dict:
    return _ref(portfolio).model_dump()


class CashListRow(CashRow):
    """A ledger row of GET /cash. `portfolio` is only present in the combined
    view; for one portfolio the response keeps exactly the old fields."""

    portfolio: Optional[PortfolioRef] = None

    @model_serializer(mode="wrap")
    def _omit_missing_portfolio(self, handler):
        data = handler(self)
        if data.get("portfolio") is None:
            data.pop("portfolio", None)
        return data


# The cash list is a plain array, so it answers with at most this many rows
# (newest first) unless asked for fewer. Balances are computed from the whole
# ledger, not from this list.
CASH_LIST_MAX = 10000


@router.get("", response_model=List[CashListRow])
def list_cash(
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
    limit: Annotated[int, Query(ge=1, le=CASH_LIST_MAX)] = CASH_LIST_MAX,
    offset: Annotated[int, Query(ge=0)] = 0,
    response: Response = None,
):
    query = _scope_cash_rows(db, scope)
    expose_total(response, query.count())  # X-Total-Count: the list may be a capped first page
    rows = query.order_by(
        Transaction.date.desc(), Transaction.id.desc()
    ).offset(offset).limit(limit).all()
    refs = {p.id: _ref(p) for p in scope.portfolios} if scope.is_combined else {}
    return [
        CashListRow(**_to_row(t).model_dump(), portfolio=refs.get(t.portfolio_id))
        for t in rows
    ]


# Cash rows are ledger transactions, so they count against the same quota as
# POST /portfolio/transactions.
@router.post("", response_model=CashRow, dependencies=[Depends(require_capacity("transactions", Transaction))])
def create_cash(body: CashCreate, db: Session = Depends(get_db), portfolio: Portfolio = Depends(require_portfolio)):
    ccy = body.currency.upper()
    # Network first, without the workspace lock or a held connection.
    release_connection(db)
    fx = fetch_fx_to_czk(ccy, body.date)
    row = Transaction(
        workspace_id=portfolio.workspace_id, portfolio_id=portfolio.id, ticker=None, name=None, type=body.type,
        # shares/price are NOT NULL columns on Transaction (only ticker was relaxed
        # for cash rows); 0.0 is inert here since every consumer discriminates cash
        # vs trade rows by `type` membership (TRADE_TYPES/CASH_TYPES), never by
        # shares/price nullity.
        shares=0.0, price=0.0, amount=body.amount, currency=ccy,
        date=body.date, notes=body.note, source="manual",
        fx_to_czk=fx,
    )
    enforce_capacity_locked(db, portfolio.workspace_id, None, "transactions", Transaction)
    db.add(row); db.flush()
    # Serialized before commit: the RLS workspace setting is transaction-local,
    # so reading `row` after commit fails under the runtime role.
    response = _to_row(row)
    db.commit()
    return response


@router.put("/{cash_id:uuid}", response_model=CashRow)
def update_cash(cash_id: UUID, body: CashCreate, db: Session = Depends(get_db), portfolio: Portfolio = Depends(require_portfolio)):
    ccy = body.currency.upper()
    # Network first: the rate lookup must not run under the workspace lock.
    release_connection(db)
    fx = fetch_fx_to_czk(ccy, body.date)
    acquire_workspace_ledger_lock(db, portfolio.workspace_id)
    row = _portfolio_cash_rows(db, portfolio).filter(Transaction.public_id == cash_id).first()
    if not row:
        raise HTTPException(404, "Cash entry not found")
    if is_broker_managed(row):
        raise HTTPException(409, "Broker-managed cash entries cannot be edited individually")
    row.type, row.amount, row.currency, row.date, row.notes = body.type, body.amount, ccy, body.date, body.note
    row.fx_to_czk = fx
    response = _to_row(row)  # before commit, see create_cash
    db.commit()
    return response


@router.delete("/{cash_id:uuid}")
def delete_cash(cash_id: UUID, db: Session = Depends(get_db), portfolio: Portfolio = Depends(require_portfolio)):
    acquire_workspace_ledger_lock(db, portfolio.workspace_id)
    row = _portfolio_cash_rows(db, portfolio).filter(Transaction.public_id == cash_id).first()
    if not row:
        raise HTTPException(404, "Cash entry not found")
    if is_broker_managed(row):
        raise HTTPException(409, "Broker-managed cash entries cannot be deleted individually")
    db.delete(row); db.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# Interest-rate settings + per-currency balance (Task 7)
# ---------------------------------------------------------------------------


class RateItem(BaseModel):
    currency: str = Field(min_length=3, max_length=3)
    annual_rate: float = Field(ge=0, allow_inf_nan=False)
    enabled: bool = False
    start_date: Optional[date_type] = None


class RatesPayload(BaseModel):
    rates: List[RateItem]


@router.get("/interest-rates", response_model=List[RateItem])
def get_rates(db: Session = Depends(get_db), portfolio: Portfolio = Depends(require_portfolio)):
    rows = db.query(CashInterestRate).filter(
        CashInterestRate.portfolio_id == portfolio.id,
        CashInterestRate.workspace_id == portfolio.workspace_id,
    ).all()
    return [RateItem(currency=r.currency, annual_rate=r.annual_rate, enabled=r.enabled,
                     start_date=r.start_date) for r in rows]


@router.put("/interest-rates", response_model=List[RateItem])
def put_rates(body: RatesPayload, db: Session = Depends(get_db), portfolio: Portfolio = Depends(require_portfolio)):
    for item in body.rates:
        ccy = item.currency.upper()
        row = (db.query(CashInterestRate)
                 .filter(CashInterestRate.portfolio_id == portfolio.id,
                         CashInterestRate.workspace_id == portfolio.workspace_id,
                         CashInterestRate.currency == ccy)
                 .first())
        if not row:
            row = CashInterestRate(workspace_id=portfolio.workspace_id, portfolio_id=portfolio.id, currency=ccy)
            db.add(row)
        row.annual_rate, row.enabled, row.start_date = item.annual_rate, item.enabled, item.start_date
    db.flush()
    response = get_rates(db, portfolio)  # before commit, see create_cash
    db.commit()
    return response


def _daily_running_balance(txns, disp: str) -> list[tuple[date_type, float]]:
    """One portfolio's running cash balance (display currency), one point per
    event date, unrounded. Every cash/trade event moves it."""
    events = []
    for t in txns:
        ccy, amt = signed_cash(t)
        if not amt:
            continue
        events.append((t.date, cash_amount_to_display(amt, ccy, disp)))
    events.sort(key=lambda e: e[0])

    series: list[tuple[date_type, float]] = []
    running = 0.0
    for d, amt in events:
        running += amt
        if series and series[-1][0] == d:
            series[-1] = (d, running)
        else:
            series.append((d, running))
    return series


@router.get("/history")
def get_history(currency: str = "USD", db: Session = Depends(get_db), scope: PortfolioScope = Depends(require_portfolio_scope)):
    """Dated running cash-balance series in the display currency, one point per
    event date. Every cash/trade event moves the balance (buys pull cash out,
    sells/dividends/deposits push in), so the final point equals /balance's
    blended `total` minus lazy accrued interest (which has no dated event).
    Cross-currency events are converted on the same live CZK-pivot basis as
    /balance so the two endpoints reconcile.

    Combined view: each portfolio's own running balance is carried forward over
    the other portfolios' dates (0 before its first event) and added up."""
    disp = currency.upper()
    per_portfolio = [
        s for s in (_daily_running_balance(txns, disp) for txns in _scope_txns(db, scope).values()) if s
    ]
    dates = sorted({d for s in per_portfolio for d, _ in s})
    positions = [0] * len(per_portfolio)
    carried = [0.0] * len(per_portfolio)
    series: List[dict] = []
    for d in dates:
        total = 0.0
        for i, s in enumerate(per_portfolio):
            if positions[i] < len(s) and s[positions[i]][0] == d:
                carried[i] = s[positions[i]][1]
                positions[i] += 1
            total += carried[i]
        series.append({"date": d.isoformat(), "balance": money.round_money(total)})
    return {"currency": disp, "series": series}


class _CashFigures:
    """One portfolio's ledger cash in native currencies and in the display one."""

    def __init__(self, txns, rates, disp: str):
        self.balances = cash_balance_by_currency(txns)
        self.accrued = accrued_interest(txns, rates)
        self.total = sum(cash_amount_to_display(v, c, disp) for c, v in self.balances.items())
        self.total_accrued = sum(cash_amount_to_display(v, c, disp) for c, v in self.accrued.items())

    def by_currency(self) -> dict:
        return {
            ccy: {"balance": money.round_money(self.balances.get(ccy, 0.0)),
                  "accrued": money.round_money(self.accrued.get(ccy, 0.0))}
            for ccy in set(self.balances) | set(self.accrued)
        }


def _interest_rates(db: Session, scope: PortfolioScope) -> dict[int, dict]:
    out: dict[int, dict] = {p.id: {} for p in scope.portfolios}
    for r in db.query(CashInterestRate).filter(
        CashInterestRate.portfolio_id.in_(scope.ids),
        CashInterestRate.workspace_id == scope.workspace_id,
    ).all():
        out[r.portfolio_id][r.currency] = {
            "annual_rate": r.annual_rate, "enabled": r.enabled, "start_date": r.start_date,
        }
    return out


@router.get("/balance")
def get_balance(currency: str = "USD", db: Session = Depends(get_db), scope: PortfolioScope = Depends(require_portfolio_scope)):
    disp = currency.upper()
    txns = _scope_txns(db, scope)
    rates = _interest_rates(db, scope)
    figures = {p.id: _CashFigures(txns[p.id], rates[p.id], disp) for p in scope.portfolios}

    if not scope.is_combined:
        only = figures[scope.portfolios[0].id]
        # Blended totals convert into the display currency; by_currency stays native.
        return {"by_currency": only.by_currency(), "total": money.round_money(only.total),
                "total_accrued": money.round_money(only.total_accrued), "currency": disp}

    # Combined: every portfolio on its own, then added up. A Trading 212
    # portfolio's main figure is the broker snapshot ("broker"); any other
    # shows its ledger balance ("ledger", calculated from movements).
    balances: dict[str, float] = defaultdict(float)
    accrued: dict[str, float] = defaultdict(float)
    for f in figures.values():
        for ccy, v in f.balances.items():
            balances[ccy] += v
        for ccy, v in f.accrued.items():
            accrued[ccy] += v
    portfolios, main_total = [], 0.0
    for p in scope.portfolios:
        f = figures[p.id]
        broker = current_t212_cash(db, p, disp)
        main_amount = broker.amount if broker is not None else f.total
        main_total += main_amount
        portfolios.append({
            "portfolio": _ref_dict(p),
            "source": "broker" if broker is not None else "ledger",
            "main_amount": money.round_money(main_amount),
            "total": money.round_money(f.total),
            "total_accrued": money.round_money(f.total_accrued),
            "by_currency": f.by_currency(),
        })
    return {
        "by_currency": {
            ccy: {"balance": money.round_money(balances.get(ccy, 0.0)), "accrued": money.round_money(accrued.get(ccy, 0.0))}
            for ccy in set(balances) | set(accrued)
        },
        "total": money.round_money(sum(f.total for f in figures.values())),
        "total_accrued": money.round_money(sum(f.total_accrued for f in figures.values())),
        "currency": disp,
        "main_total": money.round_money(main_total),
        "portfolios": portfolios,
    }


# ---------------------------------------------------------------------------
# Broker vs. ledger reconciliation (P0) -- read-only, never merges or
# overwrites either source. See docs/superpowers/specs/2026-09-20-portfyl-
# snowball-gap-roadmap-design.md section 4.1.
# ---------------------------------------------------------------------------


class CashReconciliation(BaseModel):
    currency: str
    broker_amount: Optional[float] = None
    broker_currency: Optional[str] = None
    broker_as_of: Optional[date_type] = None
    broker_updated_at: Optional[str] = None
    ledger_amount: float
    difference: Optional[float] = None
    tolerance: float
    status: Literal["matched", "different", "unavailable", "no_ledger_history"]


class PortfolioReconciliation(BaseModel):
    """One Trading 212 portfolio's broker-vs-ledger check (combined view)."""

    portfolio: PortfolioRef
    broker_amount: float
    broker_as_of: Optional[date_type] = None
    broker_updated_at: Optional[str] = None
    ledger_amount: float
    difference: Optional[float] = None
    status: Literal["matched", "different", "no_ledger_history"]


class CashReconciliationScoped(CashReconciliation):
    """`portfolios` is only present in the combined view."""

    portfolios: Optional[List[PortfolioReconciliation]] = None

    @model_serializer(mode="wrap")
    def _omit_missing_portfolios(self, handler):
        data = handler(self)
        if data.get("portfolios") is None:
            data.pop("portfolios", None)
        return data


# FX pivots through CZK on different dates (the broker snapshot is priced
# today; each ledger row keeps its own historical rate) so a few cents to a
# few currency units of drift is expected even when both sources agree.
CASH_RECONCILIATION_TOLERANCE = 1.0


@router.get("/reconciliation", response_model=CashReconciliationScoped)
def get_reconciliation(
    currency: str = "USD",
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    disp = currency.upper()
    txns = _scope_txns(db, scope)

    if not scope.is_combined:
        portfolio = scope.portfolios[0]
        rows = txns[portfolio.id]
        # Balance only, matching /cash/balance's `total` (the figure the Cash
        # page's "Recorded balance" MetricCard already shows) -- NOT folded with
        # accrued interest, so this page never shows two disagreeing "recorded"
        # numbers under near-identical labels.
        ledger_amount = money.round_money(cash_total_from_transactions(rows, disp))

        broker = current_t212_cash(db, portfolio, disp)
        if broker is None:
            return CashReconciliationScoped(
                currency=disp,
                ledger_amount=ledger_amount,
                tolerance=CASH_RECONCILIATION_TOLERANCE,
                status="unavailable",
            )

        broker_amount = money.round_money(broker.amount)
        if not has_external_cashflows(rows):
            # A broker-only sync (orders/dividends, no deposit/withdrawal rows)
            # produces a large negative ledger_amount from trade cash-outflows
            # alone -- not a real disagreement, just nothing recorded yet to
            # compare against. Report it as its own state rather than "different".
            return CashReconciliationScoped(
                currency=disp,
                broker_amount=broker_amount,
                broker_currency=broker.currency,
                broker_as_of=broker.as_of,
                broker_updated_at=broker.updated_at.isoformat() if broker.updated_at else None,
                ledger_amount=0.0,
                tolerance=CASH_RECONCILIATION_TOLERANCE,
                status="no_ledger_history",
            )

        difference = money.round_money(broker_amount - ledger_amount)
        status = "matched" if abs(difference) <= CASH_RECONCILIATION_TOLERANCE else "different"
        return CashReconciliationScoped(
            currency=disp,
            broker_amount=broker_amount,
            broker_currency=broker.currency,
            broker_as_of=broker.as_of,
            broker_updated_at=broker.updated_at.isoformat() if broker.updated_at else None,
            ledger_amount=ledger_amount,
            difference=difference,
            tolerance=CASH_RECONCILIATION_TOLERANCE,
            status=status,
        )

    # Combined: only portfolios with a Trading 212 snapshot can be reconciled.
    # Each is checked on its own by the rule above; the top-level fields add
    # those portfolios up, and the status is the worst one.
    entries: list[PortfolioReconciliation] = []
    for portfolio in scope.portfolios:
        broker = current_t212_cash(db, portfolio, disp)
        if broker is None:
            continue
        rows = txns[portfolio.id]
        broker_amount = money.round_money(broker.amount)
        if has_external_cashflows(rows):
            ledger_amount = money.round_money(cash_total_from_transactions(rows, disp))
            difference = money.round_money(broker_amount - ledger_amount)
            status = "matched" if abs(difference) <= CASH_RECONCILIATION_TOLERANCE else "different"
        else:
            ledger_amount, difference, status = 0.0, None, "no_ledger_history"
        entries.append(PortfolioReconciliation(
            portfolio=_ref(portfolio),
            broker_amount=broker_amount,
            broker_as_of=broker.as_of,
            broker_updated_at=broker.updated_at.isoformat() if broker.updated_at else None,
            ledger_amount=ledger_amount,
            difference=difference,
            status=status,
        ))

    if not entries:
        return CashReconciliationScoped(
            currency=disp, ledger_amount=0.0, tolerance=CASH_RECONCILIATION_TOLERANCE,
            status="unavailable", portfolios=[],
        )
    statuses = {e.status for e in entries}
    status = ("different" if "different" in statuses
              else "matched" if "matched" in statuses else "no_ledger_history")
    differences = [e.difference for e in entries if e.difference is not None]
    return CashReconciliationScoped(
        currency=disp,
        broker_amount=money.round_money(sum(e.broker_amount for e in entries)),
        broker_currency=disp,
        ledger_amount=money.round_money(sum(e.ledger_amount for e in entries)),
        difference=money.round_money(sum(differences)) if differences else None,
        tolerance=CASH_RECONCILIATION_TOLERANCE,
        status=status,
        portfolios=entries,
    )
