"""Recent outcome of the calls Portfyl makes to outside providers, for `/health`.

`/health` must never call a provider itself (an uptime check every few minutes
would burn quota and wake Neon). Instead every real call site reports its
result here, and `/health` only reads what was recorded:

* ``ok``       the most recent call succeeded;
* ``degraded`` the most recent call failed (outage-type failure only: a timeout,
               a network error, HTTP 429/5xx, or the provider's own health flag);
* ``unknown``  no call finished in the last ``FRESH_FOR`` (no traffic is not an
               outage, so it is never reported as one).

State is per process, in memory, behind a lock (endpoints run in the
threadpool). A fresh Cloud Run instance starts at ``unknown``. Nothing but a
provider name, a verdict and a time is stored: no error text, URL, key or user
data, so the snapshot is safe to serve from `/health`.
"""

from __future__ import annotations

import threading
from datetime import datetime, timedelta, timezone

PROVIDERS = ("yahoo", "brevo", "stripe", "firebase")
FRESH_FOR = timedelta(minutes=15)

_lock = threading.Lock()
# provider -> {"success": datetime | None, "failure": datetime | None}
_state: dict[str, dict[str, datetime | None]] = {}


def _check(name: str) -> None:
    if name not in PROVIDERS:
        raise ValueError(f"unknown provider {name!r}")


def _record(name: str, kind: str, at: datetime | None) -> None:
    _check(name)
    moment = at or datetime.now(timezone.utc)
    with _lock:
        _state.setdefault(name, {"success": None, "failure": None})[kind] = moment


def record_success(name: str, *, at: datetime | None = None) -> None:
    _record(name, "success", at)


def record_failure(name: str, *, at: datetime | None = None) -> None:
    _record(name, "failure", at)


def snapshot(name: str, *, now: datetime | None = None) -> dict:
    _check(name)
    moment = now or datetime.now(timezone.utc)
    with _lock:
        entry = dict(_state.get(name) or {"success": None, "failure": None})
    success, failure = entry["success"], entry["failure"]
    last = max((t for t in (success, failure) if t is not None), default=None)
    if last is None or moment - last > FRESH_FOR:
        status = "unknown"
    elif failure is not None and (success is None or failure > success):
        status = "degraded"
    else:
        status = "ok"
    return {
        "status": status,
        "last_success_at": success.isoformat() if success else None,
        "last_failure_at": failure.isoformat() if failure else None,
    }


def reset() -> None:
    """Forget everything. For tests."""
    with _lock:
        _state.clear()
