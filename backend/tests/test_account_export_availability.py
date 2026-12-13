"""Terms 8.6 / Directive 2019/770 art. 16(3)-(4): the data export is free, open
on every plan and state of the contract, and nothing deletes the data of a
workspace merely because its paid plan ended."""

from __future__ import annotations

import json
import zipfile
from datetime import date, datetime, timedelta, timezone
from io import BytesIO

import pytest
from fastapi.routing import APIRoute

import main
from account_deletion import purge_due_workspace_deletions
from data_retention import cleanup_retained_operational_data
from edition import Edition
from entitlements import resolve_entitlements
from models import (
    Benchmark,
    OptionsTrade,
    Portfolio,
    PolymarketPosition,
    Subscription,
    Transaction,
    TrialGrant,
    Watchlist,
)
from plans import PlanTier
from routers.account import export_workspace_data
from tests.test_account_export import _seed_export_rows

EXPORT_PATH = "/api/settings/account/export"
LONG_AGO = datetime(2026, 1, 1, tzinfo=timezone.utc)
NOW = datetime(2026, 12, 7, 12, 0, tzinfo=timezone.utc)


def _dependency_names(dependant) -> set[str]:
    names: set[str] = set()
    for sub in dependant.dependencies:
        names.add(getattr(sub.call, "__qualname__", repr(sub.call)))
        names |= _dependency_names(sub)
    return names


def _api_routes(routes):
    # Newer FastAPI keeps included routers lazy; each one yields per-route
    # contexts with the effective path and dependant (router-level
    # dependencies merged in). Older FastAPI flattens them to APIRoute.
    for route in routes:
        if isinstance(route, APIRoute):
            yield route
        elif hasattr(route, "effective_route_contexts"):
            for context in route.effective_route_contexts():
                if getattr(context, "dependant", None) is not None:
                    yield context


def _export_routes() -> list:
    return [
        route
        for route in _api_routes(main.app.routes)
        if route.path == EXPORT_PATH and "GET" in route.methods
    ]


def test_export_route_has_only_authentication_dependencies():
    """No entitlement check or capacity check may be put in front of the export:
    it must work on Free and after a plan ended. The one extra dependency is the
    plan-independent abuse guard (`export_rate_limit`: 10 an hour per workspace,
    the same on every plan, see tests/test_account_export_rate_limit.py)."""
    [route] = _export_routes()
    names = _dependency_names(route.dependant)

    allowed = {"get_db", "get_request_context", "csrf_guard", "export_rate_limit"}
    assert names <= allowed, f"unexpected dependencies on the export: {names - allowed}"


def _downgrade_to_free_with_paid_era_data(db, context):
    """A workspace that once paid (Pro subscription, then ended) and used a
    trial, holding more than the Free plan offers and data of features the
    Free plan does not have (broker connection, options, Polymarket)."""
    workspace_id = context.workspace.id
    portfolio, _transaction = _seed_export_rows(db, context)
    extra = [
        Portfolio(workspace_id=workspace_id, name=f"Extra {index}", is_default=False)
        for index in range(3)
    ]
    db.add_all(extra)
    db.add_all([
        Watchlist(workspace_id=workspace_id, name=f"List {index}")
        for index in range(3)
    ])
    db.flush()
    db.add_all([
        Benchmark(
            workspace_id=workspace_id,
            portfolio_id=portfolio.id,
            name="Mine",
            kind="custom",
            is_default=False,
            is_preset=False,
        ),
        OptionsTrade(
            workspace_id=workspace_id,
            portfolio_id=portfolio.id,
            underlying="MSFT",
            strike=450,
            expiry=date(2026, 12, 18),
            put_call="C",
            quantity=1,
            open_price=8.5,
            open_date=date(2026, 1, 10),
            status="open",
        ),
        PolymarketPosition(
            workspace_id=workspace_id,
            portfolio_id=portfolio.id,
            condition_id="condition-1",
            asset_id="asset-1",
            market_slug="example-market",
            question="Will the example happen?",
            outcome="Yes",
            size=10,
            avg_price=0.4,
            current_price=0.5,
            status="open",
        ),
        Subscription(
            workspace_id=workspace_id,
            stripe_subscription_id="sub_ended",
            stripe_customer_id="cus_ended",
            stripe_price_id="price_pro",
            plan="pro",
            status="canceled",
            ended_at=LONG_AGO + timedelta(days=60),
        ),
        TrialGrant(
            workspace_id=workspace_id,
            started_at=LONG_AGO,
            ends_at=LONG_AGO + timedelta(days=10),
        ),
    ])
    db.flush()


