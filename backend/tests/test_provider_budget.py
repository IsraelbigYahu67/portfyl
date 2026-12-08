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


# --- per-workspace budget (audit 20) -----------------------------------------------


@pytest.fixture
def cloud_counters(monkeypatch):
    """Cloud edition with an in-memory stand-in for the shared counter table."""
    counts: dict[tuple[str, str], int] = {}

    def fake_consume(*, rule, identity, now=None):
        key = (rule.name, identity)
        counts[key] = counts.get(key, 0) + 1
        if counts[key] > rule.limit:
            raise rate_limit.RateLimitExceeded(rule.name, 60)

    monkeypatch.setattr(rate_limit, "KEY_SECRET", b"k")
    monkeypatch.setattr(rate_limit, "consume_rate_limit", fake_consume)
    for name in ("ALPHAVANTAGE", "OPENFIGI", "FMP"):
        monkeypatch.delenv(f"PORTFYL_WORKSPACE_DAILY_CAP_{name}", raising=False)
    return counts


def test_workspace_caps_have_safe_defaults_below_the_global_ones():
    for provider, global_cap in provider_budget.DEFAULT_CAPS.items():
        assert 0 < provider_budget.workspace_cap(provider, {}) < global_cap


def test_workspace_cap_comes_from_the_environment_and_bad_values_fall_back(caplog):
    name = "PORTFYL_WORKSPACE_DAILY_CAP_OPENFIGI"
    default = provider_budget.DEFAULT_WORKSPACE_CAPS["openfigi"]
    assert provider_budget.workspace_cap("openfigi", {name: "40"}) == 40
    assert provider_budget.workspace_cap("openfigi", {name: "0"}) == 0
    with caplog.at_level(logging.WARNING):
        for bad in ("abc", "-3", "1.5"):
            assert provider_budget.workspace_cap("openfigi", {name: bad}) == default
    assert name in caplog.text


def test_one_workspace_cannot_use_up_the_shared_quota(monkeypatch, cloud_counters):
    monkeypatch.setenv("PORTFYL_WORKSPACE_DAILY_CAP_OPENFIGI", "3")
    monkeypatch.setenv("PORTFYL_DAILY_CAP_OPENFIGI", "10")

    with provider_budget.for_workspace("ws-a"):
        for _ in range(3):
            provider_budget.consume("openfigi")
        with pytest.raises(provider_budget.WorkspaceBudgetExceeded):
            provider_budget.consume("openfigi")
        with pytest.raises(provider_budget.WorkspaceBudgetExceeded):
            provider_budget.consume("openfigi")

    # only the 3 real calls reached the shared counter; the refused ones did not
    assert cloud_counters[("provider_openfigi_daily", "global")] == 3
    with provider_budget.for_workspace("ws-b"):
        for _ in range(3):
            provider_budget.consume("openfigi")  # another tenant still has its own budget


def test_the_global_cap_still_applies_to_every_workspace(monkeypatch, cloud_counters):
    monkeypatch.setenv("PORTFYL_WORKSPACE_DAILY_CAP_OPENFIGI", "5")
    monkeypatch.setenv("PORTFYL_DAILY_CAP_OPENFIGI", "2")

    with provider_budget.for_workspace("ws-a"):
        provider_budget.consume("openfigi")
        provider_budget.consume("openfigi")
    with provider_budget.for_workspace("ws-b"):
        with pytest.raises(ProviderBudgetExceeded) as raised:
            provider_budget.consume("openfigi")
    assert not isinstance(raised.value, provider_budget.WorkspaceBudgetExceeded)


def test_a_workspace_refusal_is_a_provider_budget_error_so_callers_stay_soft(monkeypatch, cloud_counters):
    monkeypatch.setenv("PORTFYL_WORKSPACE_DAILY_CAP_ALPHAVANTAGE", "0")

    with provider_budget.for_workspace("ws-a"):
        with pytest.raises(ProviderBudgetExceeded):  # the type every caller already maps to "unavailable"
            provider_budget.consume("alphavantage")
    assert ("provider_alphavantage_daily", "global") not in cloud_counters


def test_calls_without_a_workspace_scope_only_use_the_global_cap(monkeypatch, cloud_counters):
    monkeypatch.setenv("PORTFYL_WORKSPACE_DAILY_CAP_OPENFIGI", "1")

    for _ in range(3):
        provider_budget.consume("openfigi")  # a system job, not a tenant

    assert [key for key in cloud_counters if key[0].endswith("_workspace_daily")] == []


