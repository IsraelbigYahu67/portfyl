"""Roadmap W6 items 127 and 133: the boolean `past_due` field of
GET /billing/status (read by the in-app dunning banner) and the `paused`
state seen through the status payload. Stripe is faked."""

from __future__ import annotations

import pytest

import routers.billing as billing_router
from billing_config import BillingConfig
from billing_sync import apply_subscription
from tests.test_billing import (  # noqa: F401 - fixtures are imported by name
    ENV,
    NOW,
    _add_customer,
    _fake_request,
    _remote,
)


@pytest.fixture
def config() -> BillingConfig:
    return BillingConfig.from_env(ENV)


def _status(db, request_context, config):
    return billing_router._status_payload(db, _fake_request(config), request_context, now=NOW)


def _project(db, workspace, config, status):
    apply_subscription(
        db, workspace_id=workspace.id,
        remote=_remote(status=status, workspace_public_id=workspace.public_id), config=config, now=NOW,
    )
    db.commit()


def test_past_due_flag_is_false_without_a_subscription(db_session, request_context, config):
    payload = _status(db_session, request_context, config)
    assert payload["past_due"] is False


def test_past_due_flag_follows_the_live_subscription(db_session, request_context, config, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    workspace = request_context.workspace
    _add_customer(db_session, workspace)
    for status, expected in (("active", False), ("past_due", True), ("active", False)):
        _project(db_session, workspace, config, status)
        payload = _status(db_session, request_context, config)
        assert payload["past_due"] is expected
        assert isinstance(payload["past_due"], bool)


def test_past_due_flag_is_false_once_the_subscription_ended(db_session, request_context, config, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    workspace = request_context.workspace
    _add_customer(db_session, workspace)
    _project(db_session, workspace, config, "past_due")
    _project(db_session, workspace, config, "canceled")

    assert _status(db_session, request_context, config)["past_due"] is False


def test_paused_subscription_is_free_and_not_past_due(db_session, request_context, config, monkeypatch):
    monkeypatch.setenv("PORTFYL_BILLING_ENABLED", "1")
    workspace = request_context.workspace
    _add_customer(db_session, workspace)
    _project(db_session, workspace, config, "paused")

    payload = _status(db_session, request_context, config)
    assert payload["plan"] == "free"
    assert payload["past_due"] is False
