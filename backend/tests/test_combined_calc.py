"""Combined portfolio view, calculation core (plan 2026-12-01, Task 2).

Rule: every portfolio is computed on its own, exactly as today, and the
results are then added up. The owner's worked examples (spec "Calculation
rules") are the acceptance tests here.
"""

import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from datetime import date
from unittest.mock import patch

import pandas as pd
import pytest

from broker_cash import PortfolioCash, networth_cash
from models import BrokerBalance, Portfolio
from routers import analytics
from routers.analytics import _build_scope_value_cashflow_series
from routers.portfolio import _build_holdings, _build_holdings_single, get_summary
from tests.helpers import make_txn


# --------------------------------------------------------------------------
# Holdings: owner's examples 1-3 and single-portfolio equivalence
# --------------------------------------------------------------------------

def test_example1_weighted_average():
    rows = [
        make_txn("AAPL", "buy", 10, 100.0, portfolio_id=1, date=date(2024, 1, 2)),
        make_txn("AAPL", "buy", 30, 140.0, portfolio_id=2, date=date(2024, 1, 3)),
    ]
    h = _build_holdings(rows)
    assert h["AAPL"]["shares"] == 40
    assert h["AAPL"]["cost"] == 5200
    assert h["AAPL"]["cost"] / h["AAPL"]["shares"] == 130


def test_example2_sell_stays_in_portfolio():
    rows = [
        make_txn("AAPL", "buy", 10, 100.0, portfolio_id=1, date=date(2024, 1, 2)),
        make_txn("AAPL", "buy", 10, 200.0, portfolio_id=1, date=date(2024, 1, 3)),
        make_txn("AAPL", "buy", 10, 120.0, portfolio_id=2, date=date(2024, 1, 4)),
        make_txn("AAPL", "sell", 10, 180.0, portfolio_id=1, date=date(2024, 1, 5)),
    ]
    h = _build_holdings(rows)["AAPL"]
    # Sold at T212's own average 150, never at a blended 140.
    assert h["realized_pnl"] == pytest.approx(300)
    assert h["shares"] == 20
    assert h["cost"] == pytest.approx(2700)  # avg 135


def test_example3_oversell_not_offset():
    rows = [
        make_txn("MSFT", "buy", 10, 50.0, portfolio_id=1, date=date(2024, 1, 2)),
        # P2 never held MSFT: this sell is skipped, P1's shares are untouched.
        make_txn("MSFT", "sell", 5, 60.0, portfolio_id=2, date=date(2024, 1, 3)),
    ]
    h = _build_holdings(rows)["MSFT"]
    assert h["shares"] == 10
    assert h["realized_pnl"] == 0
    assert h["cost"] == 500


def test_closed_filter_applies_after_merge():
    # P1 fully sold AAPL, P2 still holds it: merged shares > 0, so it stays.
    rows = [
        make_txn("AAPL", "buy", 10, 100.0, portfolio_id=1, date=date(2024, 1, 2)),
        make_txn("AAPL", "sell", 10, 110.0, portfolio_id=1, date=date(2024, 1, 3)),
        make_txn("AAPL", "buy", 5, 120.0, portfolio_id=2, date=date(2024, 1, 4)),
        make_txn("TSLA", "buy", 1, 10.0, portfolio_id=1, date=date(2024, 1, 2)),
        make_txn("TSLA", "sell", 1, 12.0, portfolio_id=2, date=date(2024, 1, 3)),
    ]
    active = _build_holdings(rows)
    assert active["AAPL"]["shares"] == 5
    assert active["AAPL"]["realized_pnl"] == pytest.approx(100)
    closed = _build_holdings(rows, include_closed=True)
    assert set(closed) == {"AAPL", "TSLA"}


def _ledger_fixtures():
    rows = [
        make_txn("AAPL", "buy", 10, 100.0, date=date(2024, 1, 2), fx_to_czk=22.0),
        make_txn("AAPL", "buy", 5, 120.0, date=date(2024, 2, 2), fx_to_czk=23.0),
        make_txn("AAPL", "sell", 8, 130.0, date=date(2024, 3, 2), fx_to_czk=24.0),
        make_txn("AAPL", "dividend", 0, 0.0, amount=12.0, date=date(2024, 3, 5), fx_to_czk=24.0),
        make_txn("MSFT", "buy", 3, 300.0, date=date(2024, 1, 9), fx_to_czk=22.0),
        make_txn("MSFT", "sell", 3, 310.0, date=date(2024, 4, 9), fx_to_czk=24.0),
        make_txn("GNPX", "buy", 4, 1.0, currency="EUR", date=date(2024, 1, 20), fx_to_czk=25.0),
        make_txn(None, "deposit", None, None, amount=1000.0, date=date(2024, 1, 1)),
        make_txn("AAPL", "split_open", 2, None, date=date(2024, 5, 1)),
    ]
    return rows


