"""Daily consistency check (plan 2026-12-03 roadmap, W4 item 86).

The pure comparison, the per-workspace read (a flat number of statements), the
alert record (counts and the workspace public id only), the failure path and
the job wiring (endpoint, heartbeat, /health expectation).
"""

from __future__ import annotations

import asyncio
import importlib
import logging
from datetime import date, datetime, timedelta, timezone
from unittest.mock import patch
from uuid import UUID

import pytest

import consistency_check as cc
import routers.internal_jobs as internal_jobs
from models import (
    BrokerBalance,
    BrokerConnection,
    BrokerPosition,
    BrokerSyncRun,
    JobRun,
    Portfolio,
    Transaction,
    Workspace,
)
from tests.helpers import count_queries, make_txn

NOW = datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc)
FRESH = NOW - timedelta(hours=2)
STALE = NOW - timedelta(hours=40)
SECOND_WORKSPACE = UUID("22222222-2222-4222-8222-222222222222")


def _txn(type_, shares, ticker="AAPL", day=1, **kw):
    return make_txn(ticker, type_, shares, 100.0, date=date(2026, 1, day), **kw)


def _cash(type_, amount, currency="EUR", day=1):
    return make_txn(ticker=None, type=type_, shares=0, price=0, amount=amount,
                    currency=currency, date=date(2026, 1, day))


def _position(ticker, quantity, as_of=FRESH):
    return BrokerPosition(ticker=ticker, provider_ticker=f"{ticker}_US_EQ", quantity=quantity,
                          avg_price=1.0, as_of=as_of)


def _balance(cash, currency="EUR", as_of=FRESH.date()):
    return BrokerBalance(base_currency=currency, cash=cash, as_of=as_of)


class TestLedgerOpenShares:
    def test_buys_sells_and_splits(self):
        rows = [_txn("buy", 10, day=1), _txn("sell", 4, day=2),
                _txn("split_close", 6, day=3), _txn("split_open", 12, day=3)]
        shares, oversells = cc.ledger_open_shares(rows)
        assert shares == {"AAPL": 12.0}
        assert oversells == 0

    def test_cash_rows_and_dividends_never_count(self):
        shares, oversells = cc.ledger_open_shares(
            [_cash("deposit", 500), _txn("buy", 3), _txn("dividend", 3, day=2)])
        assert shares == {"AAPL": 3.0} and oversells == 0

    def test_an_oversell_is_counted_and_only_closes_the_position(self):
        shares, oversells = cc.ledger_open_shares(
            [_txn("buy", 5, day=1), _txn("sell", 8, day=2), _txn("sell", 1, ticker="MSFT", day=3)])
        assert shares == {"AAPL": 0.0, "MSFT": 0.0}
        assert oversells == 2

    def test_a_sell_equal_to_the_position_is_not_an_oversell(self):
        _, oversells = cc.ledger_open_shares([_txn("buy", 5, day=1), _txn("sell", 5, day=2)])
        assert oversells == 0


