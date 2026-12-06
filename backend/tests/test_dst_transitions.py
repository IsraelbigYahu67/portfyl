"""Daylight-saving transitions (plan W4 item 84).

The days that matter are the EU changes (2026-03-29, 2026-10-25, 2027-03-28)
and the US ones (2026-03-08, 2026-11-01). All fall on a Sunday, so they also
sit in the weekend before a Monday trading day. Checked here:

* broker local timestamps -> UTC (`executed_at`) while the ledger `date` stays
  the broker's local calendar day, for IBKR (New York), DEGIRO (Amsterdam) and
  XTB (Warsaw), including the nonexistent and the repeated local hour;
* dividend ex-dates from a tz-aware provider history keep their local calendar
  day (the month bucket the forecast puts them in);
* the daily value/cash-flow series ("snapshots"): a weekend transaction is
  counted once, on the next trading day, and no day is duplicated or lost;
* the broker auto-sync fires exactly once per local day across the change.
"""
from __future__ import annotations

import io
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch
from zoneinfo import ZoneInfo

import pandas as pd
import pytest
from openpyxl import Workbook

import jobs
from importers.base import ImportFile
from importers.formats import degiro_transactions, ibkr_flex, xtb
from importers.instruments import DefaultInstrumentResolver
from routers import analytics
from routers import portfolio
from tests.helpers import make_txn
from transaction_ordering import chronological_key

UTC = timezone.utc

# (label, calendar day of the change, IANA zone that changes)
TRANSITIONS = [
    ("eu-spring-2026", date(2026, 3, 29), "Europe/Prague"),
    ("eu-fall-2026", date(2026, 10, 25), "Europe/Prague"),
    ("eu-spring-2027", date(2027, 3, 28), "Europe/Prague"),
    ("us-spring-2026", date(2026, 3, 8), "America/New_York"),
    ("us-fall-2026", date(2026, 11, 1), "America/New_York"),
]
TRANSITION_IDS = [t[0] for t in TRANSITIONS]


# --- broker local time -> UTC ---------------------------------------------------

class TestIbkrNewYork:
    def test_summer_and_winter_offsets_around_the_us_changes(self):
        # 2026-03-08 02:00 EST -> 03:00 EDT; 2026-11-01 02:00 EDT -> 01:00 EST.
        day, at = ibkr_flex._when("20260307;153000")
        assert day == date(2026, 3, 7) and at == datetime(2026, 3, 7, 20, 30, tzinfo=UTC)   # EST
        day, at = ibkr_flex._when("20260308;153000")
        assert day == date(2026, 3, 8) and at == datetime(2026, 3, 8, 19, 30, tzinfo=UTC)   # EDT
        day, at = ibkr_flex._when("20261031;153000")
        assert day == date(2026, 10, 31) and at == datetime(2026, 10, 31, 19, 30, tzinfo=UTC)  # EDT
        day, at = ibkr_flex._when("20261101;153000")
        assert day == date(2026, 11, 1) and at == datetime(2026, 11, 1, 20, 30, tzinfo=UTC)  # EST

    def test_the_skipped_hour_keeps_its_date(self):
        _, before = ibkr_flex._when("20260308;015959")
        day, gap = ibkr_flex._when("20260308;023000")     # does not exist in New York
        _, after = ibkr_flex._when("20260308;030000")
        assert day == date(2026, 3, 8)
        # Real timestamps jump from 01:59:59 EST straight to 03:00:00 EDT, one second apart.
        assert after - before == timedelta(seconds=1)
        assert before.date() == after.date() == gap.date() == date(2026, 3, 8)

    def test_the_repeated_hour_keeps_its_date_and_order(self):
        _, first = ibkr_flex._when("20261101;003000")     # EDT
        day, repeated = ibkr_flex._when("20261101;013000")  # ambiguous: first pass
        _, later = ibkr_flex._when("20261101;023000")     # EST
        assert day == date(2026, 11, 1)
        assert first < repeated < later

    def test_an_evening_trade_stays_on_the_local_day_when_utc_rolls_over(self):
        # 21:30 EST on Sunday-after-fall-back is already Monday 02:30 UTC.
        day, at = ibkr_flex._when("20261101;213000")
        assert day == date(2026, 11, 1)
        assert at == datetime(2026, 11, 2, 2, 30, tzinfo=UTC)

    def test_date_only_rows_have_no_time(self):
        assert ibkr_flex._when("20261101") == (date(2026, 11, 1), None)


class _Resolver:
    def resolve_many(self, refs):
        return {ref: "AAPL" for ref in refs}


