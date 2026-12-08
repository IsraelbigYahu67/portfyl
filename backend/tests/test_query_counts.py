"""N+1 guards: the main list/summary endpoints send a fixed number of SQL
statements however many rows they return (plan 2026-12-03 roadmap, W4 item 56).

Each test seeds a small and then a larger data set and compares the statement
counts: an endpoint without an N+1 sends the same number for both.
`tests/helpers.py::count_queries` does the counting.
"""

from __future__ import annotations

from datetime import date
from unittest.mock import patch

import pandas as pd
import pytest

from models import (
    Benchmark,
    BenchmarkComponent,
    Portfolio,
    PriceAlert,
    TradeNote,
    Watchlist,
    WatchlistItem,
)
from routers.alerts import list_alerts
from routers.benchmarks import list_benchmarks
from routers.cash import list_cash
from routers.notes import get_all_notes
from routers.portfolio import (
    get_dividends,
    get_holdings,
    get_summary,
    get_transactions,
    get_transactions_page,
)
from routers.portfolios import list_portfolios
from routers.watchlists import list_watchlists
from tenancy import PortfolioScope
from tests.helpers import count_queries, make_txn, query_count_growth

SMALL, LARGE = 2, 8


def _scope(portfolio):
    return PortfolioScope((portfolio,), portfolio.workspace_id, False)


@pytest.fixture
def stubbed_market():
    """No network: quotes and FX are canned."""
    patches = (
        patch("market_data.get_infos", return_value={}),
        patch("routers.portfolio._fetch_price_and_info",
              side_effect=lambda t: (100.0, t, "USD")),
        patch("routers.portfolio._live_fx_to_czk", return_value=20.0),
        patch("routers.portfolio.yf.download", return_value=pd.DataFrame()),
        patch("routers.portfolio._two_day_closes", return_value={}),
        patch("market_data.ticker_attrs", return_value={}),
    )
    for p in patches:
        p.start()
    yield
    for p in patches:
        p.stop()


def _assert_flat(counts: tuple[int, int], label: str) -> None:
    small, large = counts
    assert small == large, (
        f"{label}: {small} statements for {SMALL} rows but {large} for {LARGE}: N+1"
    )


def _seed_trades(db, portfolio_id, start, n, *, cash=False):
    rows = []
    for i in range(start, start + n):
        if cash:
            rows.append(make_txn(
                ticker=None, type="deposit", shares=0, price=0, amount=100 + i,
                currency="USD", date=date(2024, 1, 1), portfolio_id=portfolio_id,
                fx_to_czk=22.0,
            ))
        else:
            rows.append(make_txn(
                f"T{i}", "buy", 10, 100.0, date=date(2024, 1, 2),
                portfolio_id=portfolio_id, fx_to_czk=22.0,
            ))
    db.add_all(rows)
    db.commit()
    return rows


def _grow_trades(db, pid, **kw):
    seeded = {"n": 0}

    def build(n):
        _seed_trades(db, pid, seeded["n"], n, **kw)
        seeded["n"] += n

    return build


def test_holdings_query_count_is_flat(db_session, pid, default_portfolio, stubbed_market):
    counts = query_count_growth(
        db_session, _grow_trades(db_session, pid),
        lambda: get_holdings(currency="USD", db=db_session, scope=_scope(default_portfolio)),
        SMALL, LARGE,
    )
    _assert_flat(counts, "holdings")


def test_summary_query_count_is_flat(db_session, pid, default_portfolio, stubbed_market):
    counts = query_count_growth(
        db_session, _grow_trades(db_session, pid),
        lambda: get_summary(currency="USD", db=db_session, scope=_scope(default_portfolio)),
        SMALL, LARGE,
    )
    _assert_flat(counts, "summary")


def test_dividends_query_count_is_flat(db_session, pid, default_portfolio, stubbed_market):
    counts = query_count_growth(
        db_session, _grow_trades(db_session, pid),
        lambda: get_dividends(db=db_session, scope=_scope(default_portfolio)),
        SMALL, LARGE,
    )
    _assert_flat(counts, "dividends")