class TestCheckPortfolio:
    def test_matching_snapshot_has_no_findings(self):
        result = cc.check_portfolio([_txn("buy", 10)], [_position("AAPL", 10)], None,
                                    history_complete=True, now=NOW)
        assert result.mismatches == 0 and result.positions_compared

    def test_quantity_difference_beyond_tolerance_is_counted_per_ticker(self):
        rows = [_txn("buy", 10), _txn("buy", 4, ticker="MSFT")]
        result = cc.check_portfolio(rows, [_position("AAPL", 9), _position("MSFT", 4.00001)], None,
                                    history_complete=True, now=NOW)
        assert result.position_mismatches == 1  # MSFT is inside the 0.0001 tolerance

    def test_a_ticker_only_the_broker_holds_is_a_mismatch(self):
        result = cc.check_portfolio([_txn("buy", 10)], [_position("AAPL", 10), _position("TSLA", 2)],
                                    None, history_complete=True, now=NOW)
        assert result.position_mismatches == 1

    def test_stale_snapshot_is_skipped_not_flagged(self):
        result = cc.check_portfolio([_txn("buy", 10)], [_position("AAPL", 1, as_of=STALE)], None,
                                    history_complete=True, now=NOW)
        assert result.position_mismatches == 0 and not result.positions_compared

    def test_incomplete_history_is_skipped_not_flagged(self):
        result = cc.check_portfolio([_txn("buy", 10)], [_position("AAPL", 1)],
                                    _balance(999), history_complete=False, now=NOW)
        assert result.mismatches == 0
        assert not result.positions_compared and not result.cash_compared

    def test_oversell_is_flagged_without_any_broker(self):
        result = cc.check_portfolio([_txn("buy", 1), _txn("sell", 2, day=2)], [], None,
                                    history_complete=False, now=NOW)
        assert result.negative_positions == 1 and result.mismatches == 1

    @pytest.mark.parametrize("broker_cash,flagged", [
        (1000.0, False),     # equal
        (1000.9, False),     # inside the 1.00 absolute tolerance
        (1009.0, False),     # inside 1 % of the balance
        (1100.0, True),      # a hundred off
        (900.0, True),
    ])
    def test_cash_tolerance(self, broker_cash, flagged):
        rows = [_cash("deposit", 1000.0)]
        result = cc.check_portfolio(rows, [], _balance(broker_cash), history_complete=True, now=NOW)
        assert result.cash_compared
        assert result.cash_mismatches == int(flagged)

    def test_cash_uses_the_account_currency_pile_only(self):
        rows = [_cash("deposit", 1000.0, "EUR"), _cash("deposit", 77.0, "USD")]
        result = cc.check_portfolio(rows, [], _balance(1000.0, "EUR"), history_complete=True, now=NOW)
        assert result.cash_mismatches == 0

    def test_trades_only_ledger_has_no_cash_story(self):
        result = cc.check_portfolio([_txn("buy", 1)], [], _balance(5000.0), history_complete=True, now=NOW)
        assert not result.cash_compared and result.cash_mismatches == 0

    def test_stale_cash_snapshot_is_skipped(self):
        result = cc.check_portfolio([_cash("deposit", 10.0)], [], _balance(5000.0, as_of=STALE.date()),
                                    history_complete=True, now=NOW)
        assert not result.cash_compared

    def test_trade_cash_follows_the_ledger_rule(self):
        # buy 2 x 100 settled in EUR with a cash_amount (T212 "Total"), after a 1000 deposit
        buy = _txn("buy", 2)
        buy.cash_amount, buy.cash_currency = 205.0, "EUR"
        result = cc.check_portfolio([_cash("deposit", 1000.0), buy], [_position("AAPL", 2)],
                                    _balance(795.0), history_complete=True, now=NOW)
        assert result.mismatches == 0 and result.cash_compared and result.positions_compared


def _workspace(db, workspace_id, name):
    if db.get(Workspace, workspace_id) is None:
        db.add(Workspace(id=workspace_id, name=name))
        db.flush()


@pytest.fixture
def workspace(db_session, test_workspace):
    return test_workspace


class TestCheckWorkspace:
    @staticmethod
    def _add(db, workspace, name, **kw):
        portfolio = Portfolio(workspace_id=workspace.id, name=name)
        db.add(portfolio)
        db.flush()
        base = dict(workspace_id=workspace.id, portfolio_id=portfolio.id)
        deposit = _cash("deposit", 500.0)
        deposit.workspace_id, deposit.portfolio_id = workspace.id, portfolio.id
        buy = _txn("buy", 10, workspace_id=workspace.id, portfolio_id=portfolio.id)
        db.add_all([deposit, buy])
        conn = BrokerConnection(broker="trading212", api_key="k" * 20, **base)
        db.add(conn)
        db.flush()
        db.add(BrokerSyncRun(connection_id=conn.id, broker="trading212", credential_generation=1,
                             mode="incremental",
                             state="fetching" if kw.get("incomplete") else "completed", **base))
        position = _position("AAPL", 7 if kw.get("mismatch") else 10)
        position.broker = "trading212"
        balance = _balance(500.0)
        balance.broker = "trading212"
        for row in (position, balance):
            for key, value in base.items():
                setattr(row, key, value)
            db.add(row)
        db.commit()
        return portfolio

    def test_clean_workspace_reports_compared_counts_and_no_findings(self, db_session, workspace):
        self._add(db_session, workspace, "A")
        self._add(db_session, workspace, "B")
        out = cc.check_workspace(db_session, workspace.id, now=NOW)
        assert out == {"portfolios": 2, "flagged_portfolios": 0, "positions_compared": 2,
                       "cash_compared": 2, "position_mismatches": 0, "cash_mismatches": 0,
                       "negative_positions": 0}

    def test_one_mismatching_portfolio_is_flagged(self, db_session, workspace):
        self._add(db_session, workspace, "A")
        self._add(db_session, workspace, "B", mismatch=True)
        out = cc.check_workspace(db_session, workspace.id, now=NOW)
        assert out["flagged_portfolios"] == 1 and out["position_mismatches"] == 1

    def test_an_unfinished_history_run_skips_the_comparison(self, db_session, workspace):
        self._add(db_session, workspace, "A", mismatch=True, incomplete=True)
        out = cc.check_workspace(db_session, workspace.id, now=NOW)
        assert out["flagged_portfolios"] == 0 and out["positions_compared"] == 0

    def test_other_workspaces_are_never_read(self, db_session, workspace):
        self._add(db_session, workspace, "A", mismatch=True)
        _workspace(db_session, SECOND_WORKSPACE, "Other")
        out = cc.check_workspace(db_session, SECOND_WORKSPACE, now=NOW)
        assert out["portfolios"] == 0 and out["flagged_portfolios"] == 0
        assert out["position_mismatches"] == 0

    def test_statement_count_does_not_grow_with_portfolios(self, db_session, workspace):
        self._add(db_session, workspace, "A")
        with count_queries(db_session) as small:
            cc.check_workspace(db_session, workspace.id, now=NOW)
        for i in range(6):
            self._add(db_session, workspace, f"N{i}", mismatch=bool(i % 2))
        with count_queries(db_session) as large:
            cc.check_workspace(db_session, workspace.id, now=NOW)
        assert small.count == large.count, large.describe()
        assert large.count <= 8


