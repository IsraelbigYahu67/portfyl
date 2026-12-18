"""Bounded, cached access to yfinance ``.info``.

yfinance's ``Ticker.info`` can hang for ~10 minutes on a delisted / thin ticker
(see the project's yfinance fail-fast note). Every lookup routed through this
module is therefore:

  * **gated** on a short ``history()`` probe — a ticker with no recent history is
    treated as "no data" instead of dragging ``.info`` into a long stall;
  * **bounded** by a hard wall-clock timeout via a worker thread. We use a
    thread (not ``signal.alarm``) because SIGALRM is Unix-only and unusable on
    Windows, which is the dev platform here;
  * **cached** with a short TTL so the same symbol isn't refetched within a burst
    of requests or across back-to-back page loads. This cache is what lets
    ``/portfolio/summary`` and ``/portfolio/holdings`` share one set of quotes
    instead of each independently paying the yfinance cost.

Batched lookups (:func:`get_infos`) run concurrently and share a single
deadline, so N tickers cost ~one timeout in the worst case rather than N.
"""
from __future__ import annotations

import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import multitasking
import yfinance as yf
from yfinance._http import new_session

import provider_health
from cache import BoundedTTLCache
from ticker_map import yf_symbol

# Per-batch wall-clock bound for resolving ``.info``.
INFO_TIMEOUT = 8.0
# Successful lookups live longer than empty ones, so a briefly-unavailable
# ticker can recover without being pinned to "no data" for the full window.
_OK_TTL = 300.0
_EMPTY_TTL = 60.0

_executor = ThreadPoolExecutor(max_workers=8, thread_name_prefix="yf-info")
# Every cache below is size-bounded (LRU) and expires entries, because keys come
# from user input and the instance lives for days. ``.info`` dicts are the big
# values (tens of KB each), so that cache is the smallest.
_INFO_CACHE_MAX = 1024
# A Future that outlives this was abandoned (the yfinance stall cap is ~10
# minutes); dropping it lets a later call resubmit instead of waiting forever.
_INFLIGHT_TTL = 900.0

# broker-ticker(upper) -> (fetched_at, info_dict[, checked_at]). Freshness is
# judged per entry by ``_refresh_due``; the cache TTL is how long an outdated
# entry is kept as the **last known quote**: when a later refresh fails or
# misses its deadline, the old quote is served instead of "no data", and
# ``checked_at`` (the failed attempt) delays the next retry by _EMPTY_TTL.
# ``price_freshness`` then reports it as ``last_known`` with its fetch time
# (see "Last known price" in docs/architecture/hubs/Market data.md).
_STALE_FALLBACK_TTL = 24 * 3600.0
_cache: BoundedTTLCache = BoundedTTLCache(_INFO_CACHE_MAX, ttl=_STALE_FALLBACK_TTL)
# broker-ticker(upper) -> Future still running past a caller's deadline. Kept so
# a later call collects the eventual result instead of resubmitting — and so a
# deadline miss is never cached as "no data" (that once poisoned USDCZK=X for
# 60s and every position rendered at ≈ -95%). Bounded and expiring so futures
# nobody ever collects cannot pile up.
_inflight: BoundedTTLCache = BoundedTTLCache(_INFO_CACHE_MAX, ttl=_INFLIGHT_TTL)


_MISS = object()


def _ttl(info: dict) -> float:
    return _OK_TTL if info else _EMPTY_TTL


def _refresh_due(entry: tuple, now: float) -> bool:
    """Whether a cached entry should be fetched again.

    A fresh quote is reused for _OK_TTL; after a failed refresh (``checked_at``
    newer than ``fetched_at``) the provider is retried every _EMPTY_TTL while
    the last known quote keeps being served.
    """
    fetched_at, info = entry[0], entry[1]
    checked_at = entry[2] if len(entry) > 2 else fetched_at
    if checked_at > fetched_at:
        return now - checked_at >= _EMPTY_TTL
    return now - fetched_at >= _ttl(info)


def _store(key: str, info: dict, now: float) -> dict:
    """Cache a lookup result and return the info callers should get.

    An empty result never replaces a known quote: the provider being down
    (or a ticker briefly returning nothing) keeps the last known quote until
    it is _STALE_FALLBACK_TTL old, counted from when it was fetched.
    """
    old = _cache.get(key)
    if not info and old and old[1]:
        remaining = _STALE_FALLBACK_TTL - (now - old[0])
        if remaining > 0:
            _cache.set(key, (old[0], old[1], now), remaining)
            return old[1]
    _cache[key] = (now, info)
    return info


