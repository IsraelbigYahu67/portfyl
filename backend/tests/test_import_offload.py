"""Slow outside calls stay off the import request path (audit item 60).

No real network: every Yahoo / OpenFIGI call below is a fake. What is pinned:

* the FX lookup of one request is bounded and a slow or failing lookup leaves
  `fx_to_czk` empty instead of blocking or failing the import;
* the commit does its outbound work before the ledger lock and with its pooled
  connection released;
* OpenFIGI lookups of one request stop at a wall-clock budget, keep what they
  already learned, and the import's contract (preview id, undo) is unchanged;
* `fx_backfill` completes the empty rates later, only where they are empty.
"""
from __future__ import annotations

import io
import threading
import time
from decimal import Decimal
from datetime import date
from unittest.mock import patch

import httpx
import pytest
from fastapi import UploadFile

import fx
import fx_backfill
from importers import instruments
from importers.instruments import DefaultInstrumentResolver, InstrumentRef
from importers.openfigi import OpenFigiClient, OpenFigiUnavailable
from models import Transaction
from routers import portfolio as rp
from routers.portfolio import commit_import_csv, get_import_undo_status, preview_import_csv
from tests.helpers import TEST_WORKSPACE_ID

CSV = (
    "date,ticker,type,shares,price,currency\n"
    "2026-01-02,AAPL,buy,2,150,USD\n"
    "2026-01-03,SAP,buy,1,100,EUR\n"
)


def _upload(text: str) -> UploadFile:
    return UploadFile(filename="portfolio.csv", file=io.BytesIO(text.encode("utf-8")))


def _preview(db, portfolio, context):
    return preview_import_csv(file=_upload(CSV), replace=False, db=db, portfolio=portfolio,
                              _context=context)


def _commit(db, portfolio, context, preview_id):
    return commit_import_csv(file=_upload(CSV), preview_id=preview_id, replace=False, db=db,
                             portfolio=portfolio, context=context)


# --- bounded FX lookup ----------------------------------------------------------

def test_fx_budget_comes_from_the_environment_with_a_safe_default():
    assert fx.import_fx_budget_seconds({}) == 15.0
    assert fx.import_fx_budget_seconds({fx.IMPORT_FX_BUDGET_ENV: " 3.5 "}) == 3.5
    for bad in ("abc", "0", "-2", "nan"):
        assert fx.import_fx_budget_seconds({fx.IMPORT_FX_BUDGET_ENV: bad}) == 15.0


def test_bounded_fx_lookup_returns_the_rates_when_fast():
    d = date(2026, 1, 2)
    assert fx.fetch_fx_bounded([("USD", d)], fetch=lambda pairs: {("USD", d): 23.0}) == {("USD", d): 23.0}
    assert fx.fetch_fx_bounded([], fetch=lambda pairs: pytest.fail("no pairs, no call")) == {}


def test_bounded_fx_lookup_gives_up_at_the_budget_instead_of_blocking():
    release = threading.Event()

    def stalled(pairs):
        release.wait(5)  # a Yahoo call that hangs
        return {("USD", date(2026, 1, 2)): 23.0}

    started = time.monotonic()
    try:
        out = fx.fetch_fx_bounded([("USD", date(2026, 1, 2))], fetch=stalled, budget_seconds=0.2)
    finally:
        release.set()
    assert out == {}
    assert time.monotonic() - started < 2.0


def test_bounded_fx_lookup_swallows_a_failing_lookup():
    def broken(pairs):
        raise RuntimeError("yahoo down")

    assert fx.fetch_fx_bounded([("USD", date(2026, 1, 2))], fetch=broken, budget_seconds=1) == {}


# --- the commit request ---------------------------------------------------------

def test_commit_stores_rows_without_a_rate_when_yahoo_stalls(
    db_session, default_portfolio, request_context, monkeypatch,
):
    preview = _preview(db_session, default_portfolio, request_context)
    release = threading.Event()
    monkeypatch.setenv(fx.IMPORT_FX_BUDGET_ENV, "0.2")

    def stalled(pairs):
        release.wait(5)
        return {}

    started = time.monotonic()
    try:
        with patch("routers.portfolio.bulk_fetch_fx", side_effect=stalled):
            result = _commit(db_session, default_portfolio, request_context, preview["preview_id"])
    finally:
        release.set()

    assert time.monotonic() - started < 3.0
    assert result["imported"] == 2
    assert result["fx_pending"] == 2
    rows = db_session.query(Transaction).filter_by(portfolio_id=default_portfolio.id).all()
    assert {r.ticker: r.fx_to_czk for r in rows} == {"AAPL": None, "SAP": None}
    # the import contract is untouched: the undo point exists
    assert get_import_undo_status(db=db_session, portfolio=default_portfolio)["available"] is True