def test_the_workspace_counter_uses_a_one_day_window_and_hides_nothing_new(monkeypatch):
    seen = []

    def fake_consume(*, rule, identity, now=None):
        seen.append((rule.name, rule.limit, rule.window_seconds, identity))

    monkeypatch.setattr(rate_limit, "KEY_SECRET", b"k")
    monkeypatch.setattr(rate_limit, "consume_rate_limit", fake_consume)
    monkeypatch.setenv("PORTFYL_WORKSPACE_DAILY_CAP_OPENFIGI", "9")

    with provider_budget.for_workspace("ws-a"):
        provider_budget.consume("openfigi")

    assert seen[0] == ("provider_openfigi_workspace_daily", 9, 86400, "ws-a")
    assert seen[1][0] == "provider_openfigi_daily"


def test_an_unavailable_workspace_counter_degrades_instead_of_raising_a_server_error(monkeypatch):
    def broken(*, rule, identity, now=None):
        raise rate_limit.RateLimitUnavailable(rule.name, "OperationalError")

    monkeypatch.setattr(rate_limit, "KEY_SECRET", b"k")
    monkeypatch.setattr(rate_limit, "consume_rate_limit", broken)

    with provider_budget.for_workspace("ws-a"):
        with pytest.raises(ProviderBudgetExceeded):
            provider_budget.consume("openfigi")


def test_a_refusal_leaves_an_internal_signal(monkeypatch, cloud_counters, caplog):
    monkeypatch.setenv("PORTFYL_WORKSPACE_DAILY_CAP_FMP", "0")
    before = provider_budget.workspace_denials().get("fmp", 0)

    with caplog.at_level(logging.WARNING, logger="portfyl.provider_budget"), \
            provider_budget.for_workspace("ws-signal"):
        with pytest.raises(ProviderBudgetExceeded):
            provider_budget.consume("fmp")

    assert provider_budget.workspace_denials()["fmp"] == before + 1
    assert "provider=fmp" in caplog.text and "ws-signal" in caplog.text


def test_local_edition_has_no_per_workspace_cap(monkeypatch):
    monkeypatch.setenv("PORTFYL_WORKSPACE_DAILY_CAP_OPENFIGI", "1")
    monkeypatch.setenv("PORTFYL_DAILY_CAP_OPENFIGI", "5")

    with provider_budget.for_workspace("owner"):
        for _ in range(5):
            provider_budget.consume("openfigi")  # the owner's own instance: only the global cap


def test_the_scope_is_per_context_and_restored(monkeypatch, cloud_counters):
    monkeypatch.setenv("PORTFYL_WORKSPACE_DAILY_CAP_OPENFIGI", "1")

    with provider_budget.for_workspace("ws-a"):
        with provider_budget.for_workspace("ws-b"):
            provider_budget.consume("openfigi")
        provider_budget.consume("openfigi")  # back in ws-a: its own budget
        with pytest.raises(ProviderBudgetExceeded):
            provider_budget.consume("openfigi")


def test_alphavantage_and_openfigi_say_whose_limit_was_reached(monkeypatch, cloud_counters):
    monkeypatch.setattr(alphavantage_client, "ALPHA_VANTAGE_API_KEY", "key")
    monkeypatch.setenv("PORTFYL_WORKSPACE_DAILY_CAP_ALPHAVANTAGE", "0")
    monkeypatch.setenv("PORTFYL_WORKSPACE_DAILY_CAP_OPENFIGI", "0")

    with provider_budget.for_workspace("ws-a"):
        with pytest.raises(alphavantage_client.AlphaVantageError, match="(?i)your workspace"):
            asyncio.run(alphavantage_client.congress_trades("AAPL"))
        client = OpenFigiClient(None, transport=httpx.MockTransport(lambda r: pytest.fail("no call")))
        with pytest.raises(OpenFigiUnavailable, match="(?i)your workspace"):
            client.map_isins([("US0378331005", None)])


def test_the_politician_trades_route_scopes_the_budget_to_the_callers_workspace(monkeypatch, cloud_counters):
    import routers.market as market
    from cache import cache_clear
    from types import SimpleNamespace

    cache_clear()
    monkeypatch.setattr(alphavantage_client, "ALPHA_VANTAGE_API_KEY", "key")
    monkeypatch.setenv("PORTFYL_WORKSPACE_DAILY_CAP_ALPHAVANTAGE", "1")

    class Client:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, url, params=None):
            return httpx.Response(200, json={"trades": []})

    monkeypatch.setattr(alphavantage_client.httpx, "AsyncClient", Client)
    ctx_a = SimpleNamespace(workspace=SimpleNamespace(id="ws-a"))
    ctx_b = SimpleNamespace(workspace=SimpleNamespace(id="ws-b"))

    assert market.politician_trades_route("AAA", ctx_a)["ticker"] == "AAA"
    with pytest.raises(Exception) as refused:  # a different ticker is a real call again
        market.politician_trades_route("BBB", ctx_a)
    assert getattr(refused.value, "status_code", None) == 502
    assert market.politician_trades_route("BBB", ctx_b)["ticker"] == "BBB"
