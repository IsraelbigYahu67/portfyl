"""The performance chart must be in the currency its label says.

`_usd_series_to_display` used to convert only to CZK, so with EUR, GBP or PLN
selected the chart showed USD numbers under a EUR/GBP/PLN label. These tests use
synthetic USD series and a stand-in FX source.
"""

from __future__ import annotations

from datetime import date
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

from routers.analytics import DISPLAY_CURRENCIES, _usd_series_to_display

IDX = pd.bdate_range("2024-01-01", periods=10)
V_USD = pd.Series(np.linspace(1000.0, 1100.0, len(IDX)), index=IDX)
C_USD = pd.Series([1000.0] + [0.0] * (len(IDX) - 1), index=IDX)
START = date(2024, 1, 1)
# 1 unit of the currency in USD.
TO_USD = {"CZK": 0.04, "EUR": 1.10, "GBP": 1.25, "PLN": 0.25}


def _fx(currencies, _start, index):
    return {c: pd.Series(TO_USD[c], index=index) for c in currencies if c in TO_USD}


@pytest.mark.parametrize("display", ["CZK", "EUR", "GBP", "PLN"])
def test_converts_to_every_offered_display_currency(display):
    with patch("routers.analytics._fx_to_usd_series", side_effect=_fx):
        V, C = _usd_series_to_display(V_USD, C_USD, START, display)
    assert V.iloc[0] == pytest.approx(1000.0 / TO_USD[display])
    assert V.iloc[-1] == pytest.approx(1100.0 / TO_USD[display])
    assert C.iloc[0] == pytest.approx(1000.0 / TO_USD[display])
    assert C.iloc[1:].abs().sum() == 0.0


def test_lowercase_currency_is_accepted():
    with patch("routers.analytics._fx_to_usd_series", side_effect=_fx):
        V, _ = _usd_series_to_display(V_USD, C_USD, START, "eur")
    assert V.iloc[0] == pytest.approx(1000.0 / TO_USD["EUR"])


@pytest.mark.parametrize("display", ["USD", "usd", "", None, "JPY"])
def test_usd_and_unknown_currencies_stay_usd(display):
    with patch("routers.analytics._fx_to_usd_series", side_effect=_fx):
        V, C = _usd_series_to_display(V_USD, C_USD, START, display)
    pd.testing.assert_series_equal(V, V_USD)
    pd.testing.assert_series_equal(C, C_USD)


def test_falls_back_to_the_live_rate_without_fx_history():
    with patch("routers.analytics._fx_to_usd_series", return_value={}), \
         patch("routers.analytics._ccy_to_usd", return_value=1.10):
        V, _ = _usd_series_to_display(V_USD, C_USD, START, "EUR")
    assert V.iloc[0] == pytest.approx(1000.0 / 1.10)


def test_returns_usd_when_no_rate_exists_at_all():
    with patch("routers.analytics._fx_to_usd_series", return_value={}), \
         patch("routers.analytics._ccy_to_usd", return_value=0.0):
        V, C = _usd_series_to_display(V_USD, C_USD, START, "EUR")
    pd.testing.assert_series_equal(V, V_USD)
    pd.testing.assert_series_equal(C, C_USD)


def test_offered_currencies_match_the_settings_list():
    assert DISPLAY_CURRENCIES == {"USD", "CZK", "EUR", "GBP", "PLN"}