@pytest.mark.parametrize("display_ccy", [None, "USD", "CZK"])
def test_single_portfolio_identical(display_ccy):
    rows = _ledger_fixtures()
    with patch("routers.portfolio.bulk_fetch_fx", return_value={}), \
         patch("routers.portfolio._live_fx_to_czk", return_value=24.0):
        for include_closed in (False, True):
            got = _build_holdings(rows, include_closed=include_closed, display_ccy=display_ccy)
            want = _build_holdings_single(rows, include_closed=True, display_ccy=display_ccy)
            if not include_closed:
                want = {k: v for k, v in want.items() if v["shares"] > 0.0001}
            assert got == want
            assert list(got) == list(want)


def test_empty_and_cash_only():
    assert _build_holdings([]) == {}
    assert _build_holdings([make_txn(None, "deposit", None, None, amount=5.0)]) == {}


def test_shared_display_fx_is_used_for_every_group():
    rows = [
        make_txn("AAPL", "buy", 1, 100.0, portfolio_id=1, fx_to_czk=20.0),
        make_txn("AAPL", "buy", 1, 100.0, portfolio_id=2, fx_to_czk=20.0),
    ]

    class Fx:
        display = "CZK"
        calls = 0

        def rate(self, ccy, on, snapshot=None):
            Fx.calls += 1
            return 2.0

    h = _build_holdings(rows, display_ccy="CZK", display_fx=Fx())["AAPL"]
    assert h["cost"] == 400.0  # both portfolios converted by the one shared fx
    assert h["cost_native"] == 200.0
    assert Fx.calls == 2


# --------------------------------------------------------------------------
# Value / cash-flow series: owner's example 5 and Review Focus 1, 2, 5
# --------------------------------------------------------------------------

def _idx(*days):
    return pd.DatetimeIndex([pd.Timestamp(d) for d in days])


def _fake_builder(per_portfolio, calls=None):
    """Stand-in for _build_value_cashflow_series keyed by the rows' portfolio."""
    def build(transactions, start_date, display_currency="USD"):
        pid = transactions[0].portfolio_id
        if calls is not None:
            calls.append((sorted({t.portfolio_id for t in transactions}),
                          start_date, display_currency, list(transactions)))
        v, c = per_portfolio[pid]
        return v, c, v.index
    return build


def _rows(*pids):
    return [make_txn("AAPL", "buy", 1, 1.0, portfolio_id=p) for p in pids]


D = date(2024, 1, 1)


def test_example5_combined_series_weighted_by_money():
    idx = _idx("2024-01-02", "2024-01-03")
    p1 = (pd.Series([100000.0, 110000.0], index=idx), pd.Series([0.0, 0.0], index=idx))
    p2 = (pd.Series([10000.0, 8000.0], index=idx), pd.Series([0.0, 0.0], index=idx))
    with patch.object(analytics, "_build_value_cashflow_series", _fake_builder({1: p1, 2: p2})):
        V, C, index = _build_scope_value_cashflow_series(_rows(1, 2), D)
    assert list(V) == [110000.0, 118000.0]
    assert list(C) == [0.0, 0.0]
    assert list(index) == list(idx)
    assert (V.iloc[1] - V.iloc[0]) / V.iloc[0] == pytest.approx(0.0727, abs=1e-4)
    # Weighted by money, not the average of +10 % and -20 %.
    assert (V.iloc[1] / V.iloc[0] - 1) > (0.10 + -0.20) / 2 + 0.1


def test_combined_series_carries_values_across_calendars():
    i1 = _idx("2024-01-02", "2024-01-03", "2024-01-04")
    i2 = _idx("2024-01-02", "2024-01-04")  # exchange closed on the 3rd
    p1 = (pd.Series([100.0, 101.0, 102.0], index=i1), pd.Series([0.0, 0.0, 0.0], index=i1))
    p2 = (pd.Series([50.0, 52.0], index=i2), pd.Series([5.0, 2.0], index=i2))
    with patch.object(analytics, "_build_value_cashflow_series", _fake_builder({1: p1, 2: p2})):
        V, C, index = _build_scope_value_cashflow_series(_rows(1, 2), D)
    assert list(index) == list(i1)
    # No dip on the 3rd: P2 keeps its last value (the 2nd), cash flow is not carried.
    assert V[pd.Timestamp("2024-01-03")] == 101.0 + 50.0
    assert list(V) == [150.0, 151.0, 154.0]
    assert list(C) == [5.0, 0.0, 2.0]


def test_combined_series_late_portfolio_contributes_zero():
    i1 = _idx("2024-01-02", "2024-01-03", "2024-01-04")
    i2 = _idx("2024-01-04")  # first transaction after the window start
    p1 = (pd.Series([100.0, 101.0, 102.0], index=i1), pd.Series([0.0, 0.0, 0.0], index=i1))
    p2 = (pd.Series([40.0], index=i2), pd.Series([40.0], index=i2))
    with patch.object(analytics, "_build_value_cashflow_series", _fake_builder({1: p1, 2: p2})):
        V, C, _ = _build_scope_value_cashflow_series(_rows(1, 2), D)
    assert V[pd.Timestamp("2024-01-02")] == 100.0
    assert not V.isna().any()
    assert not C.isna().any()
    assert list(V) == [100.0, 101.0, 142.0]
    assert list(C) == [0.0, 0.0, 40.0]


