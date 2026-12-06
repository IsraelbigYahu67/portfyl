"""Daily call caps for outside APIs that are paid or have a small free quota.

Call ``consume(provider)`` immediately before every real outbound request (not
before a cache hit). Past the cap it raises ``ProviderBudgetExceeded`` and the
caller maps that to its own "unavailable" error, so a bug, a loop or abuse can
burn at most one day's cap instead of the bill.

* Cap per provider: env ``PORTFYL_DAILY_CAP_<PROVIDER>`` (optional). Unset or
  invalid uses ``DEFAULT_CAPS`` (invalid also logs a warning); ``0`` blocks the
  provider entirely, which doubles as a kill switch.
* Cloud: one counter shared by all Cloud Run instances, stored through
  ``rate_limit.consume_rate_limit`` (table ``rate_limit_buckets``, one-day window
  aligned to UTC midnight). No migration, no extra env. If the counter cannot be
  read or written the call is refused (fail closed): a cost cap that cannot
  count must not let the spend through.
* Local edition and tests: counter in this process, per UTC day.

``consume`` does synchronous database work in the cloud: call it from plain
``def`` code, or use ``aconsume`` from ``async def`` code (runs it in a thread).
"""

from __future__ import annotations

import asyncio
import logging
import os
import threading
from datetime import datetime, timezone
from typing import Mapping

logger = logging.getLogger("portfyl.provider_budget")

# Requests per UTC day. AlphaVantage: free tier. OpenFIGI: HTTP requests (each
# carries up to 100 lookups with a key, 10 without). FMP: free tier; there is no
# FMP client in the code yet, the cap is ready for when one is added.
DEFAULT_CAPS = {"alphavantage": 25, "openfigi": 2000, "fmp": 250}
_DAY_SECONDS = 86400

_lock = threading.Lock()
_local_counts: dict[str, tuple[str, int]] = {}  # provider -> (utc date, count)


class ProviderBudgetExceeded(RuntimeError):
    """Today's cap for this provider is used up (or could not be checked)."""


def _check(provider: str) -> None:
    if provider not in DEFAULT_CAPS:
        raise ValueError(f"unknown provider {provider!r}")


def daily_cap(provider: str, env: Mapping[str, str] | None = None) -> int:
    _check(provider)
    source = os.environ if env is None else env
    name = f"PORTFYL_DAILY_CAP_{provider.upper()}"
    raw = (source.get(name) or "").strip()
    if not raw:
        return DEFAULT_CAPS[provider]
    if raw.isdecimal():
        return int(raw)
    logger.warning("%s is not a non-negative integer; using the default %d", name, DEFAULT_CAPS[provider])
    return DEFAULT_CAPS[provider]


def consume(provider: str, *, now: datetime | None = None) -> None:
    """Count one outbound call or raise ``ProviderBudgetExceeded``."""
    cap = daily_cap(provider)
    if cap <= 0:
        raise ProviderBudgetExceeded(provider)

    import rate_limit  # lazy: keeps this module importable without the database

    if rate_limit.KEY_SECRET is not None:  # cloud edition
        rule = rate_limit.RateLimitRule(
            name=f"provider_{provider}_daily", limit=cap, window_seconds=_DAY_SECONDS)
        try:
            rate_limit.consume_rate_limit(rule=rule, identity="global", now=now)
        except (rate_limit.RateLimitExceeded, rate_limit.RateLimitUnavailable) as exc:
            logger.warning("provider=%s daily cap reached or counter unavailable", provider)
            raise ProviderBudgetExceeded(provider) from exc
        return

    day = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).date().isoformat()
    with _lock:
        stored_day, count = _local_counts.get(provider, (day, 0))
        if stored_day != day:
            count = 0
        if count >= cap:
            raise ProviderBudgetExceeded(provider)
        _local_counts[provider] = (day, count + 1)


async def aconsume(provider: str) -> None:
    """``consume`` for ``async def`` code: the database work runs in a thread."""
    await asyncio.to_thread(consume, provider)


def reset() -> None:
    """Forget the in-process counters. For tests."""
    with _lock:
        _local_counts.clear()