def _degiro_csv(day: str, time_: str) -> ImportFile:
    header = ("Date,Time,Product,ISIN,Reference exchange,Venue,Quantity,Price,,Local value,,Value,,"
              "Exchange rate,AutoFX Fee,Transaction and/or third party fees,,Total,,Order ID\n")
    row = (f"{day},{time_},APPLE INC,US0378331005,NDQ,XNAS,10,190.50,USD,-1905.00,USD,-1830.12,EUR,"
           "1.0409,-4.58,-1.00,EUR,-1835.70,EUR,order-1\n")
    return ImportFile("t.csv", (header + row).encode())


class TestDegiroAmsterdam:
    @pytest.mark.parametrize("day,time_,expected_utc", [
        ("28-03-2026", "15:00", datetime(2026, 3, 28, 14, 0, tzinfo=UTC)),   # CET
        ("29-03-2026", "15:00", datetime(2026, 3, 29, 13, 0, tzinfo=UTC)),   # CEST
        ("24-10-2026", "15:00", datetime(2026, 10, 24, 13, 0, tzinfo=UTC)),  # CEST
        ("25-10-2026", "15:00", datetime(2026, 10, 25, 14, 0, tzinfo=UTC)),  # CET
        ("27-03-2027", "15:00", datetime(2027, 3, 27, 14, 0, tzinfo=UTC)),
        ("28-03-2027", "15:00", datetime(2027, 3, 28, 13, 0, tzinfo=UTC)),
    ])
    def test_offsets(self, day, time_, expected_utc):
        [row] = degiro_transactions.FORMAT.parse(_degiro_csv(day, time_), _Resolver()).rows
        assert row["executed_at"] == expected_utc
        d, m, y = (int(p) for p in day.split("-"))
        assert row["date"] == date(y, m, d)

    @pytest.mark.parametrize("day", ["29-03-2026", "25-10-2026", "28-03-2027"])
    def test_ambiguous_and_missing_local_times_keep_the_day(self, day):
        d, m, y = (int(p) for p in day.split("-"))
        for time_ in ("02:30", "02:59", "03:00"):
            [row] = degiro_transactions.FORMAT.parse(_degiro_csv(day, time_), _Resolver()).rows
            assert row["date"] == date(y, m, d)
            assert row["executed_at"].date() == date(y, m, d)   # 01:00-02:00 UTC, same day


def _xtb_file(when: datetime) -> ImportFile:
    wb = Workbook()
    ws = wb.active
    ws.title = "CASH OPERATION HISTORY"
    ws.append(["Account", "51234567"])
    ws.append(["Currency", "CZK"])
    ws.append([])
    ws.append(["ID", "Type", "Time", "Comment", "Symbol", "Amount"])
    ws.append([2, "Stocks/ETF purchase", when, "OPEN BUY 10 @ 190.50", "AAPL.US", -44005.5])
    wb.create_sheet("CLOSED POSITION HISTORY")
    buffer = io.BytesIO()
    wb.save(buffer)
    return ImportFile("xtb.xlsx", buffer.getvalue())


class TestXtbWarsaw:
    @pytest.mark.parametrize("when,expected_utc", [
        (datetime(2026, 3, 28, 23, 30), datetime(2026, 3, 28, 22, 30, tzinfo=UTC)),
        (datetime(2026, 3, 29, 0, 30), datetime(2026, 3, 28, 23, 30, tzinfo=UTC)),
        (datetime(2026, 3, 29, 12, 0), datetime(2026, 3, 29, 10, 0, tzinfo=UTC)),
        (datetime(2026, 10, 24, 12, 0), datetime(2026, 10, 24, 10, 0, tzinfo=UTC)),
        (datetime(2026, 10, 25, 12, 0), datetime(2026, 10, 25, 11, 0, tzinfo=UTC)),
        (datetime(2027, 3, 28, 12, 0), datetime(2027, 3, 28, 10, 0, tzinfo=UTC)),
    ])
    def test_the_statement_day_is_the_local_day_and_executed_at_is_utc(self, when, expected_utc):
        result = xtb.FORMAT.parse(_xtb_file(when), DefaultInstrumentResolver(figi=None))
        buys = [r for r in result.rows if r["type"] == "buy"]
        assert len(buys) == 1
        assert buys[0]["date"] == when.date()
        assert buys[0]["executed_at"] == expected_utc


# --- dividends: tz-aware provider history keeps the local calendar day ---------------

def _epoch(day: date) -> int:
    return int(datetime(day.year, day.month, day.day, 12, tzinfo=UTC).timestamp())


class _Frozen(datetime):
    frozen = datetime(2026, 3, 9, 12, 0)

    @classmethod
    def now(cls, tz=None):
        return cls.frozen if tz is None else cls.frozen.replace(tzinfo=tz)


