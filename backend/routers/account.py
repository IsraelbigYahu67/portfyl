"""Workspace data portability and verified deletion endpoints."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from account_deletion import (
    cancel_workspace_deletion,
    delete_workspace_now,
    deletion_status_payload,
    get_workspace_deletion,
    send_account_deleted_notice,
)
import referral_credit
from audit import record_audit_event
from auth import clear_session_cookie
import rate_limit
from billing_sync import make_stripe_client
from database import get_db, release_connection
from edition import Edition
from models import ErasureRecord
from rate_limit import RateLimitRule
from firebase_identity import FirebaseIdentityVerifier, IdentityVerificationError
from routers.auth import get_identity_verifier
from routers.auth_email import Mailer, get_mailer
from stripe_erasure import delete_stripe_customer
from tenancy import (
    RequestContext,
    RequestContextError,
    get_request_context,
    require_csrf,
)
from workspace_export import EXPORT_SCHEMA_VERSION, build_workspace_export
from workspace_export_csv import build_csv_archive


logger = logging.getLogger("portfyl.account")

router = APIRouter(prefix="/account", tags=["account"])

# Building the export reads the whole workspace, so a loop of requests is real
# load. Ten an hour is far more than anyone needs to take their data and still
# stops scripted repeats. A code default, deliberately not in rate_limit's
# mandatory env table: the cloud image must not need a new variable for this.
# Per workspace (not per user or IP), so members share one allowance.
EXPORT_RATE_LIMIT = RateLimitRule(name="account_export", limit=10, window_seconds=3600)


class DeletionRequestPayload(BaseModel):
    reauth_id_token: str = Field(min_length=1)
    confirmation: str = Field(min_length=1)
    # The app language, for the confirmation e-mail. Accepts anything: a
    # garbage value gives English, never a 422.
    lang: Any = None
    # The owner's explicit consent to end a paid subscription immediately:
    # within 14 days of the order it is a withdrawal (full refund), later the
    # rest of the paid period is lost. Without it a renewing subscription
    # still answers 409 active_subscription (also a paid cancel_at_period_end
    # or past_due one while the withdrawal window is open).
    cancel_subscription: bool = False
    # What the dialog promised: a refund (true) or none. When true and the
    # server finds that no refund would happen any more, it answers 409
    # ``withdrawal_window_changed`` before touching Stripe or the data, so the
    # UI can reload and show the truth. Absent/false: behaviour unchanged.
    refund_expected: bool = False


def get_stripe_client_factory(request: Request) -> Callable[[], Any]:
    """A lazy Stripe client builder: only called when a subscription must be
    cancelled or the Stripe customer deleted after an erasure, so a workspace
    without either never needs Stripe configured."""
    config = request.app.state.billing_config

    def factory():
        return make_stripe_client(config)  # raises when billing is not enabled

    return factory


def export_rate_limit(
    request: Request,
    context: RequestContext = Depends(get_request_context),
) -> None:
    """At most EXPORT_RATE_LIMIT exports per workspace and window, JSON and CSV
    sharing one budget. A dependency, so a refused call is answered (429) before
    the payload is built and before the audit row is written. Like every limiter
    rule it only runs in the cloud edition and uses the shared fixed-window
    buckets (no table of its own)."""
    if request.app.state.portfyl_edition is Edition.CLOUD:
        rate_limit.consume_rate_limit(
            rule=EXPORT_RATE_LIMIT,
            identity=f"account_export:{context.workspace.public_id}",
        )


@router.get(
    "/export",
    response_class=Response,
    dependencies=[Depends(export_rate_limit)],
)
def export_workspace_data(
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
    format: Annotated[str, Query()] = "json",
) -> Response:
    """The workspace as one JSON file (complete, versioned) or, with
    `?format=csv`, a ZIP of CSV files for spreadsheets."""
    if format not in ("json", "csv"):
        raise HTTPException(status_code=422, detail="format must be json or csv")
    exported_at = datetime.now(timezone.utc)
    payload = build_workspace_export(db, context, exported_at=exported_at)
    # Recorded after the payload is built so the file never holds its own row.
    record_audit_event(
        db,
        actor_user_id=context.user.id,
        workspace_id=context.workspace.id,
        action="account.data.exported",
        target_type="workspace",
        target_id=str(context.workspace.public_id),
        metadata={"schema_version": EXPORT_SCHEMA_VERSION, "format": format},
    )
    db.commit()
    stem = f"portfyl-workspace-{context.workspace.public_id}-{exported_at:%Y%m%d}"
    if format == "csv":
        return Response(
            content=build_csv_archive(payload),
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{stem}.zip"'},
        )
    return Response(
        content=json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{stem}.json"'},
    )


@router.get("/deletion")
def get_deletion_status(
    db: Session = Depends(get_db),
    context: RequestContext = Depends(get_request_context),
) -> dict:
    return deletion_status_payload(
        get_workspace_deletion(db, context.workspace.id)
    )


def _delete_stripe_customer_after_commit(
    db: Session,
    erasure_record_id: UUID | None,
    stripe_client_factory: Callable[[], Any] | None,
) -> None:
    """First attempt to delete the Stripe customer, after the erasure committed.

    Best effort and silent: whatever goes wrong (billing off, Stripe down) the
    erasure record stays pending and the daily cleanup job retries it, and the
    deletion response never changes.
    """
    if erasure_record_id is None or stripe_client_factory is None:
        return
    client = None
    try:
        record = db.get(ErasureRecord, erasure_record_id)
        if record is None or not record.stripe_customer_id:
            return
        # The connection goes back to the pool before the outbound call.
        release_connection(db)
        client = stripe_client_factory()
        delete_stripe_customer(
            db, record, client, now=datetime.now(timezone.utc)
        )
        db.commit()
    except Exception as exc:  # noqa: BLE001 - never fail a committed deletion
        db.rollback()
        # The exception class only: its message can contain the customer id.
        logger.warning(
            "Stripe customer deletion deferred for erasure record %s (%s)",
            erasure_record_id,
            type(exc).__name__,
        )
    finally:
        close = getattr(client, "close", None)
        if callable(close):
            try:
                close()
            except Exception:  # noqa: BLE001
                pass


@router.post("/deletion")
def delete_workspace(
    payload: DeletionRequestPayload,
    response: Response,
    db: Session = Depends(get_db),
    context: RequestContext = Depends(require_csrf),
    verifier: FirebaseIdentityVerifier = Depends(get_identity_verifier),
    mailer: Mailer | None = Depends(get_mailer),
    stripe_client_factory: Callable[[], Any] | None = Depends(get_stripe_client_factory),
) -> dict:
    """Erase the caller's workspace now. No grace period, no undo.

    When it was the user's last workspace the account goes with it (and its
    Firebase identity), so the session cookie is cleared as well.
    """
    try:
        identity = verifier.verify_id_token(payload.reauth_id_token)
    except IdentityVerificationError as exc:
        raise RequestContextError(
            401,
            "recent_reauthentication_required",
        ) from exc
    try:
        result = delete_workspace_now(
            db,
            context,
            identity=identity,
            confirmation=payload.confirmation,
            identity_admin=verifier,
            lang=payload.lang,
            cancel_subscription=payload.cancel_subscription,
            refund_expected=payload.refund_expected,
            stripe_client_factory=stripe_client_factory,
        )
        db.commit()
    except RequestContextError:
        raise
    except Exception as exc:
        # Most likely the identity provider refused the delete. Nothing was
        # committed, so the data is intact and the user can simply retry.
        db.rollback()
        logger.exception("Immediate workspace deletion failed; rolled back")
        raise RequestContextError(503, "account_deletion_unavailable") from exc
    if result.account_deleted:
        clear_session_cookie(response)
    if result.farewell is not None:
        # After the commit, best effort, and the connection goes back to the
        # pool before the outbound call.
        release_connection(db)
        send_account_deleted_notice(
            to=result.farewell[0], lang=result.farewell[1], mailer=mailer
        )
    if result.refund.refunded:
        # A refunded deletion may have cancelled a referral reward: finish the
        # referrer's side (best effort, never raises).
        referral_credit.settle_after_commit(db, client_factory=stripe_client_factory)
    _delete_stripe_customer_after_commit(db, result.erasure_record_id, stripe_client_factory)
    refund = result.refund
    return {
        "deleted": True,
        "account_deleted": result.account_deleted,
        # Withdrawal inside the first 14 days: everything paid was refunded.
        "refunded": refund.refunded,
        "refunded_amount_cents": refund.amount_cents if refund.refunded else None,
        "currency": refund.currency if refund.refunded else None,
    }


@router.delete("/deletion", status_code=204)
def cancel_deletion(
    db: Session = Depends(get_db),
    context: RequestContext = Depends(require_csrf),
) -> Response:
    cancel_workspace_deletion(db, context)
    db.commit()
    return Response(status_code=204)