def test_transactions_query_count_is_flat(db_session, pid, default_portfolio):
    counts = query_count_growth(
        db_session, _grow_trades(db_session, pid),
        lambda: get_transactions(db=db_session, portfolio=default_portfolio),
        SMALL, LARGE,
    )
    _assert_flat(counts, "transactions")


def test_transactions_page_query_count_is_flat(db_session, pid, default_portfolio):
    counts = query_count_growth(
        db_session, _grow_trades(db_session, pid),
        lambda: get_transactions_page(db=db_session, scope=_scope(default_portfolio)),
        SMALL, LARGE,
    )
    _assert_flat(counts, "transactions page")


def test_cash_list_query_count_is_flat(db_session, pid, default_portfolio):
    counts = query_count_growth(
        db_session, _grow_trades(db_session, pid, cash=True),
        lambda: list_cash(db_session, _scope(default_portfolio)),
        SMALL, LARGE,
    )
    _assert_flat(counts, "cash list")


def test_notes_all_query_count_is_flat(db_session, pid, default_portfolio):
    seeded = {"n": 0}

    def build(n):
        rows = _seed_trades(db_session, pid, seeded["n"], n)
        seeded["n"] += n
        db_session.add_all([
            TradeNote(workspace_id=default_portfolio.workspace_id,
                      transaction_id=t.id, content="note")
            for t in rows
        ])
        db_session.commit()

    counts = query_count_growth(
        db_session, build,
        lambda: get_all_notes(db=db_session, scope=_scope(default_portfolio)),
        SMALL, LARGE,
    )
    _assert_flat(counts, "notes/all")


def test_watchlists_query_count_is_flat(db_session, request_context):
    ws = request_context.workspace.id
    seeded = {"n": 0}

    def build(n):
        for i in range(seeded["n"], seeded["n"] + n):
            w = Watchlist(workspace_id=ws, name=f"List {i}")
            db_session.add(w)
            db_session.flush()
            db_session.add_all([
                WatchlistItem(workspace_id=ws, watchlist_id=w.id, ticker=f"W{i}X{j}")
                for j in range(3)
            ])
        seeded["n"] += n
        db_session.commit()

    with patch("market_data.get_infos", return_value={}):
        counts = query_count_growth(
            db_session, build,
            lambda: list_watchlists(db=db_session, context=request_context),
            SMALL, LARGE,
        )
    _assert_flat(counts, "watchlists")


def test_portfolios_list_query_count_is_flat(db_session, request_context, default_portfolio):
    ws = request_context.workspace.id
    seeded = {"n": 0}

    def build(n):
        for i in range(seeded["n"], seeded["n"] + n):
            p = Portfolio(workspace_id=ws, name=f"P{i}")
            db_session.add(p)
            db_session.flush()
            db_session.add(make_txn("AAPL", portfolio_id=p.id))
        seeded["n"] += n
        db_session.commit()

    counts = query_count_growth(
        db_session, build,
        lambda: list_portfolios(context=request_context, db=db_session),
        SMALL, LARGE,
    )
    _assert_flat(counts, "portfolios list")


def test_alerts_query_count_is_flat(db_session, pid, default_portfolio):
    seeded = {"n": 0}

    def build(n):
        db_session.add_all([
            PriceAlert(workspace_id=default_portfolio.workspace_id, portfolio_id=pid,
                       ticker=f"A{i}", direction="above", target_price=10.0)
            for i in range(seeded["n"], seeded["n"] + n)
        ])
        seeded["n"] += n
        db_session.commit()

    with patch("market_data.get_infos", return_value={}):
        counts = query_count_growth(
            db_session, build,
            lambda: list_alerts(db=db_session, portfolio=default_portfolio),
            SMALL, LARGE,
        )
    _assert_flat(counts, "alerts")


def test_benchmarks_query_count_is_flat(db_session, pid, default_portfolio):
    ws = default_portfolio.workspace_id
    seeded = {"n": 0}

    def build(n):
        for i in range(seeded["n"], seeded["n"] + n):
            b = Benchmark(workspace_id=ws, portfolio_id=pid, name=f"B{i}", kind="blend")
            db_session.add(b)
            db_session.flush()
            db_session.add_all([
                BenchmarkComponent(workspace_id=ws, benchmark_id=b.id, ticker=t, weight=0.5)
                for t in ("SPY", "QQQ")
            ])
        seeded["n"] += n
        db_session.commit()

    counts = query_count_growth(
        db_session, build,
        lambda: list_benchmarks(db=db_session, scope=_scope(default_portfolio)),
        SMALL, LARGE,
    )
    _assert_flat(counts, "benchmarks list")