class TestJobPass:
    def test_flagged_workspace_is_logged_with_counts_and_public_id_only(
        self, db_session, workspace, caplog
    ):
        TestCheckWorkspace._add(db_session, workspace, "Secret portfolio name", mismatch=True)
        with caplog.at_level(logging.WARNING, logger="portfyl.consistency_check"):
            events = asyncio.run(cc.consistency_check_all_workspaces(db_session, now=NOW))
        assert len(events) == 1
        assert events[0]["workspace"] == str(workspace.public_id)
        record = next(r for r in caplog.records if "consistency_check_mismatch" in r.getMessage())
        message = record.getMessage()
        assert f"workspace={workspace.public_id}" in message
        assert "position_mismatches=1" in message and "flagged_portfolios=1" in message
        for private in ("AAPL", "Secret", "unit-tests@example.com", "100.0"):
            assert private not in message
        assert not any(private in str(events) for private in ("AAPL", "Secret"))

    def test_clean_workspace_logs_nothing_and_returns_no_events(self, db_session, workspace, caplog):
        TestCheckWorkspace._add(db_session, workspace, "A")
        with caplog.at_level(logging.DEBUG, logger="portfyl.consistency_check"):
            events = asyncio.run(cc.consistency_check_all_workspaces(db_session, now=NOW))
        assert events == []
        assert not [r for r in caplog.records if "consistency_check" in r.getMessage()]

    def test_a_workspace_that_cannot_be_checked_fails_the_pass(self, db_session, workspace, caplog):
        TestCheckWorkspace._add(db_session, workspace, "A")
        with patch("consistency_check.check_workspace", side_effect=ValueError("row 7: AAPL 123.45")), \
             caplog.at_level(logging.ERROR, logger="portfyl.consistency_check"):
            with pytest.raises(cc.ConsistencyCheckError, match="1 workspace"):
                asyncio.run(cc.consistency_check_all_workspaces(db_session, now=NOW))
        message = next(r.getMessage() for r in caplog.records if "consistency_check_failed" in r.getMessage())
        assert "error_type=ValueError" in message and f"workspace={workspace.public_id}" in message
        assert "AAPL" not in message and "123.45" not in message

    def test_the_pass_writes_nothing(self, db_session, workspace):
        TestCheckWorkspace._add(db_session, workspace, "A", mismatch=True)
        before = {
            "rows": db_session.query(JobRun).count(),
            "txns": db_session.query(Transaction).count(),
        }
        asyncio.run(cc.consistency_check_all_workspaces(db_session, now=NOW))
        assert db_session.query(JobRun).count() == before["rows"]
        assert db_session.query(Transaction).count() == before["txns"]
        assert not db_session.new and not db_session.dirty and not db_session.deleted


