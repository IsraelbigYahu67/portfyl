"""Period money-weighted return (``pnl_mwrr``) used by GET /portfolio/performance.

The helper is pure, so it is tested with synthetic series and no database.
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import numpy as np
import pandas as pd
import pytest

from routers.portfolio import _period_mwrr_series


def _series(vals, flows=None, start="2024-01-01"):
    idx = pd.date_range(start, periods=len(vals), freq="D")
    v = pd.Series([float(x) for x in vals], index=idx)
    f = pd.Series([float(x) for x in (flows or [0] * len(vals))], index=idx)
    return v, f


def _twr_pct(v, f):
    """Chain daily sub-period returns (flow assumed to arrive at the day's start)."""
    total = 1.0
    for i in range(1, len(v)):
        total *= (v.iloc[i] - f.iloc[i]) / v.iloc[i - 1]
    return (total - 1.0) * 100.0


def _solve_period_return(v, f, j):
    """Independent bisection of V0*(1+R) + sum C_i*(1+R)^(1-tau_i) = V_j."""
    days = (v.index - v.index[0]).days.to_numpy(dtype=float)
    T = days[j]
    v0, vd = v.iloc[0], v.iloc[j]
    flows = [(days[i] / T, f.iloc[i]) for i in range(1, j + 1) if f.iloc[i] != 0]

    def g(r):
        return v0 * (1 + r) + sum(c * (1 + r) ** (1 - tau) for tau, c in flows) - vd

    lo, hi = -0.99, 10.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if g(lo) * g(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def test_first_row_is_zero_and_length_matches():
    v, f = _series([1000, 1010, 1020])
    out = _period_mwrr_series(v, f)
    assert len(out) == 3
    assert out[0] == 0.0


def test_empty_series():
    assert _period_mwrr_series(pd.Series([], dtype=float), pd.Series([], dtype=float)) == []


def test_no_flows_equals_simple_return_and_twr():
    v, f = _series([1000, 1050, 990, 1100, 1210])
    out = _period_mwrr_series(v, f)
    for i in range(1, len(v)):
        simple = (v.iloc[i] / v.iloc[0] - 1.0) * 100.0
        assert out[i] == pytest.approx(simple, abs=0.006)
        assert out[i] == pytest.approx(_twr_pct(v.iloc[: i + 1], f.iloc[: i + 1]), abs=0.006)
    assert out[-1] == pytest.approx(21.0, abs=0.006)


def test_deposit_before_a_rise_gives_mwrr_above_twr():
    # 1000 flat, +1000 deposited on day 2, then +10 %.
    v, f = _series([1000, 1000, 2000, 2200], flows=[0, 0, 1000, 0])
    twr = _twr_pct(v, f)
    assert twr == pytest.approx(10.0)
    out = _period_mwrr_series(v, f)
    assert out[-1] > twr + 1.0
    # Before the rise nothing was earned.
    assert out[2] == pytest.approx(0.0, abs=0.006)


def test_deposit_before_a_drop_gives_mwrr_below_twr():
    v, f = _series([1000, 1000, 2000, 1800], flows=[0, 0, 1000, 0])
    twr = _twr_pct(v, f)
    assert twr == pytest.approx(-10.0)
    out = _period_mwrr_series(v, f)
    assert out[-1] < twr - 1.0


def test_hand_checked_case_closed_form():
    # V0=1000, +1000 on day 5, value 2200 on day 10 (tau = 0.5):
    # 1000*s^2 + 1000*s = 2200 with s = sqrt(1+R)  ->  s = (-1 + sqrt(9.8)) / 2
    vals = [1000.0] * 11
    flows = [0.0] * 11
    flows[5] = 1000.0
    vals[5:10] = [2000.0] * 5
    vals[10] = 2200.0
    v, f = _series(vals, flows)
    s = (-1.0 + math.sqrt(1.0 + 4.0 * 2.2)) / 2.0
    expected = (s * s - 1.0) * 100.0
    out = _period_mwrr_series(v, f)
    assert out[-1] == pytest.approx(expected, abs=0.006)


def test_last_row_satisfies_the_equation():
    rng = np.random.default_rng(7)
    n = 40
    flows = [0.0] * n
    for i in rng.choice(np.arange(1, n), size=6, replace=False):
        flows[int(i)] = float(rng.choice([-300.0, 500.0, 800.0]))
    vals = [2000.0]
    for i in range(1, n):
        vals.append(vals[-1] * (1.0 + rng.normal(0.0, 0.01)) + flows[i])
    v, f = _series(vals, flows)
    out = _period_mwrr_series(v, f)
    for j in (n - 1, n // 2, 5):
        expected = _solve_period_return(v, f, j) * 100.0
        assert out[j] == pytest.approx(expected, abs=0.006)
    # Plug the returned value back into the equation (limited by 2-decimal rounding).
    r = out[-1] / 100.0
    days = (v.index - v.index[0]).days.to_numpy(dtype=float)
    lhs = v.iloc[0] * (1 + r) + sum(
        f.iloc[i] * (1 + r) ** (1 - days[i] / days[-1]) for i in range(1, n) if f.iloc[i]
    )
    assert lhs == pytest.approx(v.iloc[-1], rel=1e-4)


def test_withdrawal_is_handled():
    v, f = _series([2000, 2000, 1000, 1100], flows=[0, 0, -1000, 0])
    out = _period_mwrr_series(v, f)
    expected = _solve_period_return(v, f, 3) * 100.0
    assert out[-1] == pytest.approx(expected, abs=0.006)
    assert out[-1] > 0


def test_zero_capital_is_none_and_first_row_zero():
    v, f = _series([0, 0, 100])
    out = _period_mwrr_series(v, f)
    assert out[0] == 0.0
    assert out[1] is None
    assert out[2] is None


def test_zero_start_value_with_later_deposit_is_computed():
    # Start empty, deposit 100 on day 1, then 10 % up in one day. Over the 2-day
    # window the capital worked for half of it: 100 * (1+R)^0.5 = 110 -> R = 21 %.
    v, f = _series([0, 100, 110], flows=[0, 100, 0])
    out = _period_mwrr_series(v, f)
    assert out[0] == 0.0
    assert out[1] is None  # no capital at work yet (flow arrives on the last day)
    assert out[2] == pytest.approx(21.0, abs=0.006)


def test_short_window_is_not_annualised():
    v, f = _series([1000, 1002, 1004, 1006, 1007, 1008, 1009, 1010])  # 7 days, +1 %
    out = _period_mwrr_series(v, f)
    assert out[-1] == pytest.approx(1.0, abs=0.006)
    v2, f2 = _series([1000, 1000, 1500, 1515, 1520, 1525, 1530, 1535],
                     flows=[0, 0, 500, 0, 0, 0, 0, 0])
    out2 = _period_mwrr_series(v2, f2)
    assert abs(out2[-1]) < 5.0


def test_total_loss_and_non_converging_cases_do_not_crash():
    v, f = _series([1000, 500, 0])
    out = _period_mwrr_series(v, f)
    assert out[1] == pytest.approx(-50.0, abs=0.006)
    assert out[2] == pytest.approx(-100.0, abs=0.006)


def test_flow_on_first_day_is_ignored():
    # The start-day flow is already inside V0, like cumulative_external skips i == 0.
    v, f = _series([1000, 1100], flows=[500, 0])
    assert _period_mwrr_series(v, f)[-1] == pytest.approx(10.0, abs=0.006)


def test_two_thousand_rows_is_fast():
    rng = np.random.default_rng(1)
    n = 2000
    flows = np.zeros(n)
    pos = rng.choice(np.arange(1, n), size=300, replace=False)
    flows[pos] = rng.choice([-200.0, 300.0, 600.0], size=300)
    vals = [10000.0]
    for i in range(1, n):
        vals.append(max(vals[-1] * (1.0 + rng.normal(0.0004, 0.01)) + flows[i], 100.0))
    v, f = _series(vals, list(flows))
    t0 = time.perf_counter()
    out = _period_mwrr_series(v, f)
    elapsed = time.perf_counter() - t0
    assert len(out) == n
    assert sum(x is not None for x in out) > n * 0.9
    assert elapsed < 0.5, f"too slow: {elapsed:.3f}s"