def test_count_queries_counts_statements(db_session, pid, default_portfolio):
    """The helper itself: it sees real statements."""
    _seed_trades(db_session, pid, 0, 3)
    db_session.refresh(default_portfolio)  # the commit expired it
    with count_queries(db_session) as q:
        get_transactions(db=db_session, portfolio=default_portfolio)
    # the size of the whole list (X-Total-Count) plus the page itself
    assert q.count == 2, q.describe()
    assert all("FROM transactions" in statement for statement in q.statements)


def test_combined_summary_query_count_does_not_grow_with_portfolios(
    db_session, request_context, default_portfolio, stubbed_market
):
    """Combined get_summary: the cash rule used to cost 3 statements per
    portfolio (5 for 2 portfolios, 15 for 7). Preloaded, it is flat."""
    ws = request_context.workspace.id
    portfolios = [default_portfolio]

    def add_portfolios(n):
        for i in range(n):
            p = Portfolio(workspace_id=ws, name=f"P{len(portfolios) + i}")
            db_session.add(p)
            db_session.flush()
            db_session.add(make_txn(
                f"S{p.id}", "buy", 5, 50.0, date=date(2024, 1, 2),
                portfolio_id=p.id, fx_to_czk=22.0))
            portfolios.append(p)
        db_session.commit()
        for p in portfolios:  # the commit expired them; a request loads them fresh
            db_session.refresh(p)

    def run():
        scope = PortfolioScope(tuple(portfolios), ws, True)
        get_summary(currency="USD", db=db_session, scope=scope)

    add_portfolios(1)
    with count_queries(db_session) as small:
        run()
    add_portfolios(5)
    with count_queries(db_session) as large:
        run()
    assert small.count == large.count, (
        f"combined summary: {small.count} statements for 2 portfolios but "
        f"{large.count} for 7: N+1: {large.describe()}")


def test_combined_scope_query_count_does_not_grow_with_portfolios(
    db_session, request_context, default_portfolio, stubbed_market
):
    """Combined view: more portfolios in the scope must not add statements
    to the list endpoints."""
    ws = request_context.workspace.id
    portfolios = [default_portfolio]

    def scope():
        return PortfolioScope(tuple(portfolios), ws, True)

    def build(n):
        for _ in range(n):
            p = Portfolio(workspace_id=ws, name=f"C{len(portfolios)}")
            db_session.add(p)
            db_session.flush()
            portfolios.append(p)
            db_session.add_all([
                make_txn("AAPL", portfolio_id=p.id, fx_to_czk=22.0),
                make_txn(ticker=None, type="deposit", shares=0, price=0, amount=50,
                         currency="USD", portfolio_id=p.id, fx_to_czk=22.0),
            ])
        db_session.commit()
        for p in portfolios:  # the commit expired them; a request loads them fresh
            db_session.refresh(p)

    build(1)
    runs = {
        "combined transactions page": lambda: get_transactions_page(db=db_session, scope=scope()),
        "combined cash list": lambda: list_cash(db_session, scope()),
        "combined notes": lambda: get_all_notes(db=db_session, scope=scope()),
        "combined holdings": lambda: get_holdings(currency="USD", db=db_session, scope=scope()),
    }
    before = {}
    for label, run in runs.items():
        with count_queries(db_session) as q:
            run()
        before[label] = q.count
    build(6)
    for label, run in runs.items():
        with count_queries(db_session) as q:
            run()
        _assert_flat((before[label], q.count), label)


# --- allocation and analytics (W4 item 56, second half) --------------------------------------


