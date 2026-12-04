import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
POLICIES = json.loads((ROOT / "deploy" / "monitoring-policies.json").read_text(encoding="utf-8"))
BILLING_SOURCES = [ROOT / "backend" / "routers" / "billing.py", ROOT / "backend" / "billing_sync.py"]


def _policy(name):
    (policy,) = [p for p in POLICIES if p["displayName"] == name]
    return policy


def test_every_policy_notifies_and_documents():
    for policy in POLICIES:
        assert policy["notificationChannels"] == ["__NOTIFICATION_CHANNEL__"]
        assert policy["documentation"]["content"].strip()


def test_quarantine_alert_covers_every_billing_error_log_key():
    keys = set()
    for source in BILLING_SOURCES:
        keys |= set(re.findall(r'\.error\(\s*"([a-z_]+)', source.read_text(encoding="utf-8")))
    assert keys >= {"stripe_webhook_quarantined", "billing_reconcile_quarantined"}
    log_filter = _policy("Portfyl billing sync quarantined")["conditions"][0]["conditionMatchedLog"]["filter"]
    for key in keys:
        assert key in log_filter


def test_webhook_alert_watches_the_webhook_path_for_4xx_and_5xx():
    log_filter = _policy("Stripe webhook rejected")["conditions"][0]["conditionMatchedLog"]["filter"]
    assert 'httpRequest.requestUrl:"/api/billing/webhook"' in log_filter
    assert "httpRequest.status>=400" in log_filter