def test_combined_series_keeps_each_portfolio_mode():
    idx = _idx("2024-01-02", "2024-01-03")
    p1 = (pd.Series([10.0, 11.0], index=idx), pd.Series([0.0, 0.0], index=idx))
    p2 = (pd.Series([20.0, 21.0], index=idx), pd.Series([0.0, 0.0], index=idx))
    deposit = make_txn(None, "deposit", None, None, amount=100.0, portfolio_id=1)
    buy1 = make_txn("AAPL", "buy", 1, 1.0, portfolio_id=1)
    buy2 = make_txn("MSFT", "buy", 1, 1.0, portfolio_id=2)
    calls: list = []
    with patch.object(analytics, "_build_value_cashflow_series",
                      _fake_builder({1: p1, 2: p2}, calls)):
        _build_scope_value_cashflow_series([buy1, deposit, buy2], D, "EUR")
    assert len(calls) == 2
    by_pid = {c[0][0]: c for c in calls}
    # P1 (with the deposit) and P2 (trades only) are each built from their own rows.
    assert by_pid[1][3] == [buy1, deposit]
    assert by_pid[2][3] == [buy2]
    assert all(len(c[0]) == 1 for c in calls)
    assert all(c[1] == D and c[2] == "EUR" for c in calls)


def test_combined_series_single_group_unchanged():
    idx = _idx("2024-01-02", "2024-01-03")
    v = pd.Series([1.0, 2.0], index=idx)
    c = pd.Series([1.0, 0.0], index=idx)
    with patch.object(analytics, "_build_value_cashflow_series",
                      lambda *a, **k: (v, c, idx)):
        out = _build_scope_value_cashflow_series(_rows(1, 1), D)
    assert out[0] is v and out[1] is c and out[2] is idx


def test_combined_series_none_cases():
    idx = _idx("2024-01-02")
    p1 = (pd.Series([1.0], index=idx), pd.Series([0.0], index=idx))

    def build(transactions, start_date, display_currency="USD"):
        pid = transactions[0].portfolio_id
        if pid == 2:
            return None, None, None
        return p1[0], p1[1], p1[0].index

    with patch.object(analytics, "_build_value_cashflow_series", build):
        # One portfolio without price data is skipped, the other still counts.
        V, C, index = _build_scope_value_cashflow_series(_rows(1, 2), D)
        assert list(V) == [1.0]
        # Every group without data -> (None, None, None).
        assert _build_scope_value_cashflow_series(_rows(2), D) == (None, None, None)
    assert _build_scope_value_cashflow_series([], D) == (None, None, None)


# --------------------------------------------------------------------------
# networth_cash: the get_summary rule, per portfolio
# --------------------------------------------------------------------------

def _portfolio(db, workspace, name):
    p = Portfolio(workspace_id=workspace.id, name=name)
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def test_networth_cash_matches_summary_rule(db_session, test_workspace, default_portfolio):
    t212 = default_portfolio
    ibkr = _portfolio(db_session, test_workspace, "IBKR")
    bare = _portfolio(db_session, test_workspace, "Trades only")
    db_session.add(BrokerBalance(
        workspace_id=t212.workspace_id, portfolio_id=t212.id, broker="trading212",
        base_currency="USD", cash=1000.0, as_of=date(2026, 9, 20),
    ))
    t212_rows: list = []
    ibkr_rows = [
        make_txn(None, "deposit", 0, 0, amount=500.0, currency="USD",
                 date=date(2024, 1, 1), portfolio_id=ibkr.id),
    ]
    bare_rows = [make_txn("AAPL", "buy", 10, 100.0, portfolio_id=bare.id)]
    db_session.add_all(ibkr_rows + bare_rows)
    db_session.commit()

    cases = [
        (t212, t212_rows, "broker", 1000.0),
        (ibkr, ibkr_rows, "ledger", 500.0),
        (bare, bare_rows, "none", 0.0),
    ]
    for portfolio, rows, source, amount in cases:
        got = networth_cash(db_session, portfolio, rows, "USD")
        assert isinstance(got, PortfolioCash)
        assert got.portfolio is portfolio
        assert got.source == source
        assert got.amount == pytest.approx(amount)
        with patch("market_data.get_infos", return_value={
                "AAPL": {"currentPrice": 100.0, "currency": "USD"}}), \
             patch("routers.portfolio.yf.download", return_value=pd.DataFrame()):
            s = get_summary(currency="USD", db=db_session, portfolio=portfolio)
        assert got.amount == pytest.approx(s["cash"])
        assert got.accrued == pytest.approx(s["accrued_interest"])
        assert got.source == s["cash_source"]
        assert (got.as_of.isoformat() if got.as_of else None) == s["cash_as_of"]
        assert (got.updated_at.isoformat() if got.updated_at else None) == s["cash_updated_at"]