def test_commit_fills_the_rates_it_can_get_in_time(
    db_session, default_portfolio, request_context,
):
    preview = _preview(db_session, default_portfolio, request_context)
    rates = {("USD", date(2026, 1, 2)): 23.0, ("EUR", date(2026, 1, 3)): 24.5}

    with patch("routers.portfolio.bulk_fetch_fx", return_value=rates):
        result = _commit(db_session, default_portfolio, request_context, preview["preview_id"])

    assert result["fx_pending"] == 0
    rows = {r.ticker: r.fx_to_czk for r in db_session.query(Transaction)}
    assert rows == {"AAPL": 23.0, "SAP": 24.5}


def test_commit_looks_rates_up_before_the_ledger_lock_with_the_connection_released(
    db_session, default_portfolio, request_context, monkeypatch,
):
    preview = _preview(db_session, default_portfolio, request_context)
    order: list[str] = []
    real_lock = rp.acquire_workspace_ledger_lock
    real_release = rp.release_connection

    monkeypatch.setattr(rp, "release_connection", lambda s, **k: (order.append("release"), real_release(s, **k))[1])
    monkeypatch.setattr(rp, "acquire_workspace_ledger_lock",
                        lambda *a, **k: (order.append("lock"), real_lock(*a, **k))[1])

    def fetch(pairs):
        order.append("fx")
        return {}

    with patch("routers.portfolio.bulk_fetch_fx", side_effect=fetch):
        _commit(db_session, default_portfolio, request_context, preview["preview_id"])

    assert order.index("release") < order.index("fx") < order.index("lock")


# --- OpenFIGI budget ------------------------------------------------------------

def _figi_resolver(handler):
    return DefaultInstrumentResolver(OpenFigiClient(None, transport=httpx.MockTransport(handler)))


def _refs(n):
    return [InstrumentRef(isin=f"XX{i:010d}") for i in range(n)]


def test_openfigi_budget_comes_from_the_environment_with_a_safe_default():
    assert instruments.openfigi_budget_seconds({}) == 25.0
    assert instruments.openfigi_budget_seconds({instruments.OPENFIGI_BUDGET_ENV: "7"}) == 7.0
    assert instruments.openfigi_budget_seconds({instruments.OPENFIGI_BUDGET_ENV: "-1"}) == 25.0


def test_openfigi_lookups_stop_at_the_budget_and_a_retry_continues(monkeypatch):
    monkeypatch.setenv(instruments.OPENFIGI_BUDGET_ENV, "0.05")
    calls: list[int] = []

    def handler(request):
        import json
        jobs = json.loads(request.read())
        calls.append(len(jobs))
        time.sleep(0.1)  # each chunk of 10 is slower than the whole budget
        return httpx.Response(200, json=[
            {"data": [{"ticker": "T" + job["idValue"][-3:], "exchCode": "US", "marketSector": "Equity"}]}
            for job in jobs
        ])

    resolver = _figi_resolver(handler)
    refs = _refs(25)  # three chunks of 10/10/5

    with pytest.raises(OpenFigiUnavailable, match="taking too long"):
        resolver.resolve_many(refs)
    assert calls == [10]  # stopped after the first chunk, not after three

    monkeypatch.setenv(instruments.OPENFIGI_BUDGET_ENV, "60")
    resolved = resolver.resolve_many(refs)
    assert len(resolved) == 25
    assert calls == [10, 10, 5]  # the retry asked only for what was still unknown


def test_openfigi_lookup_within_the_budget_is_unchanged(monkeypatch):
    monkeypatch.setenv(instruments.OPENFIGI_BUDGET_ENV, "60")

    def handler(request):
        import json
        jobs = json.loads(request.read())
        return httpx.Response(200, json=[{"data": [{"ticker": "AAA", "exchCode": "US"}]} for _ in jobs])

    resolver = _figi_resolver(handler)
    [ref] = _refs(1)
    assert resolver.resolve_many([ref]) == {ref: "AAA"}


# --- the later fill ----------------------------------------------------------------

def _row(db, portfolio, ticker, currency, day, fx_rate):
    db.add(Transaction(
        workspace_id=portfolio.workspace_id, portfolio_id=portfolio.id, ticker=ticker,
        type="buy", shares=1.0, price=10.0, currency=currency, date=day, fx_to_czk=fx_rate,
        source="csv",
    ))