@pytest.mark.parametrize("zone", ["Europe/London", "Europe/Prague", "America/New_York"])
def test_dividend_ex_dates_keep_their_local_day_and_month_around_the_change(
    db_session, pid, default_portfolio, monkeypatch, zone,
):
    """An ex-date at local midnight on the 1st must not slide into the previous
    month because the zone is on summer time (Europe/London 2025-10-01 00:00
    BST is 2025-09-30 23:00 UTC)."""
    db_session.add(make_txn("QRT", "buy", 10, 100, portfolio_id=pid))
    db_session.commit()
    ex_days = [date(2025, 4, 1), date(2025, 7, 1), date(2025, 10, 1), date(2026, 1, 2)]
    history = pd.Series(
        [0.10, 0.20, 0.30, 0.40],
        index=pd.DatetimeIndex([pd.Timestamp(d).tz_localize(zone) for d in ex_days]),
    )
    infos = {"QRT": {"shortName": "Qrt", "currency": "USD"}}
    monkeypatch.setattr(portfolio, "datetime", _Frozen)
    monkeypatch.setattr(portfolio.market_data, "get_infos", lambda _: infos)
    monkeypatch.setattr(portfolio.market_data, "get_info", lambda t: infos[t])
    monkeypatch.setattr(portfolio.market_data, "ticker_attrs",
                        lambda symbols, attr: {s: history for s in symbols})
    monkeypatch.setattr(portfolio, "_live_to_usd", lambda _: 1.0)

    outlook = portfolio.get_dividend_forecast(db=db_session, portfolio=default_portfolio)["outlook"]

    entries = {(row["year"], row["month"]): [e["amount"] for e in row["entries"]]
               for row in outlook["months"] if row["entries"]}
    assert entries == {
        (2026, "Apr"): [1.0],
        (2026, "Jul"): [2.0],
        (2026, "Oct"): [3.0],
        (2027, "Jan"): [4.0],
    }


def test_provider_unix_timestamps_map_to_the_utc_calendar_day():
    # Provider epochs are UTC instants; the transition day must not shift them.
    for day in (date(2026, 3, 29), date(2026, 10, 25), date(2027, 3, 28),
                date(2026, 3, 8), date(2026, 11, 1)):
        midnight = int(datetime(day.year, day.month, day.day, tzinfo=UTC).timestamp())
        assert portfolio._ts_to_date_str(midnight) == day.isoformat()
        assert portfolio._ts_to_date_str(midnight + 86399) == day.isoformat()
        assert portfolio._ts_to_date_str(midnight - 1) == (day - timedelta(days=1)).isoformat()


# --- ledger ordering ---------------------------------------------------------------

@pytest.mark.parametrize("label,day,zone", TRANSITIONS, ids=TRANSITION_IDS)
def test_rows_on_either_side_of_the_change_sort_by_real_time(label, day, zone):
    """Two executions an hour apart in real time keep their order even though
    the local wall clock jumps or repeats."""
    tz = ZoneInfo(zone)
    base = datetime.combine(day, datetime.min.time(), tzinfo=UTC)
    # Instants straddling the change, 30 minutes apart.
    instants = [base + timedelta(hours=h, minutes=m) for h in range(4, 9) for m in (0, 30)]
    rows = [make_txn("AAPL", "buy", 1, 1, date=i.astimezone(tz).date()) for i in instants]
    for row, instant in zip(rows, instants):
        row.executed_at = instant
    shuffled = sorted(rows, key=lambda r: -r.executed_at.timestamp())
    assert [r.executed_at for r in sorted(shuffled, key=chronological_key)] == instants


# --- daily value series ("snapshots") --------------------------------------------------

def _trading_days(day: date) -> pd.DatetimeIndex:
    return pd.bdate_range(day - timedelta(days=6), day + timedelta(days=6))


@pytest.mark.parametrize("label,day,zone", TRANSITIONS, ids=TRANSITION_IDS)
def test_weekend_transactions_land_once_on_the_next_trading_day(label, day, zone):
    days = [d.date() for d in _trading_days(day)]
    saturday = day - timedelta(days=(day.weekday() - 5) % 7)   # the weekend around `day`
    friday = saturday - timedelta(days=1)
    monday = saturday + timedelta(days=2)
    assert monday in days and saturday not in days and day.weekday() == 6
    rows = {
        friday: [make_txn(date=friday)],
        saturday: [make_txn(date=saturday)],
        day: [make_txn(date=day), make_txn(date=day)],
        monday: [make_txn(date=monday)],
    }
    buckets = analytics._bucket_by_trading_day(rows, days)

    assert len(buckets) == len(days)
    assert sum(len(b) for b in buckets) == 5                   # each row exactly once
    assert len(buckets[days.index(friday)]) == 1
    assert len(buckets[days.index(monday)]) == 4               # Sat + 2x Sun + Mon
    assert all(not b for i, b in enumerate(buckets)
               if days[i] not in (friday, monday))


