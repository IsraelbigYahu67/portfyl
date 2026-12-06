"""Daily call caps for paid/limited outside APIs (audit 63, 64)."""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

import httpx
import pytest

import alphavantage_client
import provider_budget
import rate_limit
from importers.openfigi import OpenFigiClient, OpenFigiUnavailable
from provider_budget import ProviderBudgetExceeded


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    provider_budget.reset()
    for name in ("ALPHAVANTAGE", "OPENFIGI", "FMP"):
        monkeypatch.delenv(f"PORTFYL_DAILY_CAP_{name}", raising=False)
    yield
    provider_budget.reset()


def test_safe_defaults_need_no_environment():
    assert provider_budget.daily_cap("alphavantage", {}) == 25
    assert provider_budget.daily_cap("openfigi", {}) == 2000
    assert provider_budget.daily_cap("fmp", {}) == 250


def test_cap_comes_from_the_environment_and_bad_values_fall_back(caplog):
    assert provider_budget.daily_cap("alphavantage", {"PORTFYL_DAILY_CAP_ALPHAVANTAGE": "500"}) == 500
    assert provider_budget.daily_cap("alphavantage", {"PORTFYL_DAILY_CAP_ALPHAVANTAGE": " 0 "}) == 0
    with caplog.at_level(logging.WARNING):
        for bad in ("abc", "-3", "1.5"):
            assert provider_budget.daily_cap("alphavantage", {"PORTFYL_DAILY_CAP_ALPHAVANTAGE": bad}) == 25
    assert "PORTFYL_DAILY_CAP_ALPHAVANTAGE" in caplog.text


def test_unknown_provider_is_rejected():
    with pytest.raises(ValueError):
        provider_budget.consume("nope")


def test_consume_allows_up_to_the_cap_then_blocks(monkeypatch):
    monkeypatch.setenv("PORTFYL_DAILY_CAP_OPENFIGI", "3")

    for _ in range(3):
        provider_budget.consume("openfigi")
    with pytest.raises(ProviderBudgetExceeded):
        provider_budget.consume("openfigi")
    provider_budget.consume("alphavantage")  # other providers are independent


def test_a_zero_cap_blocks_everything(monkeypatch):
    monkeypatch.setenv("PORTFYL_DAILY_CAP_FMP", "0")

    with pytest.raises(ProviderBudgetExceeded):
        provider_budget.consume("fmp")


def test_the_counter_resets_on_the_next_utc_day(monkeypatch):
    monkeypatch.setenv("PORTFYL_DAILY_CAP_OPENFIGI", "1")
    day = datetime(2026, 12, 6, 23, 59, tzinfo=timezone.utc)

    provider_budget.consume("openfigi", now=day)
    with pytest.raises(ProviderBudgetExceeded):
        provider_budget.consume("openfigi", now=day)
    provider_budget.consume("openfigi", now=day + timedelta(minutes=2))


def test_cloud_uses_the_shared_database_counter_with_a_one_day_window(monkeypatch):
    seen = []

    def fake_consume(*, rule, identity, now=None):
        seen.append((rule.name, rule.limit, rule.window_seconds, identity))

    monkeypatch.setattr(rate_limit, "KEY_SECRET", b"k")
    monkeypatch.setattr(rate_limit, "consume_rate_limit", fake_consume)
    monkeypatch.setenv("PORTFYL_DAILY_CAP_OPENFIGI", "7")

    provider_budget.consume("openfigi")

    assert seen == [("provider_openfigi_daily", 7, 86400, "global")]


@pytest.mark.parametrize(
    "error",
    [rate_limit.RateLimitExceeded("r", 60), rate_limit.RateLimitUnavailable("r", "OperationalError")],
)
def test_cloud_blocks_when_the_shared_counter_is_exhausted_or_unavailable(monkeypatch, error):
    def fake_consume(*, rule, identity, now=None):
        raise error

    monkeypatch.setattr(rate_limit, "KEY_SECRET", b"k")
    monkeypatch.setattr(rate_limit, "consume_rate_limit", fake_consume)

    with pytest.raises(ProviderBudgetExceeded):
        provider_budget.consume("openfigi")  # fail closed: a cost cap that cannot count must not spend


# --- wiring -----------------------------------------------------------------------


def test_alphavantage_stops_calling_out_at_the_cap(monkeypatch):
    monkeypatch.setattr(alphavantage_client, "ALPHA_VANTAGE_API_KEY", "key")
    monkeypatch.setenv("PORTFYL_DAILY_CAP_ALPHAVANTAGE", "1")
    calls = []

    class Client:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, url, params=None):
            calls.append(url)
            return httpx.Response(200, json={"trades": []})

    monkeypatch.setattr(alphavantage_client.httpx, "AsyncClient", Client)

    assert asyncio.run(alphavantage_client.congress_trades("AAPL")) == {"trades": []}
    with pytest.raises(alphavantage_client.AlphaVantageError, match="daily limit"):
        asyncio.run(alphavantage_client.congress_trades("AAPL"))
    assert len(calls) == 1


def test_alphavantage_without_key_does_not_spend_budget(monkeypatch):
    monkeypatch.setattr(alphavantage_client, "ALPHA_VANTAGE_API_KEY", None)
    monkeypatch.setenv("PORTFYL_DAILY_CAP_ALPHAVANTAGE", "1")

    for _ in range(2):
        with pytest.raises(alphavantage_client.AlphaVantageError, match="not configured"):
            asyncio.run(alphavantage_client.congress_trades("AAPL"))
    provider_budget.consume("alphavantage")  # still unspent


def test_openfigi_stops_calling_out_at_the_cap(monkeypatch):
    monkeypatch.setenv("PORTFYL_DAILY_CAP_OPENFIGI", "1")
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=[{"data": []}])

    client = OpenFigiClient(None, transport=httpx.MockTransport(handler))

    assert client.map_isins([("US0378331005", None)]) == [[]]
    with pytest.raises(OpenFigiUnavailable, match="daily"):
        client.map_isins([("US0378331005", None)])
    assert len(calls) == 1
