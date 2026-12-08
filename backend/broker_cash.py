"""Current broker cash snapshots shared by dashboard and allocation views."""

from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.orm import Session

from cash_ledger import accrued_interest, has_external_cashflows
from fx import cash_amount_to_display, folded_cash_display
from models import BrokerBalance, CashInterestRate, Portfolio


@dataclass(frozen=True)
class BrokerCashSnapshot:
    amount: float
    native_amount: float
    currency: str
    as_of: date | None
    updated_at: datetime | None


_UNSET = object()


@dataclass(frozen=True)
class CashInputs:
    """The rows `networth_cash` reads for a set of portfolios, loaded once.

    A combined view asks for the cash of every portfolio in the scope; reading
    the snapshot and the interest rates per portfolio costs three statements
    each. `preload_cash_inputs` reads them for all portfolios in two."""

    balances: dict  # portfolio id -> BrokerBalance (Trading 212) or absent
    rates: dict  # portfolio id -> list[CashInterestRate]


def preload_cash_inputs(db: Session, portfolios) -> CashInputs:
    """Load the Trading 212 snapshots and interest rates of `portfolios` (all of
    one workspace) with one statement each."""
    portfolios = list(portfolios)
    if not portfolios:
        return CashInputs({}, {})
    workspace_id = portfolios[0].workspace_id
    ids = [p.id for p in portfolios]
    balances = {
        b.portfolio_id: b
        for b in db.query(BrokerBalance).filter(
            BrokerBalance.workspace_id == workspace_id,
            BrokerBalance.portfolio_id.in_(ids),
            BrokerBalance.broker == "trading212",
        ).all()
    }
    rates: dict = {pid: [] for pid in ids}
    for r in db.query(CashInterestRate).filter(
        CashInterestRate.workspace_id == workspace_id,
        CashInterestRate.portfolio_id.in_(ids),
    ).all():
        rates[r.portfolio_id].append(r)
    return CashInputs(balances, rates)


def interest_rate_config(rows) -> dict:
    """`CashInterestRate` rows as the dict `cash_ledger.accrued_interest` takes."""
    return {
        r.currency: {
            "annual_rate": r.annual_rate,
            "enabled": r.enabled,
            "start_date": r.start_date,
        }
        for r in rows
    }


def current_t212_cash(
    db: Session, portfolio: Portfolio, display_currency: str, *, balance=_UNSET
) -> BrokerCashSnapshot | None:
    """Return the latest persisted T212 cash snapshot in display currency.

    `balance` is the preloaded row (or None for "there is none"); left out, it
    is read from the database."""
    if balance is _UNSET:
        balance = (
            db.query(BrokerBalance)
            .filter(
                BrokerBalance.workspace_id == portfolio.workspace_id,
                BrokerBalance.portfolio_id == portfolio.id,
                BrokerBalance.broker == "trading212",
            )
            .first()
        )
    if balance is None:
        return None

    native_amount = float(balance.cash or 0.0)
    native_currency = (balance.base_currency or display_currency or "USD").upper()
    amount = cash_amount_to_display(
        native_amount, native_currency, display_currency.upper()
    )
    return BrokerCashSnapshot(
        amount=amount,
        native_amount=native_amount,
        currency=native_currency,
        as_of=balance.as_of,
        updated_at=balance.updated_at,
    )


@dataclass(frozen=True)
class PortfolioCash:
    """One portfolio's cash as the Dashboard / Allocation show it."""

    portfolio: Portfolio
    amount: float  # display currency; for "ledger" it already includes `accrued`
    accrued: float  # accrued interest, display currency (0 for "broker"/"none")
    source: str  # "broker" | "ledger" | "none"
    as_of: date | None
    updated_at: datetime | None


def networth_cash(
    db: Session,
    portfolio: Portfolio,
    transactions: list,
    display_currency: str,
    inputs: CashInputs | None = None,
) -> PortfolioCash:
    """The cash figure that belongs in this portfolio's net worth.

    The rule `/portfolio/summary` has always applied: the Trading 212 snapshot
    if there is one, else the ledger balance plus accrued interest when the
    portfolio has deposit/withdrawal rows, else 0 (a trades-only portfolio
    shows no cash). `transactions` must be this portfolio's own rows. The
    combined view adds these per portfolio, so combined == sum of the parts.
    `inputs` (from `preload_cash_inputs`) spares the per-portfolio reads."""
    broker_cash = current_t212_cash(
        db, portfolio, display_currency.upper(),
        **({"balance": inputs.balances.get(portfolio.id)} if inputs else {}),
    )
    if broker_cash is not None:
        return PortfolioCash(
            portfolio=portfolio,
            amount=broker_cash.amount,
            accrued=0.0,
            source="broker",
            as_of=broker_cash.as_of,
            updated_at=broker_cash.updated_at,
        )
    if has_external_cashflows(transactions):
        rates = interest_rate_config(
            inputs.rates.get(portfolio.id, []) if inputs else
            db.query(CashInterestRate).filter(
                CashInterestRate.portfolio_id == portfolio.id,
                CashInterestRate.workspace_id == portfolio.workspace_id,
            ).all()
        )
        accrued = accrued_interest(transactions, rates)
        return PortfolioCash(
            portfolio=portfolio,
            amount=folded_cash_display(transactions, rates, display_currency),
            accrued=sum(
                cash_amount_to_display(v, ccy, display_currency)
                for ccy, v in accrued.items()
            ),
            source="ledger",
            as_of=None,
            updated_at=None,
        )
    return PortfolioCash(
        portfolio=portfolio, amount=0.0, accrued=0.0, source="none",
        as_of=None, updated_at=None,
    )
