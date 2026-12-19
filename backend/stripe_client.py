"""Minimal Stripe REST boundary for cloud billing.

Plain httpx instead of the stripe SDK: Portfyl needs six calls and webhook
signature verification, and Managed Payments needs an explicitly pinned API
version. Tests replace the client object and never reach Stripe.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from typing import Any, Mapping, Protocol
from urllib.parse import urlencode

import httpx

import provider_health


STRIPE_API_BASE = "https://api.stripe.com/v1"
WEBHOOK_TOLERANCE_SECONDS = 300


class StripeError(Exception):
    """A Stripe request failed. `transient` errors are worth retrying."""

    def __init__(self, message: str, *, status: int | None = None, code: str | None = None, transient: bool = False):
        super().__init__(message)
        self.status = status
        self.code = code
        self.transient = transient


class InvalidWebhookSignature(Exception):
    pass


def _flatten(params: Mapping[str, Any], prefix: str = "") -> list[tuple[str, str]]:
    """Encode nested params the way Stripe's form API expects
    (`line_items[0][price]=...`, `metadata[key]=...`)."""
    pairs: list[tuple[str, str]] = []
    for key, value in params.items():
        name = f"{prefix}[{key}]" if prefix else str(key)
        if value is None:
            continue
        if isinstance(value, Mapping):
            pairs.extend(_flatten(value, name))
        elif isinstance(value, (list, tuple)):
            for index, item in enumerate(value):
                item_name = f"{name}[{index}]"
                if isinstance(item, Mapping):
                    pairs.extend(_flatten(item, item_name))
                else:
                    pairs.append((item_name, _scalar(item)))
        else:
            pairs.append((name, _scalar(value)))
    return pairs


def _normalise_discounts(raw: Any) -> list[dict]:
    """``[{"id": discount id, "coupon": coupon id or None}]`` from a Stripe
    ``discounts`` list (expanded objects; bare ids carry no coupon)."""
    found: list[dict] = []
    for entry in raw or []:
        if not isinstance(entry, Mapping):
            if entry:
                found.append({"id": str(entry), "coupon": None})
            continue
        coupon = entry.get("coupon")
        if coupon is None:
            source = entry.get("source") or {}
            coupon = source.get("coupon") if isinstance(source, Mapping) else None
        coupon = coupon.get("id") if isinstance(coupon, Mapping) else coupon
        if entry.get("id"):
            found.append({"id": entry["id"], "coupon": coupon})
    return found


def _scalar(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


class StripeClientProtocol(Protocol):
    # ``close()`` is optional: callers that own a client close it when it has one.
    def create_customer(self, *, email: str, workspace_public_id: str, idempotency_key: str) -> dict: ...
    def create_checkout_session(self, params: Mapping[str, Any], *, idempotency_key: str) -> dict: ...
    def retrieve_checkout_session(self, session_id: str) -> dict: ...
    def retrieve_subscription(self, subscription_id: str) -> dict: ...
    def list_subscriptions(self, customer_id: str) -> list[dict]: ...
    def create_portal_session(self, *, customer_id: str, return_url: str) -> dict: ...
    def create_schedule_from_subscription(self, subscription_id: str, *, idempotency_key: str) -> dict: ...
    def retrieve_schedule(self, schedule_id: str) -> dict: ...
    def update_schedule(self, schedule_id: str, params: Mapping[str, Any]) -> dict: ...
    def release_schedule(self, schedule_id: str) -> dict: ...
    def cancel_subscription(self, subscription_id: str) -> dict: ...
    def delete_customer(self, customer_id: str) -> dict: ...
    def update_subscription(
        self, subscription_id: str, params: Mapping[str, Any], *, idempotency_key: str | None = None
    ) -> dict: ...
    # The referral credit (backend/referrals.py): normalised discount objects
    # ``{"id", "coupon"}`` and invoice summaries ``{"id", "created", "discount_ids"}``.
    def list_subscription_discounts(self, subscription_id: str) -> list[dict]: ...
    def set_subscription_discounts(
        self, subscription_id: str, *, keep_discount_ids: list[str], add_coupon_id: str | None,
        idempotency_key: str,
    ) -> list[dict]: ...
    def list_subscription_invoices(self, subscription_id: str, *, limit: int = 12) -> list[dict]: ...
    def list_paid_payments(self, subscription_id: str) -> list[dict]: ...
    def list_refunds(
        self, *, payment_intent: str | None = None, charge: str | None = None
    ) -> list[dict]: ...
    def create_refund(
        self, *, payment_intent: str | None = None, charge: str | None = None, idempotency_key: str
    ) -> dict: ...


class StripeClient:
    def __init__(self, secret_key: str, *, api_version: str, timeout: float = 15.0):
        self._client = httpx.Client(
            base_url=STRIPE_API_BASE,
            auth=(secret_key, ""),
            headers={"Stripe-Version": api_version},
            timeout=timeout,
        )

    def close(self) -> None:
        self._client.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> dict:
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else {}
        encoded = _flatten(params or {})
        try:
            if method == "GET":
                response = self._client.get(path, params=encoded, headers=headers)
            else:
                # httpx only form-encodes a dict, which cannot repeat or nest
                # keys the way Stripe's `a[0][b]` parameters need.
                response = self._client.request(
                    method,
                    path,
                    content=urlencode(encoded).encode(),
                    headers={**headers, "Content-Type": "application/x-www-form-urlencoded"},
                )
        except httpx.HTTPError as exc:
            provider_health.record_failure("stripe")
            raise StripeError(f"Stripe request failed: {type(exc).__name__}", transient=True) from exc
        # An answer means Stripe is reachable; only 429/5xx count as an outage
        # (a 4xx is a refusal of this one request).
        if response.status_code == 429 or response.status_code >= 500:
            provider_health.record_failure("stripe")
        else:
            provider_health.record_success("stripe")
        try:
            body = response.json()
        except ValueError:
            body = {}
        if response.status_code >= 400:
            error = body.get("error", {}) if isinstance(body, dict) else {}
            raise StripeError(
                error.get("message") or f"Stripe returned HTTP {response.status_code}",
                status=response.status_code,
                code=error.get("code") or error.get("type"),
                transient=response.status_code == 429 or response.status_code >= 500,
            )
        return body

    def create_customer(self, *, email: str, workspace_public_id: str, idempotency_key: str) -> dict:
        return self._request(
            "POST",
            "/customers",
            params={"email": email, "metadata": {"portfyl_workspace_id": workspace_public_id}},
            idempotency_key=idempotency_key,
        )

    def create_checkout_session(self, params: Mapping[str, Any], *, idempotency_key: str) -> dict:
        return self._request("POST", "/checkout/sessions", params=params, idempotency_key=idempotency_key)

    def retrieve_checkout_session(self, session_id: str) -> dict:
        return self._request("GET", f"/checkout/sessions/{session_id}")

    def retrieve_subscription(self, subscription_id: str) -> dict:
        return self._request("GET", f"/subscriptions/{subscription_id}")

    def list_subscriptions(self, customer_id: str) -> list[dict]:
        body = self._request(
            "GET",
            "/subscriptions",
            params={"customer": customer_id, "status": "all", "limit": 20},
        )
        return list(body.get("data") or [])

    def create_portal_session(self, *, customer_id: str, return_url: str) -> dict:
        return self._request(
            "POST",
            "/billing_portal/sessions",
            params={"customer": customer_id, "return_url": return_url},
        )

    def create_schedule_from_subscription(self, subscription_id: str, *, idempotency_key: str) -> dict:
        return self._request(
            "POST",
            "/subscription_schedules",
            params={"from_subscription": subscription_id},
            idempotency_key=idempotency_key,
        )

    def retrieve_schedule(self, schedule_id: str) -> dict:
        return self._request("GET", f"/subscription_schedules/{schedule_id}")

    def update_schedule(self, schedule_id: str, params: Mapping[str, Any]) -> dict:
        return self._request("POST", f"/subscription_schedules/{schedule_id}", params=params)

    def release_schedule(self, schedule_id: str) -> dict:
        return self._request("POST", f"/subscription_schedules/{schedule_id}/release")

    def cancel_subscription(self, subscription_id: str) -> dict:
        """End a subscription now, with no proration credit and no final invoice.

        Stripe reads the parameters of a DELETE from the form body as well as
        the query string, so the shared form-encoded `_request` path works.
        """
        return self._request(
            "DELETE",
            f"/subscriptions/{subscription_id}",
            params={"prorate": False, "invoice_now": False},
        )

    def delete_customer(self, customer_id: str) -> dict:
        """Permanently delete a customer (and cancel its subscriptions) so
        Stripe no longer holds the e-mail address. A customer that does not
        exist answers 404 `resource_missing`."""
        return self._request("DELETE", f"/customers/{customer_id}")

    def update_subscription(
        self, subscription_id: str, params: Mapping[str, Any], *, idempotency_key: str | None = None
    ) -> dict:
        """Change a subscription in place (Portfyl uses it to set or clear
        ``cancel_at_period_end`` together with ``cancellation_details``)."""
        return self._request(
            "POST", f"/subscriptions/{subscription_id}", params=params, idempotency_key=idempotency_key
        )

    def list_subscription_discounts(self, subscription_id: str) -> list[dict]:
        """The discounts on a subscription as ``{"id": "di_...", "coupon":
        "<coupon id>"}`` (the discount objects are expanded; both the older
        ``coupon`` object and the newer ``source.coupon`` shape are read)."""
        body = self._request(
            "GET", f"/subscriptions/{subscription_id}", params={"expand": ["discounts"]}
        )
        return _normalise_discounts(body.get("discounts"))

    def set_subscription_discounts(
        self,
        subscription_id: str,
        *,
        keep_discount_ids: list[str],
        add_coupon_id: str | None,
        idempotency_key: str,
    ) -> list[dict]:
        """Replace the subscription's discounts with exactly the existing ones
        in ``keep_discount_ids`` plus, optionally, one new coupon. Discounts not
        listed are removed, so callers pass every discount they want to keep.
        An empty result is sent as ``discounts=""``, Stripe's "clear them all"."""
        entries: list[dict] = [{"discount": discount_id} for discount_id in keep_discount_ids]
        if add_coupon_id:
            entries.append({"coupon": add_coupon_id})
        body = self._request(
            "POST",
            f"/subscriptions/{subscription_id}",
            params={"discounts": entries if entries else "", "expand": ["discounts"]},
            idempotency_key=idempotency_key,
        )
        return _normalise_discounts(body.get("discounts"))

    def list_subscription_invoices(self, subscription_id: str, *, limit: int = 12) -> list[dict]:
        """Newest invoices of a subscription: ``{"id", "created", "discount_ids"}``
        where ``discount_ids`` are the discounts that took money off the
        invoice (the evidence that a once-coupon was consumed)."""
        body = self._request(
            "GET", "/invoices", params={"subscription": subscription_id, "limit": limit}
        )
        found: list[dict] = []
        for invoice in body.get("data") or []:
            ids: list[str] = []
            for entry in invoice.get("total_discount_amounts") or []:
                if int(entry.get("amount") or 0) > 0:
                    ref = entry.get("discount")
                    ref = ref.get("id") if isinstance(ref, dict) else ref
                    if ref:
                        ids.append(ref)
            if not ids and not invoice.get("total_discount_amounts"):
                for entry in invoice.get("discounts") or []:
                    ref = entry.get("id") if isinstance(entry, dict) else entry
                    if ref:
                        ids.append(ref)
            found.append({
                "id": invoice.get("id"),
                "created": int(invoice.get("created") or 0),
                "discount_ids": ids,
            })
        return found

    def list_paid_payments(self, subscription_id: str) -> list[dict]:
        """Every successful payment of a subscription's paid invoices, as
        ``{"kind": "payment_intent"|"charge", "id", "amount_cents", "currency",
        "invoice"}`` (zero-amount payments left out).

        Since API version 2025-03-31 an Invoice no longer carries
        ``payment_intent``/``charge``; the money lives in InvoicePayments
        (``GET /v1/invoice_payments?invoice=``, ``payment.type`` is
        ``payment_intent`` or ``charge``). Portfyl pins an ``.endive`` version
        where that is the only shape, but a legacy ``payment_intent``/``charge``
        on the invoice is honoured when no InvoicePayment is returned, so an
        override of ``STRIPE_API_VERSION`` to an older version still works.
        One page of 100 is plenty: the withdrawal window holds one or two
        invoices.
        """
        invoices = self._request(
            "GET", "/invoices",
            params={"subscription": subscription_id, "status": "paid", "limit": 100},
        ).get("data") or []
        found: dict[str, dict] = {}
        for invoice in invoices:
            invoice_id = invoice.get("id")
            if not invoice_id:
                continue
            payments = self._request(
                "GET", "/invoice_payments",
                params={"invoice": invoice_id, "status": "paid", "limit": 100},
            ).get("data") or []
            entries = []
            for item in payments:
                payment = item.get("payment") or {}
                kind = payment.get("type")
                ref = payment.get(kind) if kind in ("payment_intent", "charge") else None
                ref = ref.get("id") if isinstance(ref, dict) else ref
                if ref:
                    entries.append((kind, ref, item.get("amount_paid"), item.get("currency")))
            if not entries:  # legacy invoice shape
                for kind in ("payment_intent", "charge"):
                    ref = invoice.get(kind)
                    ref = ref.get("id") if isinstance(ref, dict) else ref
                    if ref:
                        entries.append((kind, ref, invoice.get("amount_paid"), invoice.get("currency")))
                        break
            for kind, ref, amount, currency in entries:
                if not amount or int(amount) <= 0:
                    continue
                found.setdefault(ref, {
                    "kind": kind,
                    "id": ref,
                    "amount_cents": int(amount),
                    "currency": currency or invoice.get("currency"),
                    "invoice": invoice_id,
                })
        return list(found.values())

    def list_refunds(
        self, *, payment_intent: str | None = None, charge: str | None = None
    ) -> list[dict]:
        """Refunds already created for one payment (any status), so a retried
        withdrawal refunds only what is still missing instead of refunding twice."""
        if bool(payment_intent) == bool(charge):
            raise ValueError("exactly one of payment_intent or charge")
        body = self._request(
            "GET",
            "/refunds",
            params={"payment_intent": payment_intent, "charge": charge, "limit": 100},
        )
        return list(body.get("data") or [])

    def create_refund(
        self, *, payment_intent: str | None = None, charge: str | None = None, idempotency_key: str
    ) -> dict:
        """Refund the whole remaining amount of one payment (no ``amount``).
        Under Managed Payments the refund includes the sales tax."""
        if bool(payment_intent) == bool(charge):
            raise ValueError("exactly one of payment_intent or charge")
        return self._request(
            "POST",
            "/refunds",
            params={
                "payment_intent": payment_intent,
                "charge": charge,
                "reason": "requested_by_customer",
            },
            idempotency_key=idempotency_key,
        )