def test_export_works_on_free_after_paid_plan_and_trial_ended(db_session, request_context):
    _downgrade_to_free_with_paid_era_data(db_session, request_context)

    entitlements = resolve_entitlements(
        db_session,
        edition=Edition.CLOUD,
        workspace_id=request_context.workspace.id,
        now=NOW,
    )
    # The premise: the workspace really is on Free now, with more rows than the
    # Free limits allow and a broker connection the Free plan does not include.
    assert entitlements.plan is PlanTier.FREE
    assert entitlements.limits.portfolios == 1
    assert entitlements.limits.broker_connections == 0

    response = export_workspace_data(db_session, request_context, format="json")
    payload = json.loads(response.body)

    assert len(payload["portfolios"]) == 4  # Free allows 1
    assert len(payload["watchlists"]) == 4  # Free allows 1
    assert len(payload["broker_connections"]) == 1  # Free allows 0
    assert len(payload["options_trades"]) == 1
    assert len(payload["polymarket_positions"]) == 1
    assert len(payload["benchmarks"]) == 1
    assert payload["billing"]["subscriptions"][0]["status"] == "canceled"


def test_csv_export_works_on_free_and_holds_the_data_of_gone_features(
    db_session, request_context
):
    _downgrade_to_free_with_paid_era_data(db_session, request_context)

    response = export_workspace_data(db_session, request_context, format="csv")

    assert response.media_type == "application/zip"
    names = set(zipfile.ZipFile(BytesIO(response.body)).namelist())
    assert {"portfolios.csv", "options_trades.csv", "polymarket_positions.csv"} <= names


def test_ending_a_paid_plan_deletes_no_data(db_session, request_context):
    """Neither the daily cleanups nor the deferred-deletion purge touch a
    workspace because its subscription or trial ended, even a year later."""
    _downgrade_to_free_with_paid_era_data(db_session, request_context)
    db_session.commit()
    workspace_id = request_context.workspace.id

    def counts():
        return (
            db_session.query(Portfolio).filter_by(workspace_id=workspace_id).count(),
            db_session.query(Transaction).filter_by(workspace_id=workspace_id).count(),
            db_session.query(OptionsTrade).filter_by(workspace_id=workspace_id).count(),
            db_session.query(PolymarketPosition).filter_by(workspace_id=workspace_id).count(),
        )

    before = counts()
    assert all(before)

    later = NOW + timedelta(days=365)
    cleanup_retained_operational_data(db_session, now=later)
    summary = purge_due_workspace_deletions(db_session, identity_admin=object(), now=later)

    assert summary["purged"] == 0
    assert counts() == before
    assert (
        db_session.query(Subscription)
        .filter_by(workspace_id=workspace_id, stripe_subscription_id="sub_ended")
        .one()
        .ended_at
        is not None
    )


def test_export_is_audited_but_not_counted_against_any_usage_quota(
    db_session, request_context
):
    from models import UsageCounter, UsageReservation

    export_workspace_data(db_session, request_context, format="json")

    assert db_session.query(UsageCounter).count() == 0
    assert db_session.query(UsageReservation).count() == 0


@pytest.mark.parametrize("fmt", ["json", "csv"])
def test_repeated_exports_are_not_throttled_by_the_application(
    db_session, request_context, fmt
):
    for _ in range(5):
        assert export_workspace_data(db_session, request_context, format=fmt).status_code == 200
