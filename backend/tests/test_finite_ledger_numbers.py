"""Application-side guards behind the 0037 CHECK: NaN/Infinity from a file,
a feed or a rate lookup is rejected as a row error before it can reach the DB."""
from __future__ import annotations

import math
from datetime import date
from unittest.mock import patch

import pandas as pd
import pytest

import money
from importers.numbers import parse_number
from routers import portfolio as portfolio_router


@pytest.mark.parametrize("field", money.FINITE_LEDGER_FIELDS)
@pytest.mark.parametrize("bad", [float("nan"), float("inf"), float("-inf")])
def test_require_finite_ledger_row_rejects_non_finite(field, bad):
    row = {"shares": 1.0, "price": 2.0, "amount": None, "cash_amount": 3.0, "fx_to_czk": 1.0}
    row[field] = bad
    with pytest.raises(ValueError, match=field):
        money.require_finite_ledger_row(row)


def test_require_finite_ledger_row_accepts_normal_rows_and_nulls():
    money.require_finite_ledger_row(
        {"shares": 0.0, "price": 1e-9, "amount": None, "cash_amount": -4.0, "fx_to_czk": None}
    )
    money.require_finite_ledger_row({"ticker": "AAPL"})


def test_parse_number_rejects_infinite_floats_and_still_maps_nan_to_none():
    assert parse_number(float("nan"), decimal=".") is None
    with pytest.raises(ValueError):
        parse_number(float("inf"), decimal=".")
    with pytest.raises(ValueError):
        parse_number("inf", decimal=".")
    assert parse_number(1.5, decimal=".") == 1.5


def test_t212_num_treats_infinity_like_an_empty_cell():
    assert portfolio_router._t212_num({"x": "Infinity"}, "x") is None
    assert portfolio_router._t212_num({"x": float("-inf")}, "x") is None
    assert portfolio_router._t212_num({"x": float("nan")}, "x") is None
    assert portfolio_router._t212_num({"x": "2.5"}, "x") == 2.5


def test_t212_csv_with_infinite_price_is_a_row_error_not_a_ledger_row():
    df = pd.DataFrame([{
        "action": "Market buy", "time": "2026-03-02 10:00:00", "ticker": "AAPL",
        "no. of shares": 1.0, "price / share": "Infinity", "currency (price / share)": "USD",
        "exchange rate": 1.0, "total": 100.0, "currency (total)": "CZK",
    }])
    rows, _skipped, errors = portfolio_router._normalize_t212_detailed(df)
    assert not rows
    assert any("shares and price are required" in e for e in errors)


def test_fx_lookup_never_returns_a_non_finite_rate():
    import fx

    inf_series = pd.Series([float("inf")], index=pd.to_datetime(["2026-03-01"]))
    nan_series = pd.Series([float("nan")], index=pd.to_datetime(["2026-03-01"]))
    for series in (inf_series, nan_series):
        with patch.object(fx, "_load_series", return_value=series):
            assert fx.fetch_fx_to_czk("USD", date(2026, 3, 2)) is None
            assert fx.bulk_fetch_fx([("USD", date(2026, 3, 2))]) == {}
    ok = pd.Series([23.0], index=pd.to_datetime(["2026-03-01"]))
    with patch.object(fx, "_load_series", return_value=ok):
        assert fx.fetch_fx_to_czk("USD", date(2026, 3, 2)) == 23.0
        assert math.isclose(fx.bulk_fetch_fx([("USD", date(2026, 3, 2))])[("USD", date(2026, 3, 2))], 23.0)


def _provider_row(**overrides) -> dict:
    row = {"ticker": "AAPL", "type": "buy", "shares": 1.0, "price": 10.0, "currency": "USD",
           "date": date(2026, 3, 2), "fx_to_czk": 23.0, "source": "ibkr"}
    row.update(overrides)
    return row


@pytest.mark.parametrize("field", ["shares", "price", "fx_to_czk", "cash_amount"])
def test_prepare_import_rejects_non_finite_rows_with_a_400(field):
    from types import SimpleNamespace
    from fastapi import HTTPException

    portfolio = SimpleNamespace(id=1, workspace_id="00000000-0000-0000-0000-000000000001")
    with pytest.raises(HTTPException) as caught:
        portfolio_router._prepare_import_transactions(
            [_provider_row(**{field: float("nan")})], portfolio, fx_map={},
        )
    assert caught.value.status_code == 400
    assert field in caught.value.detail["errors"][0]
    prepared = portfolio_router._prepare_import_transactions(
        [_provider_row()], portfolio, fx_map={},
    )
    assert len(prepared) == 1
