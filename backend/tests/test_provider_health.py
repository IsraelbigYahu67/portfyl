from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

import provider_health


@pytest.fixture(autouse=True)
def _clean():
    provider_health.reset()
    yield
    provider_health.reset()


T0 = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


def test_a_provider_without_traffic_is_unknown():
    assert provider_health.snapshot("yahoo", now=T0) == {
        "status": "unknown",
        "last_success_at": None,
        "last_failure_at": None,
    }


def test_last_result_decides_the_status():
    provider_health.record_success("yahoo", at=T0)
    assert provider_health.snapshot("yahoo", now=T0 + timedelta(minutes=1))["status"] == "ok"

    provider_health.record_failure("yahoo", at=T0 + timedelta(minutes=2))
    result = provider_health.snapshot("yahoo", now=T0 + timedelta(minutes=3))
    assert result["status"] == "degraded"
    assert result["last_success_at"] == T0.isoformat()
    assert result["last_failure_at"] == (T0 + timedelta(minutes=2)).isoformat()

    provider_health.record_success("yahoo", at=T0 + timedelta(minutes=4))
    assert provider_health.snapshot("yahoo", now=T0 + timedelta(minutes=5))["status"] == "ok"


def test_old_results_fall_back_to_unknown_but_keep_their_times():
    provider_health.record_failure("stripe", at=T0)

    result = provider_health.snapshot("stripe", now=T0 + provider_health.FRESH_FOR + timedelta(seconds=1))

    assert result["status"] == "unknown"
    assert result["last_failure_at"] == T0.isoformat()


def test_providers_are_independent_and_unknown_names_are_rejected():
    provider_health.record_failure("brevo", at=T0)
    assert provider_health.snapshot("yahoo", now=T0)["status"] == "unknown"
    with pytest.raises(ValueError):
        provider_health.record_success("not-a-provider")


def test_recording_never_raises_and_never_stores_detail():
    provider_health.record_failure("firebase", at=T0)
    stored = provider_health.snapshot("firebase", now=T0)
    assert set(stored) == {"status", "last_success_at", "last_failure_at"}