def quote_fetched_at(ticker: str) -> datetime | None:
    """When the cached quote for ``ticker`` was fetched from the provider.

    None when nothing usable is cached. This is Portfyl's own clock, not the
    provider's quote time, so it works the same for any market-data vendor.
    """
    entry = _cache.get((ticker or "").upper())
    if not entry or not entry[1]:
        return None
    return datetime.fromtimestamp(entry[0], tz=timezone.utc)


def _release_db() -> None:
    """Hand the current request's DB connection back before waiting on Yahoo.

    Imported lazily so this module keeps working where no database is
    configured (scripts, the market-data unit tests).
    """
    from database import release_request_connections

    release_request_connections()


def ticker(symbol: str):
    """``yf.Ticker`` for request code: frees the request's DB connection first.

    The Ticker's network calls happen when its attributes are read, so call
    this after the last database read that precedes them.
    """
    _release_db()
    return yf.Ticker(symbol)


# Shared across requests. One dashboard load used to fetch the same Yahoo
# data several times: the 2-day closes of every holding three times
# (summary, heatmap, movers), the price history twice (performance, risk
# metrics), and per-ticker dividends / calendar / earnings dates one ticker
# after another, on every load.
DOWNLOAD_TTL = 300.0
_DOWNLOAD_CACHE_MAX = 128
TICKER_ATTR_TTL = 6 * 3600.0
_ATTR_CACHE_MAX = 2048
_shared_lock = threading.Lock()
# How many tickers all running ``yf.download`` calls fetch at once, together.
# yfinance starts one thread per ticker through the global pool of the
# ``multitasking`` package, which is sized from the CPU count on import. On the
# single CPU of Cloud Run it fetched one or two tickers at a time (a 20 s first
# Dashboard load); the work is waiting for the network, so the CPU count must
# not decide. A bigger pool alone is not enough: a new thread means a new TLS
# connection per ticker, and Yahoo lets a burst of those time out, which loses
# prices. So the tickers run on long-lived workers that keep their connection.
DOWNLOAD_THREADS = 8
_download_executor = ThreadPoolExecutor(max_workers=DOWNLOAD_THREADS, thread_name_prefix="yf-download")
# yf.download() swaps in a new session on every call, for every yfinance user in
# the process: all connections and the Yahoo cookie are lost, and quotes fetched
# at that moment get a 401. One shared session keeps them.
_yahoo_session = new_session()


class _DownloadTask:
    """The part of ``threading.Thread`` that ``multitasking`` uses, run on
    :data:`_download_executor` instead of a new thread."""

    def __init__(self, target, args=(), kwargs=None, daemon=None):
        self._call = (target, args, kwargs or {})

    def start(self) -> None:
        target, args, kwargs = self._call
        _download_executor.submit(target, *args, **kwargs)


multitasking.createPool("portfyl-yahoo", threads=DOWNLOAD_THREADS, engine="thread")
multitasking.config["POOLS"]["portfyl-yahoo"]["engine"] = _DownloadTask
# key -> result; each entry carries its own TTL (DOWNLOAD_TTL or _EMPTY_TTL)
_download_cache: BoundedTTLCache = BoundedTTLCache(_DOWNLOAD_CACHE_MAX)
_download_inflight: dict[tuple, Future] = {}
# (symbol, attribute) -> value; per-entry TTL (``ttl`` argument or _EMPTY_TTL)
_attr_cache: BoundedTTLCache = BoundedTTLCache(_ATTR_CACHE_MAX)
_attr_executor = ThreadPoolExecutor(max_workers=8, thread_name_prefix="yf-attr")


def clear_shared_caches() -> None:
    with _shared_lock:
        _download_cache.clear()
        _download_inflight.clear()
        _attr_cache.clear()


def _freeze(value):
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(v) for v in value)
    if isinstance(value, dict):
        return tuple(sorted((k, _freeze(v)) for k, v in value.items()))
    return value


def _private_copy(value):
    return value.copy() if hasattr(value, "copy") else value