@pytest.fixture
def stubbed_analytics():
    """No network for the allocation and analytics endpoints: quotes, infos,
    close panels and FX are canned."""
    def panel(yf_tickers, start, keep_split=None):
        index = pd.bdate_range("2024-01-02", periods=60)
        return pd.DataFrame(
            {t: [100.0 + (i * (k + 1)) % 7 for i in range(len(index))]
             for k, t in enumerate(yf_tickers)},
            index=index,
        )

    def infos(tickers):
        return {t: {"currentPrice": 100.0, "currency": "USD", "sector": "Technology",
                    "country": "United States", "quoteType": "EQUITY"} for t in tickers}

    patches = (
        patch("market_data.get_infos", side_effect=infos),
        patch("routers.analytics._load_close_panel", side_effect=panel),
        patch("routers.analytics._fx_to_usd_series", return_value={}),
        patch("routers.portfolio._live_fx_to_czk", return_value=20.0),
        patch("routers.portfolio._live_to_usd", return_value=1.0),
    )
    for p in patches:
        p.start()
    yield
    for p in patches:
        p.stop()


def test_sector_breakdown_query_count_is_flat(db_session, pid, default_portfolio, stubbed_analytics):
    from routers.analytics import sector_breakdown

    counts = query_count_growth(
        db_session, _grow_trades(db_session, pid),
        lambda: sector_breakdown(currency="USD", db=db_session, scope=_scope(default_portfolio)),
        SMALL, LARGE,
    )
    _assert_flat(counts, "allocation (sector breakdown)")


def test_sector_breakdown_with_cash_query_count_is_flat(
    db_session, pid, default_portfolio, stubbed_analytics
):
    """Cash rows add the Cash slice; more of them must not add statements."""
    from routers.analytics import sector_breakdown

    counts = query_count_growth(
        db_session, _grow_trades(db_session, pid, cash=True),
        lambda: sector_breakdown(currency="USD", db=db_session, scope=_scope(default_portfolio)),
        SMALL, LARGE,
    )
    _assert_flat(counts, "allocation (cash rows)")


def test_correlation_query_count_is_flat(db_session, pid, default_portfolio, stubbed_analytics):
    from routers.analytics import correlation_matrix

    def run():
        result = correlation_matrix(period="1y", db=db_session, portfolio=default_portfolio)
        assert result["tickers"], "the guard must run the real calculation, not return empty"

    counts = query_count_growth(
        db_session, _grow_trades(db_session, pid), run, SMALL, LARGE,
    )
    _assert_flat(counts, "analytics (correlation)")


def test_risk_metrics_query_count_is_flat(db_session, pid, default_portfolio, stubbed_analytics):
    from routers.analytics import risk_metrics

    def run():
        result = risk_metrics(period="all", benchmark_id=None, currency="USD",
                              db=db_session, scope=_scope(default_portfolio))
        assert result.get("trading_days"), "the guard must run the real calculation, not return {}"

    counts = query_count_growth(
        db_session, _grow_trades(db_session, pid), run, SMALL, LARGE,
    )
    _assert_flat(counts, "analytics (risk metrics)")


def test_combined_allocation_query_count_does_not_grow_with_portfolios(
    db_session, request_context, default_portfolio, stubbed_analytics
):
    """Combined view: the allocation page's statement count is the same for 2
    portfolios as for 7 (each portfolio's cash is read in one query set, not
    one per holding)."""
    from routers.analytics import sector_breakdown

    ws = request_context.workspace.id
    portfolios = [default_portfolio]

    def build(n):
        for _ in range(n):
            p = Portfolio(workspace_id=ws, name=f"A{len(portfolios)}")
            db_session.add(p)
            db_session.flush()
            portfolios.append(p)
            db_session.add_all([
                make_txn("AAPL", portfolio_id=p.id, fx_to_czk=22.0),
                make_txn(ticker=None, type="deposit", shares=0, price=0, amount=50,
                         currency="USD", portfolio_id=p.id, fx_to_czk=22.0),
            ])
        db_session.commit()
        for p in portfolios:
            db_session.refresh(p)

    def run():
        scope = PortfolioScope(tuple(portfolios), ws, True)
        result = sector_breakdown(currency="USD", db=db_session, scope=scope)
        assert result["total_value"] > 0

    build(1)
    with count_queries(db_session) as q:
        run()
    small = q.count
    build(5)
    with count_queries(db_session) as q:
        run()
    _assert_flat((small, q.count), "combined allocation")