class TestJobWiring:
    def test_both_cloud_jobs_can_record_a_heartbeat(self, db_session):
        """billing_reconcile used to be missing from RECURRING_JOB_NAMES: its
        endpoint ran the pass and then failed in mark_job_succeeded."""
        import jobs

        for name in ("billing_reconcile", "consistency_check"):
            jobs.mark_job_succeeded(db_session, name, when=NOW)
        db_session.commit()
        assert {r.job_name for r in db_session.query(JobRun)} == {"billing_reconcile", "consistency_check"}

    def test_endpoint_is_off_by_default(self, monkeypatch):
        monkeypatch.setattr(internal_jobs, "verify_scheduler_token", lambda auth: None)
        monkeypatch.delenv(cc.ENABLED_ENV, raising=False)
        with patch("consistency_check.consistency_check_all_workspaces") as pass_fn:
            result = internal_jobs.run_consistency_check_job(authorization="Bearer x")
        assert result == {"job": "consistency_check", "skipped": "disabled"}
        pass_fn.assert_not_called()

    def test_endpoint_runs_the_pass_and_records_the_heartbeat_when_on(self, monkeypatch, db_session):
        monkeypatch.setattr(internal_jobs, "verify_scheduler_token", lambda auth: None)
        monkeypatch.setenv(cc.ENABLED_ENV, "1")
        calls = []

        async def fake_pass(db):
            calls.append("pass")
            return [{"workspace": "w"}]

        marked = []
        with patch("consistency_check.consistency_check_all_workspaces", fake_pass), \
             patch("jobs.mark_job_succeeded", lambda db, name: marked.append(name)):
            result = internal_jobs.run_consistency_check_job(authorization="Bearer x")
        assert calls == ["pass"] and marked == ["consistency_check"]
        assert result == {"job": "consistency_check", "events": 1}

    def test_endpoint_requires_the_scheduler_identity(self, monkeypatch):
        monkeypatch.setenv(cc.ENABLED_ENV, "1")
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc:
            internal_jobs.run_consistency_check_job(authorization=None)
        assert exc.value.status_code == 401

    def test_a_failed_pass_does_not_record_the_heartbeat(self, monkeypatch):
        monkeypatch.setattr(internal_jobs, "verify_scheduler_token", lambda auth: None)
        monkeypatch.setenv(cc.ENABLED_ENV, "1")

        async def failing_pass(db):
            raise cc.ConsistencyCheckError("1 workspace(s) could not be checked")

        with patch("consistency_check.consistency_check_all_workspaces", failing_pass), \
             patch("jobs.mark_job_succeeded") as marked:
            with pytest.raises(cc.ConsistencyCheckError):
                internal_jobs.run_consistency_check_job(authorization="Bearer x")
        marked.assert_not_called()

    @pytest.mark.parametrize("flag,expected", [("1", True), ("0", False), ("", False)])
    def test_health_expects_the_heartbeat_only_when_the_job_is_on(self, monkeypatch, flag, expected):
        import main  # first imported under the local edition (edge_trust needs a token in cloud)

        monkeypatch.setenv(cc.ENABLED_ENV, flag)
        monkeypatch.setenv("PORTFYL_EDITION", "cloud")
        try:
            main = importlib.reload(main)
            assert ("consistency_check" in main._JOB_MAX_AGES) is expected
            if expected:
                assert main._JOB_MAX_AGES["consistency_check"] == timedelta(hours=26)
        finally:
            monkeypatch.setenv("PORTFYL_EDITION", "local")
            monkeypatch.delenv(cc.ENABLED_ENV, raising=False)
            importlib.reload(main)

    def test_local_edition_never_expects_it(self, monkeypatch):
        import main

        monkeypatch.setenv(cc.ENABLED_ENV, "1")
        monkeypatch.setenv("PORTFYL_EDITION", "local")
        try:
            assert "consistency_check" not in importlib.reload(main)._JOB_MAX_AGES
        finally:
            monkeypatch.delenv(cc.ENABLED_ENV, raising=False)
            importlib.reload(main)


def test_enabled_flag_parsing():
    assert cc.consistency_check_enabled({"PORTFYL_CONSISTENCY_CHECK": "1"}) is True
    assert cc.consistency_check_enabled({"PORTFYL_CONSISTENCY_CHECK": " 1 "}) is True
    assert cc.consistency_check_enabled({"PORTFYL_CONSISTENCY_CHECK": "true"}) is False
    assert cc.consistency_check_enabled({}) is False