def download(*args, **kwargs):
    """``yf.download`` for request code: frees the request's DB connection
    first, and shares the result with identical calls for DOWNLOAD_TTL.

    Concurrent identical calls wait for the first one instead of asking Yahoo
    again. Every caller gets its own copy, so mutating it is safe. A failure
    is never cached, and an empty result (yfinance's answer to most errors)
    only for _EMPTY_TTL."""
    _release_db()
    key = (_freeze(args), _freeze(kwargs))
    with _shared_lock:
        hit = _download_cache.get(key, _MISS)
        if hit is not _MISS:
            return _private_copy(hit)
        pending = _download_inflight.get(key)
        if pending is None:
            pending = _download_inflight[key] = Future()
            owner = True
        else:
            owner = False
    if not owner:
        return _private_copy(pending.result())
    try:
        result = yf.download(*args, session=_yahoo_session, **kwargs)
    except BaseException as exc:
        provider_health.record_failure("yahoo")
        with _shared_lock:
            _download_inflight.pop(key, None)
        pending.set_exception(exc)
        raise
    finally:
        # ``multitasking`` keeps every task it ever started; nothing here joins
        # them, and the instance lives for days.
        multitasking.config["TASKS"].clear()
    ttl = _EMPTY_TTL if getattr(result, "empty", False) else DOWNLOAD_TTL
    if not getattr(result, "empty", False):
        provider_health.record_success("yahoo")
    with _shared_lock:
        _download_inflight.pop(key, None)
        _download_cache.set(key, result, ttl)
    pending.set_result(result)
    return _private_copy(result)


def _fetch_attr(symbol: str, attr: str):
    try:
        value = getattr(yf.Ticker(symbol), attr)
    except Exception:
        provider_health.record_failure("yahoo")
        return None, False
    provider_health.record_success("yahoo")
    return value, True


def ticker_attrs(symbols, attr: str, ttl: float = TICKER_ATTR_TTL) -> dict:
    """``{symbol: yf.Ticker(symbol).<attr>}`` for slow per-ticker lookups
    (dividends, calendar, earnings_dates), fetched in parallel and cached for
    ``ttl``. A lookup that raises maps to None and is retried after
    _EMPTY_TTL. Values are shared between callers: do not mutate them."""
    out: dict = {}
    missing: list[str] = []
    with _shared_lock:
        for symbol in dict.fromkeys(symbols):
            hit = _attr_cache.get((symbol, attr), _MISS)
            if hit is not _MISS:
                out[symbol] = hit
            else:
                missing.append(symbol)
    if missing:
        _release_db()
        futures = {s: _attr_executor.submit(_fetch_attr, s, attr) for s in missing}
        for symbol, future in futures.items():
            value, ok = future.result()
            out[symbol] = value
            with _shared_lock:
                _attr_cache.set((symbol, attr), value, ttl if ok else _EMPTY_TTL)
    return out


def _raw_info(symbol: str) -> dict:
    """Fetch ``.info`` behind a short ``history()`` fail-fast gate.

    Runs in a worker thread; if the caller's deadline passes this may keep
    running in the background, but it never blocks the request past the
    deadline.
    """
    try:
        t = yf.Ticker(symbol)
        hist = t.history(period="5d")
        if hist is None or hist.empty:
            # Usually a delisted or thin ticker, not an outage: record nothing.
            return {}
        info = t.info or {}
        provider_health.record_success("yahoo")
        return info
    except Exception:
        provider_health.record_failure("yahoo")
        return {}


def get_infos(tickers, timeout: float = INFO_TIMEOUT) -> dict[str, dict]:
    """Resolve many tickers' ``.info`` concurrently under a shared deadline.

    Broker symbols are mapped via :func:`yf_symbol`; results are cached and
    keyed by the original (broker) ticker. Always returns an entry for every
    requested ticker (``{}`` when unavailable).
    """
    out: dict[str, dict] = {}
    pending: dict[str, Future] = {}
    resolved: dict[str, dict] = {}
    now = time.time()
    for tk in tickers:
        key = (tk or "").upper()
        if not key:
            out[tk] = {}
            continue
        cached = _cache.get(key)
        if cached and not _refresh_due(cached, now):
            out[tk] = cached[1]
        elif key not in pending:
            if not pending:
                # Before the first submit: the worker may reach Yahoo at once.
                _release_db()
            fut = _inflight.get(key)
            if fut is None:
                fut = _executor.submit(_raw_info, yf_symbol(tk))
                _inflight[key] = fut
            pending[key] = fut

    if pending:
        deadline = time.time() + timeout
        for key, fut in pending.items():
            remaining = max(0.1, deadline - time.time())
            try:
                info = fut.result(timeout=remaining) or {}
            except TimeoutError:
                # Still running — leave it in _inflight for a later call to
                # collect; caching {} here would pin "no data" for _EMPTY_TTL.
                # The caller gets the last known quote below, if there is one.
                continue
            except Exception:
                info = {}
            resolved[key] = _store(key, info, time.time())
            _inflight.pop(key, None)

    for tk in tickers:
        if tk not in out:
            # ``resolved`` first: a batch larger than the cache must not lose
            # results to LRU eviction between the write and this read.
            key = (tk or "").upper()
            out[tk] = resolved.get(key) if key in resolved else _cache.get(key, (0.0, {}))[1]
    return out


