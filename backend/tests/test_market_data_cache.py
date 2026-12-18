"""Shared, short-lived caching of Yahoo downloads and per-ticker lookups.

One dashboard load fired ~11 requests that each fetched their own copy of the
same Yahoo data: three identical 2-day closes downloads for all holdings
(summary, heatmap, movers), the same price history twice (performance, risk
metrics), and per-ticker dividend history / calendar / earnings dates one
ticker after another, never cached. Measured with 22 holdings that cost
4-10s per endpoint on every load.
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pandas as pd
import pytest
import yfinance as yf

import market_data


def _frame():
    return pd.DataFrame({"Close": [1.0, 2.0]})


def test_identical_downloads_share_one_yahoo_call(monkeypatch):
    calls = []
    monkeypatch.setattr(yf, "download", lambda *a, **k: calls.append((a, k)) or _frame())

    first = market_data.download(["AAPL", "MSFT"], period="2d", auto_adjust=True, progress=False)
    second = market_data.download(["AAPL", "MSFT"], period="2d", auto_adjust=True, progress=False)

    assert len(calls) == 1
    assert first.equals(second)


def test_cached_download_is_a_private_copy(monkeypatch):
    monkeypatch.setattr(yf, "download", lambda *a, **k: _frame())

    first = market_data.download("AAPL", period="2d")
    first.loc[0, "Close"] = 999.0

    assert market_data.download("AAPL", period="2d").loc[0, "Close"] == 1.0


def test_different_arguments_are_different_downloads(monkeypatch):
    calls = []
    monkeypatch.setattr(yf, "download", lambda *a, **k: calls.append((a, k)) or _frame())

    market_data.download(["AAPL"], period="2d", auto_adjust=True)
    market_data.download(["AAPL"], period="5d", auto_adjust=True)
    market_data.download(["AAPL"], period="2d", auto_adjust=False)
    market_data.download(["AAPL", "MSFT"], period="2d", auto_adjust=True)

    assert len(calls) == 4


def test_concurrent_identical_downloads_wait_for_one_call(monkeypatch):
    calls = []
    release = threading.Event()

    def slow_download(*a, **k):
        calls.append(1)
        release.wait(5)
        return _frame()

    monkeypatch.setattr(yf, "download", slow_download)
    results = []
    threads = [
        threading.Thread(target=lambda: results.append(market_data.download("AAPL", period="2d")))
        for _ in range(4)
    ]
    for t in threads:
        t.start()
    time.sleep(0.2)
    release.set()
    for t in threads:
        t.join(5)

    assert len(calls) == 1
    assert len(results) == 4


def test_a_failed_download_is_not_cached(monkeypatch):
    attempts = []

    def flaky(*a, **k):
        attempts.append(1)
        if len(attempts) == 1:
            raise RuntimeError("Yahoo hiccup")
        return _frame()

    monkeypatch.setattr(yf, "download", flaky)

    with pytest.raises(RuntimeError):
        market_data.download("AAPL", period="2d")
    assert not market_data.download("AAPL", period="2d").empty
    assert len(attempts) == 2


def test_download_expires_after_its_ttl(monkeypatch):
    calls = []
    monkeypatch.setattr(yf, "download", lambda *a, **k: calls.append(1) or _frame())
    now = [1000.0]
    monkeypatch.setattr(market_data.time, "monotonic", lambda: now[0])

    market_data.download("AAPL", period="2d")
    now[0] += market_data.DOWNLOAD_TTL + 1
    market_data.download("AAPL", period="2d")

    assert len(calls) == 2


class _Ticker:
    created = []
    lock = threading.Lock()

    def __init__(self, symbol):
        self.ticker = symbol
        with self.lock:
            self.created.append(symbol)

    @property
    def dividends(self):
        time.sleep(0.2)
        return pd.Series([0.5], index=pd.to_datetime(["2026-01-15"]))


def test_ticker_attrs_fetch_in_parallel_and_cache(monkeypatch):
    _Ticker.created = []
    monkeypatch.setattr(yf, "Ticker", _Ticker)
    symbols = [f"T{i}" for i in range(8)]

    t0 = time.monotonic()
    first = market_data.ticker_attrs(symbols, "dividends")
    elapsed = time.monotonic() - t0
    second = market_data.ticker_attrs(symbols, "dividends")

    assert elapsed < 0.2 * len(symbols) / 2  # not one after another
    assert set(first) == set(symbols)
    assert all(float(series.iloc[0]) == 0.5 for series in first.values())
    assert sorted(_Ticker.created) == sorted(symbols)  # second call: no Yahoo
    assert second.keys() == first.keys()


def test_ticker_attrs_turn_a_failure_into_none(monkeypatch):
    class Broken:
        def __init__(self, symbol):
            self.ticker = symbol

        @property
        def calendar(self):
            raise RuntimeError("no data")

    monkeypatch.setattr(yf, "Ticker", Broken)

    assert market_data.ticker_attrs(["X"], "calendar") == {"X": None}


# yfinance downloads the tickers of one yf.download() through the global pool
# of the `multitasking` package, sized from the CPU count when yfinance is
# imported. Cloud Run has one CPU, so production downloaded the price history
# one or two tickers at a time while a developer machine used a dozen: the
# first Dashboard load took 20 s there and never showed it here. Hence a fresh
# interpreter that sees one CPU. The workers and the Yahoo session must also
# outlive a download: a burst of new connections makes Yahoo time some out.
_ONE_CPU_DOWNLOAD = """
import multiprocessing
multiprocessing.cpu_count = lambda: 1
import threading
import pandas as pd
import market_data
import multitasking
import yfinance.multi as multi
from yfinance.data import YfData

workers = set()
together = threading.Barrier(4)

class Ticker:
    _price_history = None
    def __init__(self, symbol):
        pass
    def history(self, **kwargs):
        workers.add(threading.current_thread())
        together.wait(timeout=10)  # breaks unless 4 tickers are in flight
        return pd.DataFrame({"Close": [1.0]}, index=pd.to_datetime(["2026-01-15"]))

multi.Ticker = Ticker
sessions = set()
for period in ("2d", "5d", "1mo", "1y", "5y"):
    frame = market_data.download(["A", "B", "C", "D"], period=period, progress=False)
    assert frame["Close"].notna().all().all() and frame["Close"].shape == (1, 4), frame
    sessions.add(id(YfData()._session))
assert len(workers) <= market_data.DOWNLOAD_THREADS, "a new thread per ticker"
assert len(sessions) == 1, "every download drops the Yahoo connections"
assert multitasking.config["TASKS"] == [], "finished threads pile up"
print("parallel")
"""


def test_one_cpu_still_downloads_tickers_in_parallel():
    result = subprocess.run(
        [sys.executable, "-c", _ONE_CPU_DOWNLOAD],
        cwd=Path(market_data.__file__).parent, env=dict(os.environ),
        capture_output=True, text=True, timeout=90,
    )

    assert result.returncode == 0, result.stderr[-2000:]
    assert result.stdout.strip() == "parallel"
