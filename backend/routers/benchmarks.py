"""Benchmark management + portfolio-vs-benchmark comparison.

Benchmarks are either a single Yahoo symbol ("ticker") or a weighted basket of
symbols ("basket"). System presets (portfolio_id NULL, is_preset True) are
shared across portfolios and cannot be edited or deleted. User benchmarks are
scoped to a single workspace + portfolio.

The comparison endpoint reuses the Modified-Dietz TWR machinery from
routers.analytics so both endpoints agree on the portfolio return series.
"""

from datetime import date
from typing import Annotated, Optional
from uuid import UUID

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, Field, model_validator
from sqlalchemy.orm import Session

from list_paging import expose_total
from database import get_db
from entitlements import require_capability
from models import Benchmark, BenchmarkComponent, Portfolio, Transaction
from routers.portfolios import require_portfolio
from tenancy import PortfolioScope, require_portfolio_scope
from routers.analytics import (
    _benchmark_compare_metrics,
    _benchmark_daily_returns,
    _benchmark_portfolio,
    _build_scope_value_cashflow_series,
    _load_scope_rows,
    _modified_dietz_daily_returns,
    _normalize_display_currency,
    _resolve_window,
    resolve_benchmark,
)


router = APIRouter(prefix="/analytics/benchmarks", tags=["benchmarks"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class ComponentIn(BaseModel):
    ticker: str = Field(min_length=1, max_length=32)
    weight: float = Field(gt=0)


class BenchmarkCreate(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    kind: str = Field(pattern="^(ticker|basket)$")
    ticker: Optional[str] = Field(default=None, max_length=32)
    components: Optional[list[ComponentIn]] = None
    is_default: bool = False

    @model_validator(mode="after")
    def _check_shape(self):
        if self.kind == "ticker":
            if not (self.ticker and self.ticker.strip()):
                raise ValueError("ticker is required when kind='ticker'")
            if self.components:
                raise ValueError("components must be empty when kind='ticker'")
        else:
            if not self.components:
                raise ValueError("components required when kind='basket'")
            total = sum(c.weight for c in self.components)
            if abs(total - 1.0) > 1e-4:
                raise ValueError(f"component weights must sum to 1.0 (got {total:.4f})")
            tickers = {c.ticker.strip().upper() for c in self.components}
            if len(tickers) != len(self.components):
                raise ValueError("component tickers must be unique")
        return self


class BenchmarkPatch(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=64)
    ticker: Optional[str] = Field(default=None, max_length=32)
    components: Optional[list[ComponentIn]] = None
    is_default: Optional[bool] = None


def _serialize(portfolio: Portfolio, b: Benchmark, components: list[BenchmarkComponent] | None = None) -> dict:
    return {
        "id": str(b.public_id),
        "name": b.name,
        "kind": b.kind,
        "ticker": b.ticker,
        "is_default": bool(b.is_default),
        "is_preset": bool(b.is_preset),
        # A preset has no owning portfolio; a user benchmark returned here is
        # always scoped to the currently-authorized portfolio (see the
        # workspace+portfolio predicate on every query below), so its public
        # UUID is that same portfolio's -- the row's raw integer FK is never
        # serialized.
        "portfolio_id": str(portfolio.public_id) if b.portfolio_id is not None else None,
        "components": [
            {"ticker": c.ticker, "weight": c.weight}
            for c in (components or [])
        ],
        "created_at": b.created_at.isoformat() if b.created_at else None,
    }


def _components_workspace_filter(workspace_id):
    """`workspace_id IS NULL` (presets) can't be expressed with `== None` in SQL --
    build the right predicate for whichever case applies."""
    if workspace_id is None:
        return BenchmarkComponent.workspace_id.is_(None)
    return BenchmarkComponent.workspace_id == workspace_id


def _load_components(db: Session, benchmark: Benchmark) -> list[BenchmarkComponent]:
    return (
        db.query(BenchmarkComponent)
        .filter(
            BenchmarkComponent.benchmark_id == benchmark.id,
            _components_workspace_filter(benchmark.workspace_id),
        )
        .all()
    )


def _load_components_many(
    db: Session, benchmarks: list[Benchmark]
) -> dict[int, list[BenchmarkComponent]]:
    """`_load_components` for many benchmarks in one query (no N+1).

    A component only counts for a benchmark of the same workspace (presets:
    both NULL), the same rule `_load_components` applies per benchmark.
    """
    by_bench: dict[int, list[BenchmarkComponent]] = {b.id: [] for b in benchmarks}
    if not benchmarks:
        return by_bench
    owner = {b.id: b.workspace_id for b in benchmarks}
    for comp in db.query(BenchmarkComponent).filter(
        BenchmarkComponent.benchmark_id.in_(list(owner)),
    ).all():
        if comp.workspace_id == owner[comp.benchmark_id]:
            by_bench[comp.benchmark_id].append(comp)
    return by_bench


def _own_benchmarks_query(db: Session, portfolio: Portfolio):
    return db.query(Benchmark).filter(
        Benchmark.workspace_id == portfolio.workspace_id,
        Benchmark.portfolio_id == portfolio.id,
    )


def _clear_other_defaults(db: Session, portfolio: Portfolio) -> None:
    _own_benchmarks_query(db, portfolio).filter(
        Benchmark.is_default.is_(True),
    ).update({Benchmark.is_default: False}, synchronize_session=False)


# ---------------------------------------------------------------------------
# CRUD
# ---------------------------------------------------------------------------

# Presets plus the portfolio's own benchmarks come back as one array: at most
# this many. `X-Total-Count` carries the real size.
BENCHMARKS_LIST_MAX = 200


@router.get("")
def list_benchmarks(
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
    limit: Annotated[int, Query(ge=1, le=BENCHMARKS_LIST_MAX)] = BENCHMARKS_LIST_MAX,
    offset: Annotated[int, Query(ge=0)] = 0,
    response: Response = None,
):
    """Presets + this portfolio's own benchmarks. In the combined view (read
    only) the catalog is the workspace default portfolio's."""
    portfolio = _benchmark_portfolio(scope)
    query = db.query(Benchmark).filter(
        (Benchmark.is_preset.is_(True))
        | (
            (Benchmark.workspace_id == portfolio.workspace_id)
            & (Benchmark.portfolio_id == portfolio.id)
        )
    )
    expose_total(response, query.count())
    rows = (
        query
        .order_by(Benchmark.is_preset.desc(), Benchmark.created_at.asc(), Benchmark.id.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    comps_by_bench = _load_components_many(db, rows)
    return [_serialize(portfolio, r, comps_by_bench.get(r.id, [])) for r in rows]


@router.post("", dependencies=[Depends(require_capability("custom_benchmarks"))])
def create_benchmark(
    payload: BenchmarkCreate,
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
):
    if payload.is_default:
        _clear_other_defaults(db, portfolio)

    b = Benchmark(
        workspace_id=portfolio.workspace_id,
        portfolio_id=portfolio.id,
        name=payload.name.strip(),
        kind=payload.kind,
        ticker=payload.ticker.strip().upper() if payload.ticker else None,
        is_default=payload.is_default,
        is_preset=False,
    )
    db.add(b)
    db.flush()  # need b.id before inserting components

    if payload.kind == "basket":
        for c in payload.components or []:
            db.add(BenchmarkComponent(
                workspace_id=portfolio.workspace_id,
                benchmark_id=b.id,
                ticker=c.ticker.strip().upper(),
                weight=c.weight,
            ))
    db.commit()
    db.refresh(b)
    return _serialize(portfolio, b, _load_components(db, b))


@router.patch("/{benchmark_id}", dependencies=[Depends(require_capability("custom_benchmarks"))])
def update_benchmark(
    benchmark_id: UUID,
    payload: BenchmarkPatch,
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
):
    b = db.query(Benchmark).filter(Benchmark.public_id == benchmark_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Benchmark not found")
    if b.is_preset:
        # Preset can only be marked as the portfolio's default; renaming or editing
        # the underlying composition would mutate shared global state.
        if any(v is not None for v in (payload.name, payload.ticker, payload.components)):
            raise HTTPException(status_code=403, detail="System presets cannot be edited")
        if payload.is_default:
            _clear_other_defaults(db, portfolio)
            # Default is stored on the row itself, but presets are shared — so we
            # represent "preset X is this portfolio's default" by copying the
            # preset into a workspace+portfolio-scoped row with is_default=true.
            copy = Benchmark(
                workspace_id=portfolio.workspace_id,
                portfolio_id=portfolio.id,
                name=b.name,
                kind=b.kind,
                ticker=b.ticker,
                is_default=True,
                is_preset=False,
            )
            db.add(copy)
            db.flush()
            for c in _load_components(db, b):
                db.add(BenchmarkComponent(
                    workspace_id=portfolio.workspace_id,
                    benchmark_id=copy.id,
                    ticker=c.ticker,
                    weight=c.weight,
                ))
            db.commit()
            db.refresh(copy)
            return _serialize(portfolio, copy, _load_components(db, copy))
        return _serialize(portfolio, b, _load_components(db, b))

    if b.workspace_id != portfolio.workspace_id or b.portfolio_id != portfolio.id:
        raise HTTPException(status_code=404, detail="Benchmark not found")

    if payload.name is not None:
        b.name = payload.name.strip()
    if payload.ticker is not None and b.kind == "ticker":
        b.ticker = payload.ticker.strip().upper() or None
    if payload.components is not None and b.kind == "basket":
        total = sum(c.weight for c in payload.components)
        if abs(total - 1.0) > 1e-4:
            raise HTTPException(status_code=400, detail=f"component weights must sum to 1.0 (got {total:.4f})")
        db.query(BenchmarkComponent).filter(
            BenchmarkComponent.benchmark_id == b.id,
            BenchmarkComponent.workspace_id == b.workspace_id,
        ).delete(synchronize_session=False)
        for c in payload.components:
            db.add(BenchmarkComponent(
                workspace_id=portfolio.workspace_id,
                benchmark_id=b.id,
                ticker=c.ticker.strip().upper(),
                weight=c.weight,
            ))
    if payload.is_default is True:
        _clear_other_defaults(db, portfolio)
        b.is_default = True
    elif payload.is_default is False:
        b.is_default = False

    db.commit()
    db.refresh(b)
    return _serialize(portfolio, b, _load_components(db, b))


@router.delete("/{benchmark_id}")
def delete_benchmark(
    benchmark_id: UUID,
    db: Session = Depends(get_db),
    portfolio: Portfolio = Depends(require_portfolio),
):
    b = db.query(Benchmark).filter(Benchmark.public_id == benchmark_id).first()
    if not b:
        raise HTTPException(status_code=404, detail="Benchmark not found")
    if b.is_preset:
        raise HTTPException(status_code=403, detail="System presets cannot be deleted")
    if b.workspace_id != portfolio.workspace_id or b.portfolio_id != portfolio.id:
        raise HTTPException(status_code=404, detail="Benchmark not found")
    db.query(BenchmarkComponent).filter(
        BenchmarkComponent.benchmark_id == b.id,
        BenchmarkComponent.workspace_id == b.workspace_id,
    ).delete(synchronize_session=False)
    deleted_id = str(b.public_id)
    db.delete(b)
    db.commit()
    return {"ok": True, "deleted_id": deleted_id}


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------

@router.get("/comparison", dependencies=[Depends(require_capability("portfolio_analytics"))])
def benchmark_comparison(
    period: str = "1y",
    benchmark_id: Optional[UUID] = None,
    currency: str = "USD",
    db: Session = Depends(get_db),
    scope: PortfolioScope = Depends(require_portfolio_scope),
):
    """Time series of cumulative TWR for portfolio vs chosen benchmark plus the
    daily active-return curve, with the same comparison metrics surfaced on
    /risk-metrics for the same window.

    Basis: both sides are measured in `currency` ("USD" by default, or "CZK")
    with daily FX history, so the active return contains no currency mismatch.
    The response's `currency_basis` is that currency, or
    "benchmark_native_currency" if the benchmark's FX history was unavailable
    and it is shown in its own quote currency."""
    display_ccy = _normalize_display_currency(currency) or "USD"
    transactions = _load_scope_rows(db, scope)
    if not transactions:
        return {"series": [], "metrics": {}, "benchmark": None}

    window = _resolve_window(transactions, period)
    if window is None:
        return {"series": [], "metrics": {}, "benchmark": None}
    start_date, window_start = window

    V, C, closes_index = _build_scope_value_cashflow_series(
        transactions, start_date, display_currency=display_ccy
    )
    if V is None:
        return {"series": [], "metrics": {}, "benchmark": None}

    port_daily = _modified_dietz_daily_returns(V, C, window_start)
    if len(port_daily) < 2:
        return {"series": [], "metrics": {}, "benchmark": None}

    bench = resolve_benchmark(db, _benchmark_portfolio(scope), benchmark_id)
    bench_daily =_benchmark_daily_returns(db, bench, start_date, closes_index, display_ccy)
    currency_basis = bench_daily.attrs.get("currency_basis", display_ccy) if bench is not None else display_ccy

    aligned = pd.DataFrame({"p": port_daily, "b": bench_daily}).dropna()
    if aligned.empty:
        return {
            "series": [],
            "metrics": {},
            "benchmark": {"id": str(bench.public_id), "name": bench.name, "kind": bench.kind} if bench else None,
            "period": period,
            "currency": display_ccy,
            "currency_basis": currency_basis,
        }

    port_cum = (1 + aligned["p"]).cumprod() - 1
    bench_cum = (1 + aligned["b"]).cumprod() - 1
    active_cum = port_cum - bench_cum

    series = [
        {
            "date": str(idx.date()),
            "portfolio_pct": round(float(port_cum.loc[idx]) * 100, 2),
            "benchmark_pct": round(float(bench_cum.loc[idx]) * 100, 2),
            "active_pct": round(float(active_cum.loc[idx]) * 100, 2),
        }
        for idx in aligned.index
    ]

    metrics = _benchmark_compare_metrics(aligned["p"], aligned["b"])
    metrics["portfolio_return"] = round(float(port_cum.iloc[-1]) * 100, 2)
    metrics["benchmark_return"] = round(float(bench_cum.iloc[-1]) * 100, 2)
    metrics["active_return"] = round(metrics["portfolio_return"] - metrics["benchmark_return"], 2)

    return {
        "period": period,
        "currency": display_ccy,
        "currency_basis": currency_basis,
        "benchmark": {"id": str(bench.public_id), "name": bench.name, "kind": bench.kind} if bench else None,
        "series": series,
        "metrics": metrics,
    }