@pytest.mark.parametrize("zone", ["Europe/Prague", "America/New_York"])
def test_bucketing_a_tz_aware_index_uses_the_local_calendar_day(zone):
    """A tz-aware daily index (some provider versions) must bucket on its own
    local midnight, not the UTC day of that instant."""
    idx = pd.date_range("2026-10-23", "2026-11-03", freq="B", tz=zone)
    days = [d.date() for d in idx]
    assert days == [d.date() for d in pd.bdate_range("2026-10-23", "2026-11-03")]
    rows = {date(2026, 10, 25): [make_txn(date=date(2026, 10, 25))],
            date(2026, 11, 1): [make_txn(date=date(2026, 11, 1))]}
    buckets = analytics._bucket_by_trading_day(rows, days)
    assert [len(b) for b in buckets].count(1) == 2
    assert len(buckets[days.index(date(2026, 10, 26))]) == 1
    assert len(buckets[days.index(date(2026, 11, 2))]) == 1


@pytest.mark.parametrize("label,day,zone", TRANSITIONS, ids=TRANSITION_IDS)
def test_value_series_has_no_duplicate_or_missing_day_and_counts_weekend_buys_once(label, day, zone):
    index = _trading_days(day)
    closes = pd.DataFrame({"AAPL": [100.0 + i for i in range(len(index))]}, index=index)
    saturday = day - timedelta(days=1)
    monday = day + timedelta(days=1)
    txns = [
        make_txn("AAPL", "buy", 10, 100.0, date=index[0].date() - timedelta(days=3), portfolio_id=1),
        make_txn("AAPL", "buy", 5, 100.0, date=saturday, portfolio_id=1),
        make_txn("AAPL", "buy", 5, 100.0, date=day, portfolio_id=1),
    ]
    with patch("routers.analytics._load_close_panel", return_value=closes), \
         patch("routers.analytics.market_data.get_infos",
               return_value={"AAPL": {"currency": "USD"}}), \
         patch("routers.analytics._fx_to_usd_series", return_value={}):
        V, C, out_index = analytics._build_value_cashflow_series(
            txns, index[0].date() - timedelta(days=1), "USD")

    assert out_index.is_unique and out_index.is_monotonic_increasing
    assert list(out_index) == list(index)
    assert day not in [d.date() for d in out_index]
    monday_pos = [d.date() for d in index].index(monday)
    friday_pos = monday_pos - 1
    # Both weekend buys (10 shares in total) are booked on Monday, once.
    assert C.iloc[monday_pos] == pytest.approx(10 * 100.0)
    assert C.iloc[friday_pos] == 0.0
    assert V.iloc[friday_pos] == pytest.approx(10 * closes["AAPL"].iloc[friday_pos])
    assert V.iloc[monday_pos] == pytest.approx(20 * closes["AAPL"].iloc[monday_pos])
    assert C.sum() == pytest.approx(10 * 100.0)   # first buy is pre-seeded, never a flow


# --- broker auto-sync schedule ------------------------------------------------------------

def _fires_per_local_day(zone: str, around: date, daily_time: str) -> dict[date, int]:
    tz = ZoneInfo(zone)
    now = datetime.combine(around - timedelta(days=3), datetime.min.time(), tzinfo=UTC)
    end = now + timedelta(days=7)
    last_run = None
    fires: dict[date, int] = {}
    while now < end:
        if jobs.sync_due(now, "daily", daily_time, 6, last_run, tz):
            last_run = now
            local_day = now.astimezone(tz).date()
            fires[local_day] = fires.get(local_day, 0) + 1
        now += timedelta(minutes=1)
    return fires


@pytest.mark.parametrize("label,day,zone", TRANSITIONS, ids=TRANSITION_IDS)
@pytest.mark.parametrize("daily_time", ["00:30", "01:30", "02:00", "02:30", "03:00", "12:00"])
def test_daily_sync_fires_once_per_local_day_across_the_change(label, day, zone, daily_time):
    fires = _fires_per_local_day(zone, day, daily_time)
    for offset in (-1, 0, 1):
        local_day = day + timedelta(days=offset)
        assert fires.get(local_day) == 1, (local_day, fires)


@pytest.mark.parametrize("label,day,zone", TRANSITIONS, ids=TRANSITION_IDS)
def test_next_sync_run_is_never_in_the_past_across_the_change(label, day, zone):
    tz = ZoneInfo(zone)
    now = datetime.combine(day - timedelta(days=1), datetime.min.time(), tzinfo=UTC)
    last_run = now
    for _ in range(72 * 4):
        nxt = jobs.next_sync_run(now, "daily", "02:30", 6, last_run, tz)
        assert nxt is None or nxt >= now
        now += timedelta(minutes=15)