def verify_webhook(
    payload: bytes,
    signature_header: str | None,
    secret: str,
    *,
    tolerance: int = WEBHOOK_TOLERANCE_SECONDS,
    now: float | None = None,
) -> dict:
    """Verify a `Stripe-Signature` header and return the decoded event.

    Stripe signs `"{timestamp}.{raw body}"` with HMAC-SHA256 and may send
    several `v1` signatures while a signing secret is being rolled.
    """
    if not signature_header:
        raise InvalidWebhookSignature("missing signature header")
    timestamp: int | None = None
    signatures: list[str] = []
    for part in signature_header.split(","):
        key, _, value = part.strip().partition("=")
        if key == "t":
            try:
                timestamp = int(value)
            except ValueError as exc:
                raise InvalidWebhookSignature("malformed timestamp") from exc
        elif key == "v1" and value:
            signatures.append(value)
    if timestamp is None or not signatures:
        raise InvalidWebhookSignature("malformed signature header")
    current = time.time() if now is None else now
    if abs(current - timestamp) > tolerance:
        raise InvalidWebhookSignature("timestamp outside tolerance")
    expected = hmac.new(
        secret.encode(),
        f"{timestamp}.".encode() + payload,
        hashlib.sha256,
    ).hexdigest()
    if not any(hmac.compare_digest(expected, candidate) for candidate in signatures):
        raise InvalidWebhookSignature("signature mismatch")
    try:
        event = json.loads(payload)
    except ValueError as exc:
        raise InvalidWebhookSignature("payload is not JSON") from exc
    if not isinstance(event, dict):
        raise InvalidWebhookSignature("payload is not an event object")
    return event