def get_info(ticker: str, timeout: float = INFO_TIMEOUT) -> dict:
    """Bounded, cached ``.info`` for a single ticker (``{}`` when unavailable)."""
    return get_infos([ticker], timeout=timeout).get(ticker, {})


def quote(info: dict, fallback: str) -> tuple[float, str, str]:
    """Extract ``(price, name, currency)`` from an info dict with safe fallbacks."""
    raw = (
        info.get("currentPrice")
        or info.get("regularMarketPrice")
        or info.get("previousClose")
        or 0
    )
    try:
        price = float(raw or 0)
    except (TypeError, ValueError):
        price = 0.0
    name = info.get("shortName") or info.get("longName") or fallback
    ccy = info.get("currency") or "USD"
    return price, name, ccy


PRICE_SOURCE = "Yahoo Finance"
# A close older than this is stale: it covers a long weekend plus a holiday,
# so only a delisted, suspended or broken symbol crosses it.
STALE_AFTER = timedelta(days=5)
# A quote fetched longer ago than this is the last known price: the provider
# has not answered since. Well above _OK_TTL, so one slow refresh does not
# flag every holding.
LAST_KNOWN_AFTER = timedelta(minutes=15)


def price_freshness(
    info: dict,
    price: float,
    now: datetime | None = None,
    *,
    fetched_at: datetime | None = None,
    source: str = PRICE_SOURCE,
) -> dict:
    """When ``price`` was set and whether it can be trusted.

    ``price_status`` is one of ``missing`` (no usable price, valued as 0),
    ``stale`` (quote older than :data:`STALE_AFTER`), ``last_known`` (the
    provider has not answered for :data:`LAST_KNOWN_AFTER`; this is the last
    price it gave, fetched at ``price_fetched_at``), ``live`` / ``delayed``
    (market open), ``closed`` (last close), or ``unknown`` (no quote time).

    ``fetched_at`` is when Portfyl got the quote (:func:`quote_fetched_at`),
    ``source`` the provider's display name. Both are provider-neutral: a new
    market-data vendor only has to supply them and the quote fields below.
    """
    now = now or datetime.now(timezone.utc)
    try:
        as_of = datetime.fromtimestamp(int(info["regularMarketTime"]), tz=timezone.utc)
    except (KeyError, TypeError, ValueError, OverflowError, OSError):
        as_of = None
    delay = None
    if as_of is not None:
        if "real time" in str(info.get("quoteSourceName") or "").lower():
            delay = 0
        else:
            try:
                delay = int(info.get("exchangeDataDelayedBy") or 0)
            except (TypeError, ValueError):
                delay = 0

    if not price or price <= 0:
        status = "missing"
    elif as_of is not None and now - as_of > STALE_AFTER:
        status = "stale"
    elif fetched_at is not None and now - fetched_at > LAST_KNOWN_AFTER:
        status = "last_known"
    elif as_of is None:
        status = "unknown"
    elif info.get("marketState") == "REGULAR":
        status = "delayed" if delay else "live"
    else:
        status = "closed"

    return {
        "price_status": status,
        "price_as_of": _iso_z(as_of),
        "price_delay_minutes": delay,
        "price_source": source,
        "price_fetched_at": _iso_z(fetched_at),
    }


def _iso_z(moment: datetime | None) -> str | None:
    return moment.isoformat().replace("+00:00", "Z") if moment else None


def run_bounded(fn, *args, timeout: float = INFO_TIMEOUT, default=None):
    """Run ``fn(*args)`` in a worker thread, returning ``default`` if it raises
    or doesn't finish within ``timeout``. For one-off blocking yfinance calls
    (e.g. the autocomplete search) that aren't ``.info`` but can still stall."""
    fut = _executor.submit(fn, *args)
    try:
        return fut.result(timeout=timeout)
    except Exception:
        return default
