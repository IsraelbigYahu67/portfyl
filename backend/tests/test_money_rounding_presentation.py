"""Characterization of the rounding of presented figures (plan W4 item 83).

Written BEFORE the inline `round(x, N)` calls in `jobs.py`, `routers/portfolio.py`,
`routers/market.py` and `routers/analytics.py` were routed through the named
helpers in `money.py`. The expected numbers are deliberately awkward (long
fractions, banker's-rounding ties) so any change of rule or of the number of
places would show up. Each section pins one module's behaviour.
"""
from __future__ import annotations

from datetime import date
from unittest.mock import patch

import pandas as pd


# --- jobs.py -------------------------------------------------------------------

class _FakeTicker:
    def __init__(self, info, dividends):
        self.info = info
        self.dividends = dividends
        self.calendar = None


def _dividend_history(values):
    idx = pd.to_datetime(["2025-01-10", "2025-04-10", "2025-07-10", "2025-10-10"][-len(values):])
    return pd.Series(values, index=idx)


class TestJobsDividendInfoRounding:
    def test_amount_per_share_is_rounded_to_four_places(self):
        import jobs
        fake = _FakeTicker({"dividendYield": 1.23456, "dividendRate": 2.34567},
                           _dividend_history([0.123456789, 0.234565, 0.34567891, 0.456789012]))
        with patch.object(jobs.yf, "Ticker", return_value=fake):
            out = jobs._next_dividend_info("AAPL")
        assert out["amount_per_share"] == 0.4568
        assert out["trailing_yield_pct"] == 1.23
        assert out["frequency"] == "quarterly"

    def test_fallback_amount_from_rate_when_history_is_empty(self):
        import jobs
        fake = _FakeTicker({"dividendYield": 0.5, "dividendRate": 2.34567},
                           pd.Series([], dtype=float, index=pd.to_datetime([])))
        with patch.object(jobs.yf, "Ticker", return_value=fake):
            out = jobs._next_dividend_info("AAPL")
        # dividendRate itself is first rounded to cents (2.35), then used unchanged
        assert out["amount_per_share"] == 2.35
        assert out["frequency"] == "unknown"

    def test_single_payment_history_infers_frequency_from_rate(self):
        import jobs
        fake = _FakeTicker({"dividendYield": 0.5, "dividendRate": 2.34567},
                           _dividend_history([0.5]))
        with patch.object(jobs.yf, "Ticker", return_value=fake):
            out = jobs._next_dividend_info("AAPL")
        assert out["frequency"] == "quarterly"
        assert out["amount_per_share"] == 0.5


class TestJobsUpcomingEstimate:
    def test_est_payment_is_rounded_to_cents(self, db_session, default_portfolio):
        import jobs
        from tests.helpers import TEST_WORKSPACE_ID, make_txn
        db_session.add(make_txn("AAPL", "buy", 7, 100.0, date=date(2024, 1, 15),
                                portfolio_id=default_portfolio.id))
        db_session.commit()
        info = {"ticker": "AAPL", "ex_date": "2026-07-14", "amount_per_share": 0.123456, "frequency": "quarterly"}
        with patch("jobs._next_dividend_info", lambda t: info):
            upcoming = jobs._upcoming_dividends(db_session, TEST_WORKSPACE_ID,
                                                default_portfolio.id, date(2026, 7, 12), 3)
        assert upcoming[0]["est_payment"] == 0.86
        assert upcoming[0]["amount_per_share"] == 0.123456
