"""Immediate, verified workspace deletion (and the legacy deferred cleanup)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from account_deletion import (
    cancel_workspace_deletion,
    delete_workspace_now,
    deletion_status_payload,
    get_workspace_deletion,
    purge_due_workspace_deletions,
)
from billing_config import WITHDRAWAL_BUTTON_BUFFER
from firebase_identity import VerifiedIdentity
from models import (
    BetaInvite,
    BillingCustomer,
    EmailPreference,
    ErasureRecord,
    FeedbackMessage,
    LifecycleEmailLog,
    Membership,
    Subscription,
    User,
    Workspace,
    WorkspaceSetting,
)
from routers.account import (
    DeletionRequestPayload,
    cancel_deletion,
    delete_workspace,
    get_deletion_status,
)
from routers.settings import router as settings_router
from stripe_client import StripeError
from tenancy import RequestContextError


NOW = datetime(2026, 9, 7, 12, 0, tzinfo=timezone.utc)


def _identity(context, *, authenticated_at=NOW - timedelta(minutes=1), **overrides):
    values = {
        "uid": context.user.firebase_uid,
        "email": context.user.email,
        "email_verified": True,
        "display_name": None,
        "authenticated_at": authenticated_at,
    }
    values.update(overrides)
    return VerifiedIdentity(**values)


class RecordingIdentityAdmin:
    def __init__(self, error=None):
        self.deleted_uids = []
        self.error = error

    def delete_user(self, uid):
        if self.error:
            raise self.error
        self.deleted_uids.append(uid)


def _delete_now(db, context, *, admin=None, confirmation=None, **identity_overrides):
    return delete_workspace_now(
        db,
        context,
        identity=_identity(context, **identity_overrides),
        confirmation=context.workspace.name if confirmation is None else confirmation,
        identity_admin=admin or RecordingIdentityAdmin(),
        now=NOW,
    )


class RecordingStripe:
    def __init__(self, error=None, *, remote_status="canceled", retrieve_error=None):
        self.cancelled = []
        self.error = error
        self.remote_status = remote_status
        self.retrieve_error = retrieve_error
        self.retrieved = []
        self.closed = 0

    def retrieve_subscription(self, subscription_id):
        self.retrieved.append(subscription_id)
        if self.retrieve_error:
            raise self.retrieve_error
        return {"id": subscription_id, "status": self.remote_status}

    def close(self):
        self.closed += 1

    def cancel_subscription(self, subscription_id):
        self.cancelled.append(subscription_id)
        if self.error:
            raise self.error
        return {"id": subscription_id, "status": "canceled"}


def _add_subscription(db, context, **values):
    row = Subscription(
        workspace_id=context.workspace.id,
        stripe_subscription_id=values.pop("stripe_subscription_id", "sub_live"),
        stripe_customer_id="cus_1",
        stripe_price_id="price_pro",
        plan="pro",
        status=values.pop("status", "active"),
        current_period_end=NOW + timedelta(days=10),
        # Default: ordered 30 days ago, i.e. after the 14-day withdrawal window.
        created_at=values.pop("created_at", NOW - timedelta(days=30)),
        **values,
    )
    db.add(row)
    db.commit()
    return row


def _delete_with_stripe(
    db, context, stripe, *, cancel, factory_calls=None, admin=None, now=NOW,
    refund_expected=False,
):
    def factory():
        if factory_calls is not None:
            factory_calls.append(1)
        if stripe is None:
            raise RuntimeError("billing is not enabled")
        return stripe

    return delete_workspace_now(
        db,
        context,
        identity=_identity(context, authenticated_at=now - timedelta(minutes=1)),
        confirmation=context.workspace.name,
        identity_admin=admin or RecordingIdentityAdmin(),
        now=now,
        cancel_subscription=cancel,
        refund_expected=refund_expected,
        stripe_client_factory=factory,
    )


def test_renewing_subscription_without_consent_is_refused_and_stripe_untouched(
    db_session, request_context,
):
    _add_subscription(db_session, request_context)
    stripe = RecordingStripe()
    calls = []

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, stripe, cancel=False, factory_calls=calls)

    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "active_subscription"
    assert stripe.cancelled == []
    assert calls == []
    assert db_session.get(Workspace, request_context.workspace.id) is not None


def test_consent_cancels_the_subscription_once_then_erases(db_session, request_context):
    _add_subscription(db_session, request_context, stripe_subscription_id="sub_abc")
    workspace_id = request_context.workspace.id
    stripe = RecordingStripe()

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    db_session.commit()

    assert stripe.cancelled == ["sub_abc"]
    assert result.account_deleted is True
    assert db_session.get(Workspace, workspace_id) is None


def test_trialing_subscription_is_cancelled_too(db_session, request_context):
    _add_subscription(db_session, request_context, status="trialing")
    stripe = RecordingStripe()

    _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert stripe.cancelled == ["sub_live"]


def test_stripe_failure_aborts_with_503_and_keeps_the_workspace(db_session, request_context):
    _add_subscription(db_session, request_context)
    stripe = RecordingStripe(error=StripeError("boom", status=500, transient=True))

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert exc_info.value.status_code == 503
    assert exc_info.value.code == "subscription_cancel_failed"
    assert stripe.cancelled == ["sub_live"]
    assert db_session.get(Workspace, request_context.workspace.id) is not None
    assert db_session.get(User, request_context.user.id) is not None


def test_billing_off_with_a_renewing_row_aborts_with_503(db_session, request_context):
    _add_subscription(db_session, request_context)

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, None, cancel=True)

    assert exc_info.value.status_code == 503
    assert exc_info.value.code == "subscription_cancel_failed"
    assert db_session.get(Workspace, request_context.workspace.id) is not None


def test_missing_stripe_client_factory_aborts_with_503(db_session, request_context):
    _add_subscription(db_session, request_context)

    with pytest.raises(RequestContextError) as exc_info:
        delete_workspace_now(
            db_session,
            request_context,
            identity=_identity(request_context),
            confirmation=request_context.workspace.name,
            identity_admin=RecordingIdentityAdmin(),
            now=NOW,
            cancel_subscription=True,
        )

    assert exc_info.value.code == "subscription_cancel_failed"
    assert db_session.get(Workspace, request_context.workspace.id) is not None


@pytest.mark.parametrize(
    "error",
    [
        StripeError("No such subscription", status=404, code="resource_missing"),
        StripeError("gone", code="resource_missing"),
    ],
)
def test_subscription_already_cancelled_in_stripe_counts_as_success(
    db_session, request_context, error,
):
    _add_subscription(db_session, request_context)
    workspace_id = request_context.workspace.id
    stripe = RecordingStripe(error=error)

    _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    db_session.commit()

    assert stripe.cancelled == ["sub_live"]
    assert db_session.get(Workspace, workspace_id) is None


def test_no_subscription_never_touches_stripe_even_with_consent(db_session, request_context):
    stripe = RecordingStripe()
    calls = []

    _delete_with_stripe(db_session, request_context, stripe, cancel=True, factory_calls=calls)

    assert stripe.cancelled == []
    assert calls == []


def test_subscription_already_ending_proceeds_without_stripe(db_session, request_context):
    _add_subscription(db_session, request_context, cancel_at_period_end=True)
    workspace_id = request_context.workspace.id
    stripe = RecordingStripe()
    calls = []

    _delete_with_stripe(db_session, request_context, stripe, cancel=False, factory_calls=calls)
    db_session.commit()

    assert stripe.cancelled == []
    assert calls == []
    assert db_session.get(Workspace, workspace_id) is None


def test_consent_does_not_bypass_the_other_guards(db_session, request_context):
    _add_subscription(db_session, request_context)
    stripe = RecordingStripe()

    with pytest.raises(RequestContextError) as exc_info:
        delete_workspace_now(
            db_session,
            request_context,
            identity=_identity(request_context),
            confirmation="wrong workspace",
            identity_admin=RecordingIdentityAdmin(),
            now=NOW,
            cancel_subscription=True,
            stripe_client_factory=lambda: stripe,
        )

    assert exc_info.value.code == "workspace_confirmation_mismatch"
    assert stripe.cancelled == []


def test_endpoint_passes_consent_and_maps_stripe_failure_to_503(db_session, request_context):
    from fastapi import Response

    _add_subscription(db_session, request_context)
    identity = _identity(request_context, authenticated_at=datetime.now(timezone.utc))
    stripe = RecordingStripe(error=StripeError("down", status=503, transient=True))

    class Verifier:
        def verify_id_token(self, token):
            return identity

        def delete_user(self, uid):
            raise AssertionError("must not be reached")

    def call(cancel_subscription):
        return delete_workspace(
            DeletionRequestPayload(
                reauth_id_token="t",
                confirmation=request_context.workspace.name,
                cancel_subscription=cancel_subscription,
            ),
            Response(),
            db_session,
            request_context,
            Verifier(),
            None,
            lambda: stripe,
        )

    with pytest.raises(RequestContextError) as without:
        call(False)
    assert without.value.code == "active_subscription"
    assert stripe.cancelled == []

    with pytest.raises(RequestContextError) as with_consent:
        call(True)
    assert with_consent.value.status_code == 503
    assert with_consent.value.code == "subscription_cancel_failed"
    assert stripe.cancelled == ["sub_live"]
    assert db_session.get(Workspace, request_context.workspace.id) is not None


def test_payload_defaults_to_no_consent():
    payload = DeletionRequestPayload(reauth_id_token="t", confirmation="c")
    assert payload.cancel_subscription is False


def test_verified_owner_deletes_workspace_and_account_at_once(db_session, request_context):
    workspace_id = request_context.workspace.id
    user_id = request_context.user.id
    firebase_uid = request_context.user.firebase_uid
    admin = RecordingIdentityAdmin()

    result = _delete_now(db_session, request_context, admin=admin)
    db_session.commit()

    assert result.account_deleted is True
    assert result.farewell == (request_context.user.email, "en")
    assert db_session.get(Workspace, workspace_id) is None
    assert db_session.get(User, user_id) is None
    assert admin.deleted_uids == [firebase_uid]


def test_delete_keeps_account_when_another_workspace_remains(db_session, request_context):
    deleting_id = request_context.workspace.id
    kept = Workspace(id=uuid4(), name="Kept workspace")
    db_session.add(kept)
    db_session.flush()
    db_session.add(Membership(
        user_id=request_context.user.id, workspace_id=kept.id, role="owner", status="active",
    ))
    db_session.commit()
    admin = RecordingIdentityAdmin()

    result = _delete_now(db_session, request_context, admin=admin)
    db_session.commit()

    assert result.account_deleted is False
    assert result.farewell is None
    assert db_session.get(Workspace, deleting_id) is None
    assert db_session.get(Workspace, kept.id) is not None
    assert db_session.get(User, request_context.user.id) is not None
    assert admin.deleted_uids == []


def _add_w10_rows(db, user_id, workspace_id):
    db.add_all([
        FeedbackMessage(
            workspace_id=workspace_id, user_id=user_id, category="idea",
            message="Please add a dark mode for the charts.", page_path="/dashboard",
        ),
        EmailPreference(user_id=user_id, lifecycle_emails=True),
        LifecycleEmailLog(user_id=user_id, kind="welcome", period_key="once"),
    ])
    db.commit()


def _w10_counts(db):
    return tuple(
        db.scalar(select(func.count()).select_from(model))
        for model in (FeedbackMessage, EmailPreference, LifecycleEmailLog)
    )


def test_deleting_the_last_workspace_erases_feedback_preferences_and_lifecycle_log(
    db_session, request_context,
):
    _add_w10_rows(db_session, request_context.user.id, request_context.workspace.id)
    other = User(id=uuid4(), email="other.person@example.com", firebase_uid="other-uid")
    other_ws = Workspace(id=uuid4(), name="Other workspace")
    db_session.add_all([other, other_ws])
    db_session.flush()
    _add_w10_rows(db_session, other.id, other_ws.id)
    assert _w10_counts(db_session) == (2, 2, 2)

    result = _delete_now(db_session, request_context)
    db_session.commit()

    assert result.account_deleted is True
    # Only the other person's rows are left.
    assert _w10_counts(db_session) == (1, 1, 1)
    assert db_session.scalar(select(FeedbackMessage.user_id)) == other.id
    assert db_session.scalar(select(EmailPreference.user_id)) == other.id
    assert db_session.scalar(select(LifecycleEmailLog.user_id)) == other.id


def test_deleting_one_of_two_workspaces_erases_its_feedback_but_keeps_the_user_level_rows(
    db_session, request_context,
):
    kept = Workspace(id=uuid4(), name="Kept workspace")
    db_session.add(kept)
    db_session.flush()
    db_session.add(Membership(
        user_id=request_context.user.id, workspace_id=kept.id, role="owner", status="active",
    ))
    _add_w10_rows(db_session, request_context.user.id, request_context.workspace.id)
    db_session.add(FeedbackMessage(
        workspace_id=kept.id, user_id=request_context.user.id,
        category="bug", message="Feedback written from the workspace that stays.",
    ))
    db_session.commit()
    assert _w10_counts(db_session) == (2, 1, 1)

    result = _delete_now(db_session, request_context)
    db_session.commit()

    assert result.account_deleted is False
    assert db_session.scalars(select(FeedbackMessage.workspace_id)).all() == [kept.id]
    # The account stays, so does what belongs to the account.
    assert _w10_counts(db_session)[1:] == (1, 1)


def _add_invite(db, email):
    from beta_access import normalize_email

    db.add(BetaInvite(email=normalize_email(email), status="accepted"))
    db.commit()


def test_deleting_the_last_workspace_removes_the_beta_invite(db_session, request_context):
    _add_invite(db_session, request_context.user.email)
    _add_invite(db_session, "someone.else@example.com")

    result = _delete_now(db_session, request_context)
    db_session.commit()

    assert result.account_deleted is True
    remaining = {row.email for row in db_session.scalars(select(BetaInvite)).all()}
    assert remaining == {"someone.else@example.com"}


def test_deleting_one_of_two_workspaces_keeps_the_beta_invite(db_session, request_context):
    kept = Workspace(id=uuid4(), name="Kept workspace")
    db_session.add(kept)
    db_session.flush()
    db_session.add(Membership(
        user_id=request_context.user.id, workspace_id=kept.id, role="owner", status="active",
    ))
    db_session.commit()
    _add_invite(db_session, request_context.user.email)

    result = _delete_now(db_session, request_context)
    db_session.commit()

    assert result.account_deleted is False
    assert db_session.scalars(select(BetaInvite)).one() is not None


def test_deletion_writes_erasure_record_with_user_and_stripe_customer(
    db_session, request_context,
):
    workspace_id = request_context.workspace.id
    user_id = request_context.user.id
    db_session.add(BillingCustomer(workspace_id=workspace_id, stripe_customer_id="cus_x"))
    db_session.commit()

    result = _delete_now(db_session, request_context)
    db_session.commit()

    rec = db_session.get(ErasureRecord, result.erasure_record_id)
    assert rec.workspace_id == workspace_id and rec.user_id == user_id
    assert rec.stripe_customer_id == "cus_x" and rec.stripe_customer_deleted_at is None
    assert rec.erased_at is not None


def test_deletion_record_keeps_user_id_null_when_account_stays(db_session, request_context):
    deleting_id = request_context.workspace.id
    kept = Workspace(id=uuid4(), name="Kept workspace")
    db_session.add(kept)
    db_session.flush()
    db_session.add(Membership(
        user_id=request_context.user.id, workspace_id=kept.id, role="owner", status="active",
    ))
    db_session.commit()

    result = _delete_now(db_session, request_context)
    db_session.commit()

    rec = db_session.get(ErasureRecord, result.erasure_record_id)
    assert rec.workspace_id == deleting_id
    assert rec.user_id is None and rec.stripe_customer_id is None


@pytest.mark.parametrize(
    ("identity_overrides", "confirmation", "code"),
    [
        ({"uid": "another-firebase-user"}, None, "reauthentication_identity_mismatch"),
        ({"email": "other@example.com"}, None, "reauthentication_identity_mismatch"),
        ({"email_verified": False}, None, "email_verification_required"),
        ({"authenticated_at": NOW - timedelta(minutes=6)}, None, "recent_reauthentication_required"),
        ({"authenticated_at": None}, None, "recent_reauthentication_required"),
        ({}, "wrong workspace", "workspace_confirmation_mismatch"),
    ],
)
def test_delete_rejects_unverified_or_mismatching_confirmation(
    db_session, request_context, identity_overrides, confirmation, code,
):
    admin = RecordingIdentityAdmin()

    with pytest.raises(RequestContextError) as exc_info:
        _delete_now(
            db_session, request_context, admin=admin,
            confirmation=confirmation, **identity_overrides,
        )

    assert exc_info.value.code == code
    assert db_session.get(Workspace, request_context.workspace.id) is not None
    assert admin.deleted_uids == []


def test_delete_requires_owner_role(db_session, request_context):
    request_context.membership.role = "member"

    with pytest.raises(RequestContextError) as exc_info:
        _delete_now(db_session, request_context)

    assert exc_info.value.code == "workspace_owner_required"
    assert db_session.get(Workspace, request_context.workspace.id) is not None


def test_delete_refuses_workspace_with_another_active_member(db_session, request_context):
    other_user_id = uuid4()
    db_session.add(User(
        id=other_user_id, firebase_uid="firebase-other-member", email="other-member@example.com",
    ))
    db_session.add(Membership(
        user_id=other_user_id, workspace_id=request_context.workspace.id,
        role="member", status="active",
    ))
    db_session.flush()

    with pytest.raises(RequestContextError) as exc_info:
        _delete_now(db_session, request_context)

    assert exc_info.value.code == "workspace_has_other_members"
    assert db_session.get(Workspace, request_context.workspace.id) is not None


def test_failed_identity_deletion_leaves_everything_for_a_rollback(db_session, request_context):
    db_session.commit()
    with pytest.raises(RuntimeError):
        _delete_now(
            db_session, request_context,
            admin=RecordingIdentityAdmin(error=RuntimeError("firebase unavailable")),
        )
    db_session.rollback()

    assert db_session.get(Workspace, request_context.workspace.id) is not None
    assert db_session.get(User, request_context.user.id) is not None
    assert db_session.scalar(select(func.count()).select_from(ErasureRecord)) == 0


def test_cancel_removes_only_current_workspace_request_and_audits(db_session, request_context):
    _schedule(db_session, request_context)
    other_workspace = Workspace(id=uuid4(), name="Other workspace")
    db_session.add(other_workspace)
    db_session.flush()
    db_session.add(WorkspaceSetting(
        workspace_id=other_workspace.id,
        key="privacy.workspace_deletion",
        value='{"version":1,"requested_at":"2026-09-07T12:00:00+00:00",'
              '"execute_after":"2026-10-07T12:00:00+00:00",'
              '"requested_by_user_id":"bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"}',
    ))
    db_session.flush()

    assert cancel_workspace_deletion(db_session, request_context) is True
    assert cancel_workspace_deletion(db_session, request_context) is False
    assert get_workspace_deletion(db_session, request_context.workspace.id) is None
    other = db_session.scalar(select(WorkspaceSetting).where(
        WorkspaceSetting.workspace_id == other_workspace.id,
        WorkspaceSetting.key == "privacy.workspace_deletion",
    ))
    assert other is not None
    from models import AuditLog
    actions = db_session.scalars(select(AuditLog.action)).all()
    assert actions.count("account.deletion.cancelled") == 1


def test_status_payload_has_no_grace_period():
    assert deletion_status_payload(None) == {"scheduled": False}


def test_delete_endpoint_erases_now_and_clears_the_session_cookie(db_session, request_context):
    from fastapi import Response

    identity = _identity(request_context, authenticated_at=datetime.now(timezone.utc))
    admin = RecordingIdentityAdmin()
    workspace_id = request_context.workspace.id

    class Verifier:
        def verify_id_token(self, token):
            assert token == "fresh-firebase-token"
            return identity

        def delete_user(self, uid):
            admin.delete_user(uid)

    response = Response()
    body = delete_workspace(
        DeletionRequestPayload(
            reauth_id_token="fresh-firebase-token",
            confirmation=request_context.workspace.name,
        ),
        response,
        db_session,
        request_context,
        Verifier(),
        None,
    )

    assert body == {
        "deleted": True,
        "account_deleted": True,
        "refunded": False,
        "refunded_amount_cents": None,
        "currency": None,
    }
    assert db_session.get(Workspace, workspace_id) is None
    assert admin.deleted_uids == [identity.uid]
    assert "set-cookie" in response.headers  # the session cookie is expired


def test_delete_endpoint_maps_identity_provider_failure_to_503_and_keeps_data(
    db_session, request_context,
):
    from fastapi import Response

    db_session.commit()
    identity = _identity(request_context, authenticated_at=datetime.now(timezone.utc))

    class Verifier:
        def verify_id_token(self, token):
            return identity

        def delete_user(self, uid):
            raise RuntimeError("firebase unavailable")

    with pytest.raises(RequestContextError) as exc_info:
        delete_workspace(
            DeletionRequestPayload(
                reauth_id_token="t", confirmation=request_context.workspace.name,
            ),
            Response(),
            db_session,
            request_context,
            Verifier(),
            None,
        )

    assert exc_info.value.status_code == 503
    assert exc_info.value.code == "account_deletion_unavailable"
    assert db_session.get(Workspace, request_context.workspace.id) is not None
    assert db_session.get(User, request_context.user.id) is not None


def test_status_and_cancel_endpoints_still_serve_legacy_requests(db_session, request_context):
    assert get_deletion_status(db_session, request_context) == {"scheduled": False}
    _schedule(db_session, request_context)
    status = get_deletion_status(db_session, request_context)
    assert status["scheduled"] is True and status["execute_after"]
    assert "grace_days" not in status
    assert cancel_deletion(db_session, request_context).status_code == 204


def test_deletion_routes_are_mounted_below_settings():
    from fastapi import FastAPI

    app = FastAPI()
    app.include_router(settings_router, prefix="/api")
    paths = app.openapi()["paths"]
    assert set(paths["/api/settings/account/deletion"]) == {"get", "post", "delete"}


class RecordingIdentityAdmin:
    def __init__(self, error=None):
        self.deleted_uids = []
        self.error = error

    def delete_user(self, uid):
        if self.error:
            raise self.error
        self.deleted_uids.append(uid)


def _schedule(db, context):
    """A request left over from the old 30-day rule (nothing creates these any
    more); the cleanup job must still finish them."""
    state = {
        "version": 1,
        "requested_at": NOW.isoformat(),
        "execute_after": (NOW + timedelta(days=30)).isoformat(),
        "requested_by_user_id": str(context.user.id),
    }
    db.add(WorkspaceSetting(
        workspace_id=context.workspace.id,
        key="privacy.workspace_deletion",
        value=json.dumps(state),
    ))
    db.commit()
    return get_workspace_deletion(db, context.workspace.id)


def test_cleanup_never_purges_before_grace_deadline(db_session, request_context):
    _schedule(db_session, request_context)
    identity_admin = RecordingIdentityAdmin()

    summary = purge_due_workspace_deletions(
        db_session,
        identity_admin,
        now=NOW + timedelta(days=29),
    )

    assert summary == {
        "scanned": 1,
        "purged": 0,
        "not_due": 1,
        "shared": 0,
        "invalid": 0,
        "errors": 0,
    }
    assert db_session.get(Workspace, request_context.workspace.id) is not None
    assert identity_admin.deleted_uids == []


def test_cleanup_purges_due_last_workspace_and_firebase_identity(
    db_session,
    request_context,
):
    workspace_id = request_context.workspace.id
    user_id = request_context.user.id
    firebase_uid = request_context.user.firebase_uid
    _schedule(db_session, request_context)
    identity_admin = RecordingIdentityAdmin()

    summary = purge_due_workspace_deletions(
        db_session,
        identity_admin,
        now=NOW + timedelta(days=30),
    )

    assert summary["purged"] == 1
    assert db_session.get(Workspace, workspace_id) is None
    assert db_session.get(type(request_context.user), user_id) is None
    assert identity_admin.deleted_uids == [firebase_uid]
    assert db_session.scalar(select(ErasureRecord.user_id)) == user_id
    assert db_session.scalar(select(ErasureRecord.workspace_id)) == workspace_id

    repeated = purge_due_workspace_deletions(
        db_session,
        identity_admin,
        now=NOW + timedelta(days=31),
    )
    assert repeated["purged"] == 0
    assert identity_admin.deleted_uids == [firebase_uid]


def test_cleanup_keeps_user_and_firebase_when_another_workspace_remains(
    db_session,
    request_context,
):
    deleting_workspace_id = request_context.workspace.id
    other_workspace = Workspace(id=uuid4(), name="Kept workspace")
    db_session.add(other_workspace)
    db_session.flush()
    db_session.add(Membership(
        user_id=request_context.user.id,
        workspace_id=other_workspace.id,
        role="owner",
        status="active",
    ))
    _schedule(db_session, request_context)
    identity_admin = RecordingIdentityAdmin()

    summary = purge_due_workspace_deletions(
        db_session,
        identity_admin,
        now=NOW + timedelta(days=31),
    )

    assert summary["purged"] == 1
    assert db_session.get(Workspace, deleting_workspace_id) is None
    assert db_session.get(Workspace, other_workspace.id) is not None
    assert db_session.get(type(request_context.user), request_context.user.id) is not None
    assert identity_admin.deleted_uids == []


def test_cleanup_refuses_workspace_that_became_shared(db_session, request_context):
    _schedule(db_session, request_context)
    from models import User

    other_user = User(
        id=uuid4(),
        firebase_uid="firebase-late-member",
        email="late-member@example.com",
    )
    db_session.add(other_user)
    db_session.flush()
    db_session.add(Membership(
        user_id=other_user.id,
        workspace_id=request_context.workspace.id,
        role="member",
        status="active",
    ))
    db_session.flush()

    summary = purge_due_workspace_deletions(
        db_session,
        RecordingIdentityAdmin(),
        now=NOW + timedelta(days=31),
    )

    assert summary["shared"] == 1
    assert summary["purged"] == 0
    assert db_session.get(Workspace, request_context.workspace.id) is not None


def test_cleanup_rolls_back_when_firebase_identity_deletion_fails(
    db_session,
    request_context,
):
    workspace_id = request_context.workspace.id
    user_id = request_context.user.id
    _schedule(db_session, request_context)

    summary = purge_due_workspace_deletions(
        db_session,
        RecordingIdentityAdmin(error=RuntimeError("firebase unavailable")),
        now=NOW + timedelta(days=31),
    )

    assert summary["errors"] == 1
    assert summary["purged"] == 0
    assert db_session.get(Workspace, workspace_id) is not None
    assert db_session.get(type(request_context.user), user_id) is not None


# ---------------------------------------------------------------------------
# Withdrawal: refund 100 % inside 14 days of the order, then cancel, then erase
# ---------------------------------------------------------------------------

IN_WINDOW = NOW - timedelta(days=3)
PAYMENT = {
    "kind": "payment_intent", "id": "pi_1", "amount_cents": 599,
    "currency": "eur", "invoice": "in_1",
}


class RefundStripe(RecordingStripe):
    """Records the order of Stripe calls: list, refund(s), cancel."""

    def __init__(self, payments=None, *, refund_error=None, list_error=None, cancel_error=None):
        super().__init__(error=cancel_error)
        self.payments = [PAYMENT] if payments is None else payments
        self.refund_error = refund_error
        self.list_error = list_error
        self.events = []
        self.refunds = []

    def list_paid_payments(self, subscription_id):
        self.events.append(("list", subscription_id))
        if self.list_error:
            raise self.list_error
        return list(self.payments)

    def list_refunds(self, *, payment_intent=None, charge=None):
        return []

    def create_refund(self, *, payment_intent=None, charge=None, amount=None, idempotency_key):
        self.events.append(("refund", idempotency_key))
        self.refunds.append(
            {"payment_intent": payment_intent, "charge": charge, "key": idempotency_key}
        )
        if self.refund_error:
            raise self.refund_error
        payment = next(p for p in self.payments if p["id"] in (payment_intent, charge))
        return {"id": "re_1", "amount": payment["amount_cents"], "currency": payment["currency"]}

    def cancel_subscription(self, subscription_id):
        self.events.append(("cancel", subscription_id))
        return super().cancel_subscription(subscription_id)


def test_withdrawal_refunds_then_cancels_then_erases(db_session, request_context):
    _add_subscription(
        db_session, request_context, stripe_subscription_id="sub_w", created_at=IN_WINDOW,
    )
    workspace_id = request_context.workspace.id
    stripe = RefundStripe()

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    db_session.commit()

    assert [event[0] for event in stripe.events] == ["list", "refund", "cancel"]
    assert len(stripe.refunds) == 1
    assert stripe.refunds[0]["payment_intent"] == "pi_1"
    assert stripe.refunds[0]["charge"] is None
    assert stripe.refunds[0]["key"].startswith("withdrawal-refund-sub_w-pi_1-")
    assert stripe.cancelled == ["sub_w"]
    assert result.refund.refunded is True
    assert result.refund.amount_cents == 599
    assert result.refund.currency == "eur"
    assert db_session.get(Workspace, workspace_id) is None


def test_withdrawal_refunds_every_payment_and_charge_ids_use_the_charge_param(
    db_session, request_context,
):
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)
    stripe = RefundStripe(payments=[
        PAYMENT,
        {"kind": "charge", "id": "ch_2", "amount_cents": 100, "currency": "eur", "invoice": "in_2"},
    ])

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert [r["payment_intent"] for r in stripe.refunds] == ["pi_1", None]
    assert stripe.refunds[1]["charge"] == "ch_2"
    assert result.refund.amount_cents == 699


# The window is counted in calendar days (billing_config.withdrawal_ends_at):
# ordered Monday 2026-08-24, D+14 = Monday 2026-09-07 (a working day). Prague's
# day ends 22:00 UTC (CEST); the window runs to the end of that day in the
# westernmost EU zone (Martinique, UTC-4): 04:00 UTC on 2026-09-08.
WINDOW_ORDER = datetime(2026, 8, 24, 12, 0, tzinfo=timezone.utc)
WINDOW_END = datetime(2026, 9, 8, 4, 0, tzinfo=timezone.utc)
# The server keeps treating the order as withdrawable for 3 more days
# (billing_config.WITHDRAWAL_BUTTON_BUFFER); it is closed from this instant.
WINDOW_CLOSE = WINDOW_END + WITHDRAWAL_BUTTON_BUFFER


def test_withdrawal_window_boundary_uses_the_deletion_time(db_session, request_context):
    # Deleting exactly at the end of window + buffer: closed, so cancel only.
    _add_subscription(db_session, request_context, created_at=WINDOW_ORDER)
    stripe = RefundStripe()

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True, now=WINDOW_CLOSE)

    assert stripe.refunds == []
    assert [event[0] for event in stripe.events] == ["cancel"]
    assert result.refund.refunded is False


def test_just_inside_the_window_still_refunds(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=WINDOW_ORDER)
    stripe = RefundStripe()

    result = _delete_with_stripe(
        db_session, request_context, stripe, cancel=True, now=WINDOW_END - timedelta(seconds=1),
    )

    assert len(stripe.refunds) == 1
    assert result.refund.refunded is True


def test_inside_the_button_buffer_still_refunds_like_inside_the_window(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=WINDOW_ORDER)
    stripe = RefundStripe()

    result = _delete_with_stripe(
        db_session, request_context, stripe, cancel=True, now=WINDOW_CLOSE - timedelta(seconds=1),
    )

    assert len(stripe.refunds) == 1
    assert result.refund.refunded is True


def test_after_the_window_cancels_without_any_refund_call(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=NOW - timedelta(days=40))
    stripe = RefundStripe()

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert [event[0] for event in stripe.events] == ["cancel"]
    assert result.refund.refunded is False
    assert result.refund.amount_cents is None


def test_refund_failure_aborts_before_cancel_and_keeps_everything(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)
    stripe = RefundStripe(refund_error=StripeError("boom", status=500, transient=True))

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert exc_info.value.status_code == 503
    assert exc_info.value.code == "subscription_refund_failed"
    assert stripe.cancelled == []
    assert db_session.get(Workspace, request_context.workspace.id) is not None
    assert db_session.get(User, request_context.user.id) is not None


def test_listing_failure_is_a_refund_failure_too(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)
    stripe = RefundStripe(list_error=StripeError("down", status=503, transient=True))

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert exc_info.value.code == "subscription_refund_failed"
    assert stripe.cancelled == []


def test_billing_off_inside_the_window_is_a_refund_failure(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, None, cancel=True)

    assert exc_info.value.status_code == 503
    assert exc_info.value.code == "subscription_refund_failed"
    assert db_session.get(Workspace, request_context.workspace.id) is not None


def test_retry_after_cancel_failure_refunds_idempotently_and_cancels(db_session, request_context):
    _add_subscription(
        db_session, request_context, stripe_subscription_id="sub_r", created_at=IN_WINDOW,
    )
    workspace_id = request_context.workspace.id

    first = RefundStripe(cancel_error=StripeError("boom", status=500, transient=True))
    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, first, cancel=True)
    assert exc_info.value.code == "subscription_cancel_failed"
    assert len(first.refunds) == 1
    assert db_session.get(Workspace, workspace_id) is not None

    # Retry: Stripe reports the payment as already fully refunded -> success.
    second = RefundStripe(refund_error=StripeError(
        "already refunded", status=400, code="charge_already_refunded",
    ))
    result = _delete_with_stripe(
        db_session, request_context, second, cancel=True, now=NOW + timedelta(minutes=2),
    )
    db_session.commit()

    assert second.refunds[0]["key"] != first.refunds[0]["key"]  # see the key tests
    assert second.cancelled == ["sub_r"]
    assert result.refund.refunded is True
    # Stripe does not say how much: the first attempt's trace does.
    assert result.refund.amount_cents == 599
    assert db_session.get(Workspace, workspace_id) is None


def test_other_stripe_refund_errors_are_not_treated_as_already_refunded(
    db_session, request_context,
):
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)
    stripe = RefundStripe(refund_error=StripeError("disputed", status=400, code="charge_disputed"))

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert exc_info.value.code == "subscription_refund_failed"
    assert stripe.cancelled == []


def test_cancel_at_period_end_inside_the_window_is_refunded_and_cancelled(
    db_session, request_context,
):
    _add_subscription(
        db_session, request_context, created_at=IN_WINDOW, cancel_at_period_end=True,
    )
    workspace_id = request_context.workspace.id
    stripe = RefundStripe()

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    db_session.commit()

    assert [event[0] for event in stripe.events] == ["list", "refund", "cancel"]
    assert result.refund.refunded is True
    assert db_session.get(Workspace, workspace_id) is None


def test_cancel_at_period_end_inside_the_window_without_consent_is_409(
    db_session, request_context,
):
    # A paid, ending subscription inside the window carries a refund right the
    # dialog must show, so it is not silently deleted without a refund.
    _add_subscription(
        db_session, request_context, created_at=IN_WINDOW, cancel_at_period_end=True,
    )
    stripe = RefundStripe()
    calls = []

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, stripe, cancel=False, factory_calls=calls)

    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "active_subscription"
    assert stripe.events == [] and calls == []
    assert db_session.get(Workspace, request_context.workspace.id) is not None


def test_past_due_inside_the_window_without_consent_is_409(db_session, request_context):
    _add_subscription(db_session, request_context, status="past_due", created_at=IN_WINDOW)

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, RefundStripe(), cancel=False)

    assert exc_info.value.code == "active_subscription"


def test_past_due_outside_the_window_without_consent_proceeds_untouched(
    db_session, request_context,
):
    _add_subscription(db_session, request_context, status="past_due")
    stripe = RefundStripe()

    _delete_with_stripe(db_session, request_context, stripe, cancel=False)

    assert stripe.events == []


@pytest.mark.parametrize("extra", [{"status": "past_due"}, {"cancel_at_period_end": True}])
def test_non_renewing_subscription_outside_the_window_is_cancelled_with_consent(
    db_session, request_context, extra,
):
    # Stripe keeps retrying a past_due invoice and bills a cancel_at_period_end
    # subscription until the period ends: with consent it is cancelled (no
    # refund call, the window is closed) instead of being left chargeable.
    _add_subscription(db_session, request_context, stripe_subscription_id="sub_pd", **extra)
    workspace_id = request_context.workspace.id
    stripe = RefundStripe()

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    db_session.commit()

    assert [event[0] for event in stripe.events] == ["cancel"]
    assert stripe.cancelled == ["sub_pd"]
    assert result.refund.refunded is False
    assert db_session.get(Workspace, workspace_id) is None


def test_nothing_paid_skips_the_refund_but_still_cancels(db_session, request_context):
    _add_subscription(
        db_session, request_context, status="past_due", created_at=IN_WINDOW,
    )
    workspace_id = request_context.workspace.id
    stripe = RefundStripe(payments=[])

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    db_session.commit()

    assert [event[0] for event in stripe.events] == ["list", "cancel"]
    assert result.refund.refunded is False
    assert result.refund.amount_cents is None
    assert db_session.get(Workspace, workspace_id) is None


def test_no_consent_inside_the_window_is_409_with_no_stripe_calls(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)
    stripe = RefundStripe()
    calls = []

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, stripe, cancel=False, factory_calls=calls)

    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "active_subscription"
    assert stripe.events == []
    assert calls == []


def test_no_subscription_leaves_stripe_untouched_even_with_consent(db_session, request_context):
    stripe = RefundStripe()
    calls = []

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True, factory_calls=calls)

    assert stripe.events == []
    assert calls == []
    assert result.refund.refunded is False


def _endpoint_call(db_session, request_context, stripe):
    from fastapi import Response

    identity = _identity(request_context, authenticated_at=datetime.now(timezone.utc))

    class Verifier:
        def verify_id_token(self, token):
            return identity

        def delete_user(self, uid):
            pass

    return delete_workspace(
        DeletionRequestPayload(
            reauth_id_token="t",
            confirmation=request_context.workspace.name,
            cancel_subscription=True,
        ),
        Response(),
        db_session,
        request_context,
        Verifier(),
        None,
        lambda: stripe,
    )


def test_endpoint_reports_the_refund(db_session, request_context):
    # created now, so the endpoint's real clock is inside the window
    _add_subscription(db_session, request_context, created_at=datetime.now(timezone.utc))

    body = _endpoint_call(db_session, request_context, RefundStripe())

    assert body == {
        "deleted": True,
        "account_deleted": True,
        "refunded": True,
        "refunded_amount_cents": 599,
        "currency": "eur",
    }


def test_endpoint_maps_refund_failure_to_503(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=datetime.now(timezone.utc))
    stripe = RefundStripe(refund_error=StripeError("down", status=503, transient=True))

    with pytest.raises(RequestContextError) as exc_info:
        _endpoint_call(db_session, request_context, stripe)

    assert exc_info.value.status_code == 503
    assert exc_info.value.code == "subscription_refund_failed"
    assert stripe.cancelled == []
    assert db_session.get(Workspace, request_context.workspace.id) is not None


# ---------------------------------------------------------------------------
# Review fixes: idempotency keys, window race, refund status, one client, trace
# ---------------------------------------------------------------------------


def test_refund_idempotency_key_changes_with_the_minute_not_per_attempt(
    db_session, request_context,
):
    _add_subscription(
        db_session, request_context, stripe_subscription_id="sub_k", created_at=IN_WINDOW,
    )
    same_minute = RefundStripe(refund_error=StripeError("x", status=500, transient=True))
    for _ in range(2):  # a double click inside one minute shares the key
        with pytest.raises(RequestContextError):
            _delete_with_stripe(db_session, request_context, same_minute, cancel=True)
    assert len({r["key"] for r in same_minute.refunds}) == 1

    later = RefundStripe(refund_error=StripeError("x", status=500, transient=True))
    with pytest.raises(RequestContextError):
        _delete_with_stripe(
            db_session, request_context, later, cancel=True, now=NOW + timedelta(minutes=5),
        )
    assert later.refunds[0]["key"] != same_minute.refunds[0]["key"]
    assert later.refunds[0]["key"].startswith("withdrawal-refund-sub_k-pi_1-")


def test_a_second_attempt_with_a_new_key_on_a_refunded_payment_is_success(
    db_session, request_context,
):
    # First try failed with a stored 500 (key A). The retry after the bucket
    # change uses key B and Stripe answers charge_already_refunded: success, no
    # second refund, nothing claimed about the amount.
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)
    workspace_id = request_context.workspace.id
    stripe = RefundStripe(refund_error=StripeError(
        "already refunded", status=400, code="charge_already_refunded",
    ))

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    db_session.commit()

    assert result.refund.refunded is True
    assert result.refund.amount_cents is None  # unknown, never a guess
    assert result.refund.currency == "eur"
    assert stripe.cancelled == ["sub_live"]
    assert db_session.get(Workspace, workspace_id) is None


@pytest.mark.parametrize("status", ["failed", "canceled", "requires_action"])
def test_refund_answered_with_a_failed_status_aborts(db_session, request_context, status):
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)

    class StatusStripe(RefundStripe):
        def create_refund(self, **kwargs):
            super().create_refund(**kwargs)
            return {"id": "re_1", "amount": 599, "currency": "eur", "status": status}

    stripe = StatusStripe()
    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert exc_info.value.status_code == 503
    assert exc_info.value.code == "subscription_refund_failed"
    assert stripe.cancelled == []
    assert db_session.get(Workspace, request_context.workspace.id) is not None


@pytest.mark.parametrize("status", ["succeeded", "pending", None])
def test_refund_succeeded_pending_or_without_status_is_success(
    db_session, request_context, status,
):
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)

    class StatusStripe(RefundStripe):
        def create_refund(self, **kwargs):
            super().create_refund(**kwargs)
            return {"id": "re_1", "amount": 599, "currency": "eur", "status": status}

    result = _delete_with_stripe(db_session, request_context, StatusStripe(), cancel=True)

    assert result.refund.refunded is True and result.refund.amount_cents == 599


def test_one_stripe_client_serves_refund_and_cancel_and_is_closed(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)
    stripe = RefundStripe()
    calls = []

    _delete_with_stripe(db_session, request_context, stripe, cancel=True, factory_calls=calls)

    assert calls == [1]
    assert stripe.closed == 1


def test_the_client_is_closed_when_a_step_fails(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)
    stripe = RefundStripe(refund_error=StripeError("boom", status=500, transient=True))

    with pytest.raises(RequestContextError):
        _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert stripe.closed == 1


def test_stripe_client_close_closes_the_http_client():
    from stripe_client import StripeClient

    client = StripeClient("sk_test_unit", api_version="2026-09-30.endive")
    assert client._client.is_closed is False
    client.close()
    assert client._client.is_closed is True


def test_cancel_404_is_accepted_only_when_stripe_says_canceled(db_session, request_context):
    _add_subscription(db_session, request_context)
    stripe = RecordingStripe(
        error=StripeError("No such subscription", status=404, code="resource_missing"),
        remote_status="active",
    )

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert exc_info.value.status_code == 503
    assert exc_info.value.code == "subscription_cancel_failed"
    assert stripe.retrieved == ["sub_live"]
    assert db_session.get(Workspace, request_context.workspace.id) is not None


def test_cancel_404_then_retrieve_404_is_accepted(db_session, request_context):
    _add_subscription(db_session, request_context)
    workspace_id = request_context.workspace.id
    stripe = RecordingStripe(
        error=StripeError("No such subscription", status=404, code="resource_missing"),
        retrieve_error=StripeError("No such subscription", status=404, code="resource_missing"),
    )

    _delete_with_stripe(db_session, request_context, stripe, cancel=True)
    db_session.commit()

    assert db_session.get(Workspace, workspace_id) is None


def test_cancel_404_then_retrieve_failure_is_not_accepted(db_session, request_context):
    _add_subscription(db_session, request_context)
    stripe = RecordingStripe(
        error=StripeError("gone", status=404, code="resource_missing"),
        retrieve_error=StripeError("down", status=503, transient=True),
    )

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert exc_info.value.code == "subscription_cancel_failed"


def test_cancel_failure_after_a_refund_is_logged_at_error_without_pii(
    db_session, request_context, caplog,
):
    import logging

    _add_subscription(
        db_session, request_context, stripe_subscription_id="sub_secret", created_at=IN_WINDOW,
    )
    stripe = RefundStripe(cancel_error=StripeError("boom", status=500, transient=True))

    with caplog.at_level(logging.DEBUG, logger="portfyl.account_deletion"):
        with pytest.raises(RequestContextError):
            _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert len(errors) == 1
    text = errors[0].getMessage()
    assert str(request_context.workspace.public_id) in text
    assert "sub_secret" not in text and "pi_1" not in text
    assert request_context.user.email not in text


def test_cancel_failure_without_a_refund_is_not_an_error_log(
    db_session, request_context, caplog,
):
    import logging

    _add_subscription(db_session, request_context)
    stripe = RecordingStripe(error=StripeError("boom", status=500, transient=True))

    with caplog.at_level(logging.DEBUG, logger="portfyl.account_deletion"):
        with pytest.raises(RequestContextError):
            _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert [r for r in caplog.records if r.levelno >= logging.ERROR] == []


# -- refund_expected: the window race ---------------------------------------


def test_refund_expected_with_a_closed_window_is_409_before_any_stripe_call(
    db_session, request_context,
):
    # window + buffer ended 20 minutes ago: beyond the 15 minute tolerance
    _add_subscription(db_session, request_context, created_at=WINDOW_ORDER)
    stripe = RefundStripe()
    calls = []

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(
            db_session, request_context, stripe, cancel=True,
            refund_expected=True, factory_calls=calls, now=WINDOW_CLOSE + timedelta(minutes=20),
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "withdrawal_window_changed"
    assert stripe.events == [] and calls == []
    assert db_session.get(Workspace, request_context.workspace.id) is not None
    assert db_session.get(User, request_context.user.id) is not None


def test_refund_expected_inside_the_tolerance_still_refunds(db_session, request_context):
    # window + buffer ended 10 minutes ago, within the 15 minute tolerance
    _add_subscription(db_session, request_context, created_at=WINDOW_ORDER)
    workspace_id = request_context.workspace.id
    stripe = RefundStripe()

    result = _delete_with_stripe(
        db_session, request_context, stripe, cancel=True, refund_expected=True,
        now=WINDOW_CLOSE + timedelta(minutes=10),
    )
    db_session.commit()

    assert [event[0] for event in stripe.events] == ["list", "refund", "cancel"]
    assert result.refund.refunded is True
    assert db_session.get(Workspace, workspace_id) is None


def test_tolerance_ends_at_exactly_fifteen_minutes(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=WINDOW_ORDER)

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(
            db_session, request_context, RefundStripe(), cancel=True, refund_expected=True,
            now=WINDOW_CLOSE + timedelta(minutes=15),
        )

    assert exc_info.value.code == "withdrawal_window_changed"


def test_the_tolerance_never_applies_without_refund_expected(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=WINDOW_ORDER)
    stripe = RefundStripe()

    result = _delete_with_stripe(
        db_session, request_context, stripe, cancel=True, now=WINDOW_CLOSE + timedelta(minutes=5),
    )

    assert [event[0] for event in stripe.events] == ["cancel"]
    assert result.refund.refunded is False


def test_refund_expected_with_an_open_window_behaves_as_before(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)

    result = _delete_with_stripe(
        db_session, request_context, RefundStripe(), cancel=True, refund_expected=True,
    )

    assert result.refund.refunded is True


def test_refund_expected_without_any_subscription_or_trace_is_409(db_session, request_context):
    stripe = RefundStripe()

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(
            db_session, request_context, stripe, cancel=True, refund_expected=True,
        )

    assert exc_info.value.code == "withdrawal_window_changed"
    assert stripe.events == []


def test_payload_defaults_to_no_refund_expectation():
    payload = DeletionRequestPayload(reauth_id_token="t", confirmation="c")
    assert payload.refund_expected is False
    assert DeletionRequestPayload(
        reauth_id_token="t", confirmation="c", refund_expected=True,
    ).refund_expected is True


def test_endpoint_passes_refund_expected_and_answers_409(db_session, request_context):
    from fastapi import Response

    _add_subscription(db_session, request_context, created_at=NOW - timedelta(days=30))
    identity = _identity(request_context, authenticated_at=datetime.now(timezone.utc))
    stripe = RefundStripe()

    class Verifier:
        def verify_id_token(self, token):
            return identity

        def delete_user(self, uid):
            raise AssertionError("must not be reached")

    with pytest.raises(RequestContextError) as exc_info:
        delete_workspace(
            DeletionRequestPayload(
                reauth_id_token="t",
                confirmation=request_context.workspace.name,
                cancel_subscription=True,
                refund_expected=True,
            ),
            Response(), db_session, request_context, Verifier(), None, lambda: stripe,
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "withdrawal_window_changed"
    assert stripe.events == []


# -- retry visibility: the refund trace -------------------------------------


def _end_subscription_like_the_webhook(db, context):
    row = db.scalar(select(Subscription).where(Subscription.workspace_id == context.workspace.id))
    row.status = "canceled"
    row.ended_at = NOW
    db.commit()


def test_retry_after_a_failed_erase_still_reports_the_refund(db_session, request_context):
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)
    workspace_id = request_context.workspace.id
    stripe = RefundStripe()

    # Refund and cancel succeed, the erasure fails (Firebase refuses).
    with pytest.raises(RuntimeError):
        _delete_with_stripe(
            db_session, request_context, stripe, cancel=True,
            admin=RecordingIdentityAdmin(error=RuntimeError("firebase unavailable")),
        )
    db_session.rollback()
    assert stripe.cancelled == ["sub_live"]
    assert db_session.get(Workspace, workspace_id) is not None
    trace = db_session.scalar(select(WorkspaceSetting).where(
        WorkspaceSetting.workspace_id == workspace_id,
        WorkspaceSetting.key == "privacy.withdrawal_refund",
    ))
    assert trace is not None  # committed before the erase attempt

    # The webhook for the cancel ends the row; the retry finds no subscription.
    _end_subscription_like_the_webhook(db_session, request_context)
    retry = RefundStripe()
    result = _delete_with_stripe(
        db_session, request_context, retry, cancel=True, refund_expected=True,
        now=NOW + timedelta(minutes=3),
    )
    db_session.commit()

    assert retry.events == []  # Stripe untouched on the retry
    assert result.refund.refunded is True
    assert result.refund.amount_cents == 599
    assert result.refund.currency == "eur"
    assert db_session.get(Workspace, workspace_id) is None


def test_endpoint_retry_after_a_failed_erase_answers_refunded_true(db_session, request_context):
    from fastapi import Response

    _add_subscription(db_session, request_context, created_at=datetime.now(timezone.utc))
    workspace_id = request_context.workspace.id
    identity = _identity(request_context, authenticated_at=datetime.now(timezone.utc))
    stripe = RefundStripe()

    class Verifier:
        fail = True

        def verify_id_token(self, token):
            return identity

        def delete_user(self, uid):
            if self.fail:
                raise RuntimeError("firebase unavailable")

    verifier = Verifier()

    def call():
        return delete_workspace(
            DeletionRequestPayload(
                reauth_id_token="t",
                confirmation=request_context.workspace.name,
                cancel_subscription=True,
                refund_expected=True,
            ),
            Response(), db_session, request_context, verifier, None, lambda: stripe,
        )

    with pytest.raises(RequestContextError) as exc_info:
        call()
    assert exc_info.value.code == "account_deletion_unavailable"
    assert db_session.get(Workspace, workspace_id) is not None

    _end_subscription_like_the_webhook(db_session, request_context)
    verifier.fail = False
    body = call()

    assert body == {
        "deleted": True,
        "account_deleted": True,
        "refunded": True,
        "refunded_amount_cents": 599,
        "currency": "eur",
    }
    assert db_session.get(Workspace, workspace_id) is None


def test_no_trace_and_no_subscription_reports_no_refund(db_session, request_context):
    result = _delete_with_stripe(db_session, request_context, RefundStripe(), cancel=True)

    assert result.refund.refunded is False


def test_an_old_trace_is_not_reported(db_session, request_context):
    old = NOW - timedelta(days=20)
    db_session.add(WorkspaceSetting(
        workspace_id=request_context.workspace.id,
        key="privacy.withdrawal_refund",
        value=json.dumps({"amount_cents": 599, "currency": "eur", "at": old.isoformat()}),
    ))
    db_session.commit()

    result = _delete_with_stripe(db_session, request_context, RefundStripe(), cancel=True)

    assert result.refund.refunded is False


def _trace_at(db_session, request_context, at):
    db_session.add(WorkspaceSetting(
        workspace_id=request_context.workspace.id,
        key="privacy.withdrawal_refund",
        value=json.dumps({"amount_cents": 599, "currency": "eur", "at": at.isoformat()}),
    ))
    db_session.commit()


def test_a_trace_lives_until_the_withdrawal_window_and_button_buffer_end(db_session, request_context):
    from billing_config import withdrawal_ends_at

    at = NOW - timedelta(days=13)
    ends = withdrawal_ends_at(at)
    closes = ends + WITHDRAWAL_BUTTON_BUFFER
    _trace_at(db_session, request_context, at)

    from account_deletion import _read_refund_trace

    ctx = request_context.workspace.id
    # A retry inside the buffer (a refund is still possible) still finds it.
    assert _read_refund_trace(db_session, ctx, now=ends).refunded is True
    assert _read_refund_trace(db_session, ctx, now=closes - timedelta(seconds=1)).refunded is True
    assert _read_refund_trace(db_session, ctx, now=closes) is None


def test_a_trace_without_an_amount_still_reports_refunded(db_session, request_context):
    db_session.add(WorkspaceSetting(
        workspace_id=request_context.workspace.id,
        key="privacy.withdrawal_refund",
        value=json.dumps({"amount_cents": None, "currency": "eur", "at": NOW.isoformat()}),
    ))
    db_session.commit()

    result = _delete_with_stripe(db_session, request_context, RefundStripe(), cancel=True)

    assert result.refund.refunded is True
    assert result.refund.amount_cents is None


# -- an order that already ended inside the window (cancelled in the portal) --


def _add_ended_order(db, context, *, status="canceled", created_at=IN_WINDOW, **values):
    """A paid subscription the customer cancelled in the Customer Portal: the
    webhook has projected it as ended, so there is no live row."""
    return _add_subscription(
        db, context, status=status, created_at=created_at,
        ended_at=values.pop("ended_at", NOW - timedelta(days=1)), **values,
    )


def _completed_audits(db, context):
    from models import AuditLog

    return list(db.scalars(select(AuditLog).where(
        AuditLog.workspace_id == context.workspace.id,
        AuditLog.action == "billing.withdrawal.completed",
    )))


def test_ended_subscription_inside_the_window_is_refunded_on_deletion(
    db_session, request_context,
):
    _add_ended_order(db_session, request_context, stripe_subscription_id="sub_ended")
    workspace_id = request_context.workspace.id
    stripe = RefundStripe()

    result = _delete_with_stripe(
        db_session, request_context, stripe, cancel=False, refund_expected=True,
    )
    db_session.commit()

    # Refunded in full; nothing to cancel, Stripe already ended it.
    assert [event[0] for event in stripe.events] == ["list", "refund"]
    assert stripe.events[0] == ("list", "sub_ended")
    assert stripe.cancelled == []
    assert result.refund.refunded is True
    assert result.refund.amount_cents == 599
    assert result.refund.currency == "eur"
    assert db_session.get(Workspace, workspace_id) is None


def test_ended_subscription_without_consent_or_refund_expectation_is_409(
    db_session, request_context,
):
    # The refund right must be shown to the customer, never waived silently.
    _add_ended_order(db_session, request_context)
    stripe = RefundStripe()
    calls = []

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(
            db_session, request_context, stripe, cancel=False, factory_calls=calls,
        )

    assert exc_info.value.status_code == 409
    assert exc_info.value.code == "active_subscription"
    assert stripe.events == [] and calls == []
    assert db_session.get(Workspace, request_context.workspace.id) is not None


def test_ended_subscription_with_consent_only_is_refunded_too(db_session, request_context):
    _add_ended_order(db_session, request_context)
    stripe = RefundStripe()

    result = _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert [event[0] for event in stripe.events] == ["list", "refund"]
    assert result.refund.refunded is True


def test_cancel_at_period_end_inside_the_window_is_refunded_with_refund_expected(
    db_session, request_context,
):
    # Cancelled in the portal but still running until the period end: it is
    # still the live row, so it is refunded AND cancelled.
    _add_subscription(
        db_session, request_context, created_at=IN_WINDOW, cancel_at_period_end=True,
    )
    stripe = RefundStripe()

    result = _delete_with_stripe(
        db_session, request_context, stripe, cancel=True, refund_expected=True,
    )

    assert [event[0] for event in stripe.events] == ["list", "refund", "cancel"]
    assert result.refund.refunded is True


def test_ended_but_not_canceled_status_is_cancelled_after_the_refund(
    db_session, request_context,
):
    # `unpaid` is an ended status in billing_sync but not "canceled" in Stripe:
    # it is cancelled like the withdraw endpoint does.
    _add_ended_order(db_session, request_context, status="unpaid", stripe_subscription_id="sub_u")
    stripe = RefundStripe()

    _delete_with_stripe(db_session, request_context, stripe, cancel=False, refund_expected=True)

    assert [event[0] for event in stripe.events] == ["list", "refund", "cancel"]
    assert stripe.cancelled == ["sub_u"]


def test_deletion_after_a_completed_withdrawal_does_not_refund_again(
    db_session, request_context,
):
    from audit import record_audit_event

    _add_ended_order(db_session, request_context, stripe_subscription_id="sub_done")
    record_audit_event(
        db_session,
        actor_user_id=request_context.user.id,
        workspace_id=request_context.workspace.id,
        action="billing.withdrawal.completed",
        metadata={"subscription_id": "sub_done", "refunded": True, "amount_cents": 599},
    )
    db_session.commit()
    workspace_id = request_context.workspace.id
    stripe = RefundStripe()
    calls = []

    result = _delete_with_stripe(
        db_session, request_context, stripe, cancel=False, factory_calls=calls,
    )
    db_session.commit()

    assert stripe.events == [] and calls == []
    assert result.refund.refunded is False
    assert db_session.get(Workspace, workspace_id) is None


def test_deletion_after_a_completed_withdrawal_with_refund_expected_is_409(
    db_session, request_context,
):
    from audit import record_audit_event

    _add_ended_order(db_session, request_context, stripe_subscription_id="sub_done")
    record_audit_event(
        db_session,
        actor_user_id=request_context.user.id,
        workspace_id=request_context.workspace.id,
        action="billing.withdrawal.completed",
        metadata={"subscription_id": "sub_done"},
    )
    db_session.commit()
    stripe = RefundStripe()

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(
            db_session, request_context, stripe, cancel=False, refund_expected=True,
        )

    assert exc_info.value.code == "withdrawal_window_changed"
    assert stripe.events == []
    assert db_session.get(Workspace, request_context.workspace.id) is not None


def test_ended_subscription_after_the_window_is_not_refunded(db_session, request_context):
    _add_ended_order(db_session, request_context, created_at=NOW - timedelta(days=30))
    workspace_id = request_context.workspace.id
    stripe = RefundStripe()
    calls = []

    result = _delete_with_stripe(
        db_session, request_context, stripe, cancel=False, factory_calls=calls,
    )
    db_session.commit()

    assert stripe.events == [] and calls == []
    assert result.refund.refunded is False
    assert db_session.get(Workspace, workspace_id) is None


def test_ended_subscription_after_the_window_with_refund_expected_is_409(
    db_session, request_context,
):
    _add_ended_order(db_session, request_context, created_at=NOW - timedelta(days=30))
    stripe = RefundStripe()

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(
            db_session, request_context, stripe, cancel=False, refund_expected=True,
        )

    assert exc_info.value.code == "withdrawal_window_changed"
    assert stripe.events == []


def test_ended_subscription_tolerance_follows_the_live_rule(db_session, request_context):
    _add_ended_order(db_session, request_context, created_at=WINDOW_ORDER)
    stripe = RefundStripe()

    result = _delete_with_stripe(
        db_session, request_context, stripe, cancel=False, refund_expected=True,
        now=WINDOW_CLOSE + timedelta(minutes=10),
    )

    assert result.refund.refunded is True


def test_ended_subscription_tolerance_ends_at_fifteen_minutes_and_needs_the_flag(
    db_session, request_context,
):
    _add_ended_order(db_session, request_context, created_at=WINDOW_ORDER)
    stripe = RefundStripe()

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(
            db_session, request_context, stripe, cancel=False, refund_expected=True,
            now=WINDOW_CLOSE + timedelta(minutes=15),
        )
    assert exc_info.value.code == "withdrawal_window_changed"

    # Without refund_expected the tolerance never applies: deleted, no refund.
    result = _delete_with_stripe(
        db_session, request_context, stripe, cancel=False,
        now=WINDOW_CLOSE + timedelta(minutes=5),
    )
    assert stripe.events == []
    assert result.refund.refunded is False


def test_ended_subscription_with_nothing_paid_refunds_nothing(db_session, request_context):
    _add_ended_order(db_session, request_context)
    workspace_id = request_context.workspace.id
    stripe = RefundStripe(payments=[])

    result = _delete_with_stripe(
        db_session, request_context, stripe, cancel=False, refund_expected=True,
    )
    db_session.commit()

    assert [event[0] for event in stripe.events] == ["list"]
    assert result.refund.refunded is False
    assert result.refund.amount_cents is None
    assert db_session.get(Workspace, workspace_id) is None


def test_never_paid_workspace_leaves_stripe_untouched(db_session, request_context):
    # Only an `incomplete` row (3DS never completed): nothing was paid.
    _add_ended_order(
        db_session, request_context, status="incomplete_expired",
    )
    stripe = RefundStripe()
    calls = []

    result = _delete_with_stripe(
        db_session, request_context, stripe, cancel=True, factory_calls=calls,
    )

    assert stripe.events == [] and calls == []
    assert result.refund.refunded is False


def test_ended_order_refund_failure_aborts_and_keeps_the_workspace(db_session, request_context):
    _add_ended_order(db_session, request_context)
    stripe = RefundStripe(refund_error=StripeError("boom", status=500))

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(
            db_session, request_context, stripe, cancel=False, refund_expected=True,
        )

    assert exc_info.value.code == "subscription_refund_failed"
    assert db_session.get(Workspace, request_context.workspace.id) is not None
    assert _completed_audits(db_session, request_context) == []


def test_a_refunding_deletion_records_the_completed_withdrawal_like_the_endpoint(
    db_session, request_context,
):
    # The erasure fails afterwards, so the workspace (and its audit trail) lives
    # on: the event stops the withdraw button from refunding the order again.
    _add_ended_order(db_session, request_context, stripe_subscription_id="sub_ended")
    stripe = RefundStripe()

    with pytest.raises(RuntimeError):
        _delete_with_stripe(
            db_session, request_context, stripe, cancel=False, refund_expected=True,
            admin=RecordingIdentityAdmin(error=RuntimeError("firebase unavailable")),
        )
    db_session.rollback()

    events = _completed_audits(db_session, request_context)
    assert len(events) == 1
    meta = events[0].event_metadata
    assert meta["subscription_id"] == "sub_ended"
    assert meta["refunded"] is True
    assert meta["amount_cents"] == 599
    assert meta["currency"] == "eur"
    from billing_withdrawal import find_withdrawable_order

    lookup = find_withdrawable_order(db_session, request_context.workspace.id, NOW)
    assert lookup.subscription is None and lookup.refusal == "withdrawal_already_done"

    # The retry does not touch Stripe and still reports the refund (trace).
    retry = RefundStripe()
    result = _delete_with_stripe(
        db_session, request_context, retry, cancel=False, refund_expected=True,
        now=NOW + timedelta(minutes=3),
    )
    assert retry.events == []
    assert result.refund.refunded is True
    assert result.refund.amount_cents == 599


def test_a_live_subscription_deletion_records_the_completed_withdrawal_too(
    db_session, request_context,
):
    _add_subscription(
        db_session, request_context, created_at=IN_WINDOW, stripe_subscription_id="sub_l",
    )
    with pytest.raises(RuntimeError):
        _delete_with_stripe(
            db_session, request_context, RefundStripe(), cancel=True,
            admin=RecordingIdentityAdmin(error=RuntimeError("firebase unavailable")),
        )
    db_session.rollback()

    events = _completed_audits(db_session, request_context)
    assert [e.event_metadata["subscription_id"] for e in events] == ["sub_l"]


def test_a_failed_cancel_does_not_record_the_completed_withdrawal(db_session, request_context):
    # Otherwise the retry would find "already withdrawn" and never cancel.
    _add_subscription(db_session, request_context, created_at=IN_WINDOW)
    stripe = RefundStripe(cancel_error=StripeError("boom", status=500))

    with pytest.raises(RequestContextError) as exc_info:
        _delete_with_stripe(db_session, request_context, stripe, cancel=True)

    assert exc_info.value.code == "subscription_cancel_failed"
    assert _completed_audits(db_session, request_context) == []


def test_without_a_refund_no_withdrawal_is_recorded(db_session, request_context):
    _add_subscription(db_session, request_context, stripe_subscription_id="sub_late")
    with pytest.raises(RuntimeError):
        _delete_with_stripe(
            db_session, request_context, RefundStripe(), cancel=True,
            admin=RecordingIdentityAdmin(error=RuntimeError("firebase unavailable")),
        )
    db_session.rollback()

    assert _completed_audits(db_session, request_context) == []