@pytest.fixture(autouse=True)
def _forget_parked_pairs():
    fx_backfill.forget_unresolved()
    yield
    fx_backfill.forget_unresolved()


def test_fill_completes_only_rows_without_a_rate(db_session, default_portfolio):
    d1, d2 = date(2026, 1, 2), date(2026, 1, 3)
    _row(db_session, default_portfolio, "AAPL", "USD", d1, None)
    _row(db_session, default_portfolio, "AAPL", "USD", d2, 0)
    _row(db_session, default_portfolio, "SAP", "EUR", d1, 24.9)   # exact rate from the file
    _row(db_session, default_portfolio, "CEZ", "CZK", d1, None)
    _row(db_session, default_portfolio, "XYZ", "SEK", d1, None)    # Yahoo has nothing
    db_session.commit()
    rates = {("USD", d1): 22.0, ("USD", d2): 22.5}

    with patch("fx.bulk_fetch_fx", return_value=rates):
        result = fx_backfill.fill_missing_rates(db_session, TEST_WORKSPACE_ID)

    db_session.expire_all()
    by_key = {(r.ticker, r.date): r.fx_to_czk for r in db_session.query(Transaction)}
    assert by_key[("AAPL", d1)] == 22.0
    assert by_key[("AAPL", d2)] == 22.5
    assert by_key[("SAP", d1)] == 24.9          # never replaced
    assert by_key[("CEZ", d1)] == 1.0
    assert by_key[("XYZ", d1)] is None          # stays empty: read-time rule applies
    assert result["filled_rows"] == 3
    # The raw UPDATE bypasses the mapper's dual-write hook, so it must fill the
    # Numeric shadow column itself (money-numeric-migration wave 1).
    shadow = {(r.ticker, r.date): r.fx_to_czk_num for r in db_session.query(Transaction)}
    assert shadow[("AAPL", d1)] == Decimal("22.0")
    assert shadow[("AAPL", d2)] == Decimal("22.5")
    assert shadow[("XYZ", d1)] is None


def test_fill_does_not_ask_again_for_a_pair_yahoo_could_not_resolve(db_session, default_portfolio):
    _row(db_session, default_portfolio, "XYZ", "SEK", date(2026, 1, 2), None)
    db_session.commit()

    with patch("fx.bulk_fetch_fx", return_value={}) as lookup:
        fx_backfill.fill_missing_rates(db_session, TEST_WORKSPACE_ID)
        fx_backfill.fill_missing_rates(db_session, TEST_WORKSPACE_ID)

    assert lookup.call_count == 1


def test_fill_is_capped_per_pass_and_stops_at_the_deadline(db_session, default_portfolio):
    for i in range(5):
        _row(db_session, default_portfolio, "AAPL", "USD", date(2026, 1, 1 + i), None)
    db_session.commit()
    asked: list[int] = []

    def lookup(pairs):
        asked.append(len(pairs))
        return {}

    with patch("fx.bulk_fetch_fx", side_effect=lookup):
        fx_backfill.fill_missing_rates(db_session, TEST_WORKSPACE_ID, limit=2)
        fx_backfill.forget_unresolved()
        fx_backfill.fill_missing_rates(db_session, TEST_WORKSPACE_ID,
                                       deadline=time.monotonic() - 1)  # budget already spent

    assert asked == [2]


def test_fill_gives_up_on_a_stalled_lookup_within_the_deadline(db_session, default_portfolio):
    _row(db_session, default_portfolio, "AAPL", "USD", date(2026, 1, 2), None)
    db_session.commit()
    release = threading.Event()

    def stalled(pairs):
        release.wait(5)
        return {}

    started = time.monotonic()
    try:
        with patch("fx.bulk_fetch_fx", side_effect=stalled):
            result = fx_backfill.fill_missing_rates(
                db_session, TEST_WORKSPACE_ID, deadline=time.monotonic() + 0.2)
    finally:
        release.set()

    assert time.monotonic() - started < 3.0
    assert result["filled_rows"] == 0


def test_fill_never_raises(db_session, default_portfolio):
    _row(db_session, default_portfolio, "AAPL", "USD", date(2026, 1, 2), None)
    db_session.commit()

    with patch("fx_backfill._pending_pairs", side_effect=RuntimeError("db gone")):
        assert fx_backfill.fill_missing_rates(db_session, TEST_WORKSPACE_ID)["filled_rows"] == 0


def test_fill_only_touches_its_own_workspace(db_session, default_portfolio):
    import uuid
    _row(db_session, default_portfolio, "AAPL", "USD", date(2026, 1, 2), None)
    db_session.commit()

    with patch("fx.bulk_fetch_fx", return_value={("USD", date(2026, 1, 2)): 22.0}):
        result = fx_backfill.fill_missing_rates(db_session, uuid.uuid4())

    assert result["filled_rows"] == 0
    assert db_session.query(Transaction).one().fx_to_czk is None


def test_the_hourly_backfill_job_runs_the_fill_for_every_workspace(db_session):
    import asyncio
    import uuid
    import jobs

    ws = [uuid.uuid4(), uuid.uuid4()]
    seen = []

    async def fake_pass(db, workspace_id, **kwargs):
        return []

    with patch("jobs._active_workspace_ids", return_value=ws), \
         patch("jobs._set_job_workspace_context"), \
         patch("jobs.broker_backfill_pass", side_effect=fake_pass), \
         patch("fx_backfill.fill_missing_rates",
               side_effect=lambda db, wid, **kw: seen.append((wid, kw["deadline"]))):
        asyncio.run(jobs.broker_backfill_all_workspaces(db_session))

    assert [wid for wid, _ in seen] == ws
    assert seen[0][1] == seen[1][1]  # one shared deadline for the whole run


# --- the fill and the import's undo point ----------------------------------------------

def _import_without_rates(db, portfolio, context):
    preview = _preview(db, portfolio, context)
    with patch("routers.portfolio.bulk_fetch_fx", return_value={}):
        return _commit(db, portfolio, context, preview["preview_id"])


def test_filling_rates_keeps_the_24_hour_undo_available(db_session, default_portfolio, request_context):
    _import_without_rates(db_session, default_portfolio, request_context)
    assert get_import_undo_status(db=db_session, portfolio=default_portfolio)["available"] is True

    rates = {("USD", date(2026, 1, 2)): 23.0, ("EUR", date(2026, 1, 3)): 24.5}
    with patch("fx.bulk_fetch_fx", return_value=rates):
        result = fx_backfill.fill_missing_rates(db_session, TEST_WORKSPACE_ID)
    assert result["filled_rows"] == 2

    db_session.expire_all()
    assert get_import_undo_status(db=db_session, portfolio=default_portfolio)["available"] is True
    from routers.portfolio import undo_import_csv
    undone = undo_import_csv(db=db_session, portfolio=default_portfolio, context=request_context)
    assert undone["undone"] is True
    assert db_session.query(Transaction).count() == 0   # the import is gone, as before


def test_filling_rates_does_not_revive_an_undo_the_user_already_lost(
    db_session, default_portfolio, request_context,
):
    _import_without_rates(db_session, default_portfolio, request_context)
    db_session.add(Transaction(
        workspace_id=default_portfolio.workspace_id, portfolio_id=default_portfolio.id, ticker="MSFT",
        type="buy", shares=1.0, price=1.0, currency="CZK", date=date(2026, 2, 1), fx_to_czk=1.0,
        source="manual"))
    db_session.commit()  # a manual edit after the import: undo is already refused
    assert get_import_undo_status(db=db_session, portfolio=default_portfolio)["reason"] == "portfolio_changed"

    with patch("fx.bulk_fetch_fx", return_value={("USD", date(2026, 1, 2)): 23.0}):
        fx_backfill.fill_missing_rates(db_session, TEST_WORKSPACE_ID)

    db_session.expire_all()
    assert get_import_undo_status(db=db_session, portfolio=default_portfolio)["reason"] == "portfolio_changed"


def test_a_lookup_that_did_not_answer_is_retried_next_pass_not_parked(db_session, default_portfolio):
    _row(db_session, default_portfolio, "AAPL", "USD", date(2026, 1, 2), None)
    db_session.commit()
    release = threading.Event()

    def stalled(pairs):
        release.wait(5)
        return {}

    try:
        with patch("fx.bulk_fetch_fx", side_effect=stalled):
            fx_backfill.fill_missing_rates(db_session, TEST_WORKSPACE_ID, deadline=time.monotonic() + 0.2)
    finally:
        release.set()

    with patch("fx.bulk_fetch_fx", return_value={("USD", date(2026, 1, 2)): 22.0}):
        result = fx_backfill.fill_missing_rates(db_session, TEST_WORKSPACE_ID)
    assert result["filled_rows"] == 1
