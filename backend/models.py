from __future__ import annotations

import uuid

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Integer,
    LargeBinary,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.sql import func

from database import Base
from secrets_crypto import EncryptedValue, get_secret_cipher


def _uuid_primary_key():
    return Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)


def _public_id():
    return Column(
        Uuid(as_uuid=True),
        nullable=False,
        unique=True,
        default=uuid.uuid4,
        index=True,
    )


def _workspace_id(*, nullable: bool = False):
    return Column(
        Uuid(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=nullable,
        index=True,
    )


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "email = lower(trim(email))",
            name="ck_users_email_normalized",
        ),
    )

    id = _uuid_primary_key()
    firebase_uid = Column(String, nullable=True, unique=True, index=True)
    email = Column(String, nullable=False, unique=True, index=True)
    display_name = Column(String, nullable=True)
    email_verified_at = Column(DateTime(timezone=True), nullable=True)
    # Firebase's "password last changed" time as Portfyl last saw it at
    # /auth/session. NULL until the first sight (which notifies nobody) and
    # for users without a password (Google only).
    password_changed_seen_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    disabled_at = Column(DateTime(timezone=True), nullable=True)


class TermsAcceptance(Base):
    """Proof that a person accepted the Terms and was shown the Privacy
    Notice when the account was created (GDPR art. 5(2) accountability for the
    privacy information; evidence for the consumer contract).

    User-level, like `users`: no workspace key and no tenant policy. A row is
    written by the server only (the versions and the time are never taken from
    the client). For an e-mail sign-up the e-mail address is verified later, so
    the row is first written *pending* (`user_id` NULL, keyed by
    `firebase_uid`) and linked to the Portfyl user when the account is created.
    The privacy notice is information, never consent: `privacy_notice_version`
    records which text was shown, not an agreement to processing. Accounts that
    pre-date this table have no row (NULL by design).
    """

    __tablename__ = "terms_acceptances"
    __table_args__ = (
        CheckConstraint(
            "user_id IS NOT NULL OR firebase_uid IS NOT NULL",
            name="ck_terms_acceptance_subject",
        ),
        CheckConstraint("age_confirmed IS TRUE", name="ck_terms_acceptance_age"),
        CheckConstraint(
            "source IN ('email_signup', 'google_signup')",
            name="ck_terms_acceptance_source",
        ),
    )

    id = _uuid_primary_key()
    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        unique=True,
        index=True,
    )
    firebase_uid = Column(String, nullable=True, unique=True, index=True)
    terms_version = Column(String, nullable=False)
    privacy_notice_version = Column(String, nullable=False)
    age_confirmed = Column(Boolean, nullable=False)
    accepted_at = Column(DateTime(timezone=True), nullable=False)
    source = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class EmailPreference(Base):
    """One user's optional e-mail switches (roadmap W10, item 182).

    User-level, like `terms_acceptances`: no workspace key and no tenant policy
    (the lifecycle job and the one-click unsubscribe run without a user
    context; the `user_id` predicate in the code is the control). Both
    switches are opt-in, so a missing row means both are off. Billing,
    security and account notices are mandatory and have no column here.
    """

    __tablename__ = "email_preferences"

    id = _uuid_primary_key()
    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    lifecycle_emails = Column(Boolean, nullable=False, default=False, server_default="false")
    product_updates = Column(Boolean, nullable=False, default=False, server_default="false")
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class LifecycleEmailLog(Base):
    """Which lifecycle e-mail (`kind`) went to which user for which period
    (`period_key`, e.g. "once" or "2026-12"). UNIQUE (user, kind, period) makes
    sending idempotent: claim with INSERT ... ON CONFLICT DO NOTHING before
    sending, delete the claim if the send fails. User-level, append-only (the
    runtime role has no UPDATE), no tenant policy; see `EmailPreference`."""

    __tablename__ = "lifecycle_email_log"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "kind", "period_key",
            name="uq_lifecycle_email_log_user_kind_period",
        ),
    )

    id = _uuid_primary_key()
    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    kind = Column(String(32), nullable=False)
    period_key = Column(String(64), nullable=False)
    sent_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class BetaInvite(Base):
    """Global admission record for the invitation-only cloud beta."""

    __tablename__ = "beta_invites"
    __table_args__ = (
        CheckConstraint(
            "email = lower(trim(email))",
            name="ck_beta_invites_email_normalized",
        ),
        CheckConstraint(
            "status IN ('invited', 'accepted', 'revoked')",
            name="ck_beta_invites_status",
        ),
    )

    id = _uuid_primary_key()
    email = Column(String, nullable=False, unique=True, index=True)
    status = Column(String, nullable=False, default="invited", server_default="invited")
    expires_at = Column(DateTime(timezone=True), nullable=True, index=True)
    accepted_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class Workspace(Base):
    __tablename__ = "workspaces"

    id = _uuid_primary_key()
    public_id = _public_id()
    name = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    archived_at = Column(DateTime(timezone=True), nullable=True)


class Membership(Base):
    __tablename__ = "memberships"
    __table_args__ = (
        UniqueConstraint("user_id", "workspace_id", name="uq_membership_user_workspace"),
    )

    id = _uuid_primary_key()
    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    workspace_id = _workspace_id()
    role = Column(String, nullable=False, default="owner", server_default="owner")
    status = Column(String, nullable=False, default="active", server_default="active")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class AuthSession(Base):
    __tablename__ = "auth_sessions"

    id = _uuid_primary_key()
    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_digest = Column(String(64), nullable=False, unique=True, index=True)
    csrf_digest = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    last_seen_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True, index=True)
    user_agent = Column(String, nullable=True)
    # Two-letter country of the sign-in, for the session list. Never an IP.
    country = Column(String(2), nullable=True)


class UserSetting(Base):
    __tablename__ = "user_settings"
    __table_args__ = (UniqueConstraint("user_id", "key", name="uq_user_setting_key"),)

    id = _uuid_primary_key()
    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    key = Column(String, nullable=False, index=True)
    value = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class WorkspaceSetting(Base):
    __tablename__ = "workspace_settings"
    __table_args__ = (
        UniqueConstraint("workspace_id", "key", name="uq_workspace_setting_key"),
    )

    id = _uuid_primary_key()
    workspace_id = _workspace_id()
    key = Column(String, nullable=False, index=True)
    value = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class AuditLog(Base):
    """Immutable security event with either workspace or personal scope.

    Workspace events are visible in that workspace.  Events with a null
    ``workspace_id`` (session lifecycle, personal AI credentials) are visible
    only to ``actor_user_id``.  Migration 0009 enforces the same rule with
    forced PostgreSQL RLS.
    """

    __tablename__ = "audit_logs"

    id = _uuid_primary_key()
    public_id = _public_id()
    workspace_id = _workspace_id(nullable=True)
    actor_user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    action = Column(String, nullable=False, index=True)
    target_type = Column(String, nullable=True)
    target_id = Column(String, nullable=True)
    event_metadata = Column("metadata", JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)


class JobRun(Base):
    """Last successful completion of each recurring operational job."""

    __tablename__ = "job_runs"

    id = _uuid_primary_key()
    job_name = Column(String, nullable=False, unique=True, index=True)
    last_success_at = Column(DateTime(timezone=True), nullable=False)
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class UsageCounter(Base):
    __tablename__ = "usage_counters"
    __table_args__ = (
        UniqueConstraint("workspace_id", "metric", "period_start", name="uq_usage_counter_period"),
        UniqueConstraint("workspace_id", "id", name="uq_usage_counter_workspace_id"),
        CheckConstraint("used >= 0", name="ck_usage_counter_nonnegative"),
        CheckConstraint("period_end > period_start", name="ck_usage_counter_period_order"),
    )

    id = _uuid_primary_key()
    workspace_id = _workspace_id()
    metric = Column(String, nullable=False, index=True)
    period_start = Column(DateTime(timezone=True), nullable=False)
    period_end = Column(DateTime(timezone=True), nullable=False)
    used = Column(Integer, nullable=False, default=0, server_default="0")
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class RateLimitBucket(Base):
    """Global, non-tenant fixed-window rate-limit state -- one row per
    (rule, identity, window). Deliberately outside RLS: see job_runs above
    and docs/security/tenant-isolation-matrix.md's "Non-tenant
    infrastructure tables" section. `key` is an opaque HMAC-SHA256 digest
    (rate_limit.py) -- never a raw IP or workspace id."""

    __tablename__ = "rate_limit_buckets"
    __table_args__ = (
        CheckConstraint("count >= 0", name="ck_rate_limit_bucket_nonnegative"),
    )

    key = Column(String(64), primary_key=True)
    count = Column(Integer, nullable=False, default=0, server_default="0")
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)


class TrialGrant(Base):
    """The free Pro trial of one workspace (backend/trials.py is the only
    module that writes it). Tenant table with forced RLS. `ended_reason` is
    set only when the trial was cut short (broker check); a trial that simply
    ran out has it NULL and `ends_at` in the past."""

    __tablename__ = "trial_grants"
    __table_args__ = (
        CheckConstraint("ends_at > started_at", name="ck_trial_period_order"),
    )

    id = _uuid_primary_key()
    public_id = _public_id()
    workspace_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    started_at = Column(DateTime(timezone=True), nullable=False)
    ends_at = Column(DateTime(timezone=True), nullable=False, index=True)
    ended_reason = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class TrialIdentity(Base):
    """Global, non-tenant: HMAC of a canonical e-mail that already had a trial.
    Survives account deletion on purpose (one trial per mailbox, ever); purged
    after 90 days. Never holds a raw e-mail."""

    __tablename__ = "trial_identities"

    fingerprint = Column(String(64), primary_key=True)
    granted_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)


class TrialIpMark(Base):
    """Global, non-tenant: one row per trial granted from a client IP (HMAC,
    never the raw address). Counted over 30 days, then purged."""

    __tablename__ = "trial_ip_marks"

    id = _uuid_primary_key()
    ip_fingerprint = Column(String(64), nullable=False, index=True)
    granted_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)


class TrialBrokerMark(Base):
    """Global, non-tenant: a broker account (or imported-history) fingerprint
    seen during a trial. `workspace_id` becomes NULL when that workspace is
    deleted. Written by the broker check; purged after 90 days."""

    __tablename__ = "trial_broker_marks"

    fingerprint = Column(String(64), primary_key=True)
    kind = Column(String(16), nullable=False)
    workspace_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    first_seen_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)


REFERRAL_STATUSES = ("pending", "qualified", "rewarded", "rejected", "revoked")
REFERRAL_REWARD_KINDS = ("pro_grant", "stripe_credit")
# stripe_credit: earned -> applied -> consumed (or revoked / revoked_late);
# pro_grant: granted (or revoked / revoked_late). `revoked_late` = the invitee's
# money went back after the benefit was already used up, so it is kept.
REFERRAL_REWARD_STATUSES = (
    "earned", "granted", "applied", "consumed", "revoked", "revoked_late",
)


class ReferralCode(Base):
    """Global, non-tenant: the opaque referral code of one user (referral
    program, `backend/referrals.py` is the only module that writes it). Only
    the keyed hash of the code is stored (`code_hash`, looked up when someone
    registers); the code itself is re-derived from the user id and a secret key
    when its owner asks for it, so neither the e-mail nor the user id appears
    in it. `email_fingerprint` and `ip_fingerprint` are HMACs (never the raw
    values) used by the abuse guards; the IP one is dropped after 30 days."""

    __tablename__ = "referral_codes"

    id = _uuid_primary_key()
    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    workspace_id = _workspace_id()
    code_hash = Column(String(64), nullable=False, unique=True, index=True)
    email_fingerprint = Column(String(64), nullable=True)
    ip_fingerprint = Column(String(64), nullable=True)
    ip_seen_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class Referral(Base):
    """Global, non-tenant: one invited user and what became of the invitation.
    Spans two workspaces, so it is reached only through backend code and holds
    user ids and status, no portfolio data. `referred_*` become NULL when the
    invited account is deleted (the row stays, so the yearly reward cap cannot
    be reset by deleting accounts); everything goes when the referrer goes."""

    __tablename__ = "referrals"
    __table_args__ = (
        CheckConstraint(
            "status IN (" + ", ".join(f"'{status}'" for status in REFERRAL_STATUSES) + ")",
            name="ck_referral_status",
        ),
        CheckConstraint(
            "referred_user_id IS NULL OR referrer_user_id <> referred_user_id",
            name="ck_referral_not_self",
        ),
    )

    id = _uuid_primary_key()
    public_id = _public_id()
    referrer_user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    referrer_workspace_id = _workspace_id()
    referred_user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )
    referred_workspace_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="SET NULL"),
        nullable=True,
        unique=True,
    )
    status = Column(String, nullable=False, default="pending", server_default="pending", index=True)
    reason = Column(String, nullable=True)
    ip_fingerprint = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    qualified_at = Column(DateTime(timezone=True), nullable=True)
    rewarded_at = Column(DateTime(timezone=True), nullable=True)
    rejected_at = Column(DateTime(timezone=True), nullable=True)
    # Set when the invitee got their money back (`status` = 'revoked', `reason`
    # says how). `rewarded_at` stays, so a revoked reward still uses up its slot
    # of the yearly cap.
    revoked_at = Column(DateTime(timezone=True), nullable=True)


class ReferralReward(Base):
    """Global, non-tenant: the reward a referrer earned for one referral (at
    most one per referral). `pro_grant` is a Portfyl-owned Pro entitlement of
    `workspace_id` until `grant_expires_at`; `stripe_credit` is only recorded
    (`earned`) and applied to Stripe, if ever, by a later, separately switched
    step."""

    __tablename__ = "referral_rewards"
    __table_args__ = (
        CheckConstraint(
            "reward_kind IN (" + ", ".join(f"'{kind}'" for kind in REFERRAL_REWARD_KINDS) + ")",
            name="ck_referral_reward_kind",
        ),
        CheckConstraint(
            "status IN (" + ", ".join(f"'{status}'" for status in REFERRAL_REWARD_STATUSES) + ")",
            name="ck_referral_reward_status",
        ),
        CheckConstraint(
            "reward_kind <> 'pro_grant' OR grant_expires_at IS NOT NULL",
            name="ck_referral_reward_grant_end",
        ),
    )

    id = _uuid_primary_key()
    referral_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("referrals.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    workspace_id = _workspace_id()
    reward_kind = Column(String, nullable=False)
    status = Column(String, nullable=False, default="earned", server_default="earned", index=True)
    earned_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    granted_at = Column(DateTime(timezone=True), nullable=True)
    applied_at = Column(DateTime(timezone=True), nullable=True)
    grant_expires_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    # The Stripe credit: the referrer's subscription it was put on, the Stripe
    # discount id that carries it, and how often the application was tried
    # (part of the Stripe idempotency key).
    stripe_subscription_id = Column(String, nullable=True)
    stripe_discount_id = Column(String, nullable=True)
    apply_attempts = Column(Integer, nullable=False, default=0, server_default="0")
    consumed_at = Column(DateTime(timezone=True), nullable=True)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    # The referrer-side bookkeeping of a revocation (the Stripe discount taken
    # off, the audit event) is done; NULL while it is still owed.
    revocation_settled_at = Column(DateTime(timezone=True), nullable=True)


class UsageReservation(Base):
    __tablename__ = "usage_reservations"
    __table_args__ = (
        UniqueConstraint("workspace_id", "metric", "idempotency_key", name="uq_usage_reservation_idempotency"),
        ForeignKeyConstraint(
            ["workspace_id", "counter_id"],
            ["usage_counters.workspace_id", "usage_counters.id"],
            name="fk_usage_reservation_workspace_counter",
            ondelete="RESTRICT",
        ),
        CheckConstraint("amount > 0", name="ck_usage_reservation_positive"),
        CheckConstraint("status IN ('reserved', 'finalized', 'released')", name="ck_usage_reservation_status"),
    )

    id = _uuid_primary_key()
    public_id = _public_id()
    workspace_id = _workspace_id()
    counter_id = Column(Uuid(as_uuid=True), nullable=False, index=True)
    metric = Column(String, nullable=False, index=True)
    idempotency_key = Column(String(255), nullable=False)
    amount = Column(Integer, nullable=False)
    status = Column(String, nullable=False, default="reserved", server_default="reserved")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    finalized_at = Column(DateTime(timezone=True), nullable=True)


class NotificationOutbox(Base):
    __tablename__ = "notification_outbox"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'sending', 'sent', 'failed')", name="ck_notification_outbox_status"),
        CheckConstraint("attempts >= 0", name="ck_notification_outbox_attempts"),
    )

    id = _uuid_primary_key()
    public_id = _public_id()
    workspace_id = _workspace_id()
    user_id = Column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    kind = Column(String, nullable=False, index=True)
    deduplication_key = Column(String, nullable=False, unique=True)
    payload = Column(JSON, nullable=False, default=dict)
    status = Column(String, nullable=False, default="pending", server_default="pending", index=True)
    attempts = Column(Integer, nullable=False, default=0, server_default="0")
    next_attempt_at = Column(DateTime(timezone=True), nullable=True, index=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class BillingCustomer(Base):
    """The one Stripe Customer that pays for a workspace (cloud only)."""

    __tablename__ = "billing_customers"

    id = _uuid_primary_key()
    workspace_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    stripe_customer_id = Column(String, nullable=False, unique=True, index=True)
    # App language and e-mail address of the owner's last billing action; the
    # "payment failed" e-mail, sent from a webhook (no browser, no user under
    # RLS), is written in and sent to them. NULL language means English.
    notice_lang = Column(String(8), nullable=True)
    notice_email = Column(String(320), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


SUBSCRIPTION_STATUSES = (
    "incomplete",
    "incomplete_expired",
    "trialing",
    "active",
    "past_due",
    "canceled",
    "unpaid",
    "paused",
)


class Subscription(Base):
    """Local projection of a Stripe Subscription. Stripe stays canonical:
    rows are only ever written from a Subscription retrieved from the Stripe
    API, never from browser input or an unverified event payload."""

    __tablename__ = "subscriptions"
    __table_args__ = (
        CheckConstraint("plan IN ('investor', 'pro')", name="ck_subscription_plan"),
        CheckConstraint(
            "scheduled_plan IS NULL OR scheduled_plan IN ('investor', 'pro')",
            name="ck_subscription_scheduled_plan",
        ),
        CheckConstraint(
            "status IN (" + ", ".join(f"'{status}'" for status in SUBSCRIPTION_STATUSES) + ")",
            name="ck_subscription_status",
        ),
        # At most one subscription per workspace that has not ended.
        Index(
            "uq_subscription_live_workspace",
            "workspace_id",
            unique=True,
            postgresql_where=text("ended_at IS NULL"),
            sqlite_where=text("ended_at IS NULL"),
        ),
    )

    id = _uuid_primary_key()
    public_id = _public_id()
    workspace_id = _workspace_id()
    stripe_subscription_id = Column(String, nullable=False, unique=True, index=True)
    stripe_customer_id = Column(String, nullable=False)
    stripe_price_id = Column(String, nullable=False)
    plan = Column(String, nullable=False)
    status = Column(String, nullable=False)
    current_period_end = Column(DateTime(timezone=True), nullable=True)
    cancel_at_period_end = Column(Boolean, nullable=False, default=False, server_default="false")
    # A plan change booked through a Stripe subscription schedule: the current
    # plan runs to the end of the paid period, then `scheduled_plan` starts.
    scheduled_plan = Column(String, nullable=True)
    scheduled_change_at = Column(DateTime(timezone=True), nullable=True)
    grace_ends_at = Column(DateTime(timezone=True), nullable=True)
    # Set once the "payment failed" e-mail went out for the current past_due
    # episode; cleared when the subscription is paid again.
    past_due_notified_at = Column(DateTime(timezone=True), nullable=True)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class StripeEvent(Base):
    """Global, non-tenant webhook receipt log: deduplicates Stripe's
    at-least-once deliveries and records what happened to each event. Holds
    no payload and no customer data, only Stripe ids. Outside RLS like
    job_runs (see docs/security/tenant-isolation-matrix.md)."""

    __tablename__ = "stripe_events"
    __table_args__ = (
        CheckConstraint(
            "status IN ('received', 'processed', 'ignored', 'failed', 'quarantined')",
            name="ck_stripe_event_status",
        ),
        CheckConstraint("attempts >= 0", name="ck_stripe_event_attempts"),
    )

    id = _uuid_primary_key()
    stripe_event_id = Column(String, nullable=False, unique=True, index=True)
    event_type = Column(String, nullable=False)
    object_id = Column(String, nullable=True)
    status = Column(String, nullable=False, default="received", server_default="received")
    attempts = Column(Integer, nullable=False, default=0, server_default="0")
    last_error = Column(String, nullable=True)
    received_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)


class ErasureRecord(Base):
    """Global, non-tenant record that a workspace was erased. Holds only random
    UUIDs and a Stripe customer id, never an e-mail or portfolio data, and sits
    outside RLS like stripe_events (see docs/security/tenant-isolation-matrix.md).
    It survives the erasure so a backup restore can repeat the deletion, and so
    the Stripe customer can still be deleted after the workspace is gone. No
    foreign key: the workspace row it describes no longer exists."""

    __tablename__ = "erasure_records"

    id = _uuid_primary_key()
    workspace_id = Column(Uuid(as_uuid=True), nullable=False, index=True)
    user_id = Column(Uuid(as_uuid=True), nullable=True)
    stripe_customer_id = Column(String, nullable=True)
    stripe_customer_deleted_at = Column(DateTime(timezone=True), nullable=True)
    stripe_attempts = Column(Integer, nullable=False, default=0, server_default="0")
    erased_at = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True,
    )


class LegalEvidence(Base):
    """Global proof of a terms acceptance, a withdrawal or a refund, kept after
    the account is erased (burden of proof for the consumer contract; the
    privacy policy states the periods).

    Outside RLS and without foreign keys, like `erasure_records`: the user and
    workspace it describes are gone by the time it matters. It holds no e-mail,
    name or portfolio data: `subject_ref` is an HMAC of the user id
    (`trials.keyed_hash("legal_evidence", ...)`) and `payload` carries only
    versions, amounts, currency and Stripe ids. While the account exists a
    `terms_accepted` row has `expires_at` NULL (the clock has not started); the
    erasure sets it. `withdrawal` and `refund` rows expire three years after
    they were written."""

    __tablename__ = "legal_evidence"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('terms_accepted', 'withdrawal', 'refund')",
            name="ck_legal_evidence_kind",
        ),
        Index("ix_legal_evidence_subject_kind", "subject_ref", "kind"),
        Index("ix_legal_evidence_expires_at", "expires_at"),
    )

    id = _uuid_primary_key()
    kind = Column(String, nullable=False)
    subject_ref = Column(String, nullable=False)
    stripe_ref = Column(String, nullable=True)
    payload = Column(
        JSON().with_variant(JSONB(), "postgresql"), nullable=False, default=dict
    )
    paid = Column(Boolean, nullable=False, default=False, server_default="false")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)


# Transitional import compatibility until Task 7 replaces key-only settings
# callers with explicit user/workspace-scoped helpers. No app_settings table is
# mapped or created.
AppSetting = WorkspaceSetting


class DataMigrationRun(Base):
    __tablename__ = "data_migration_runs"

    id = _uuid_primary_key()
    source_fingerprint = Column(String(64), nullable=False, unique=True, index=True)
    workspace_id = _workspace_id()
    owner_email = Column(String, nullable=False)
    status = Column(String, nullable=False, index=True)
    table_counts = Column(JSON, nullable=False, default=dict)
    control_totals = Column(JSON, nullable=False, default=dict)
    validation_report = Column(JSON, nullable=False, default=dict)
    started_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)


class Portfolio(Base):
    __tablename__ = "portfolios"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_portfolio_workspace_id"),
        UniqueConstraint("workspace_id", "name", name="uq_portfolio_workspace_name"),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    name = Column(String, nullable=False)
    color = Column(String, nullable=True)
    is_default = Column(Boolean, default=False)
    t212_csv_covered_through = Column(DateTime(timezone=True), nullable=True)
    # HMAC identity of the upstream T212 account. It survives disconnect so a
    # different account can never be attached to an existing ledger.
    t212_account_fingerprint = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_transaction_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_transaction_workspace_portfolio",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    ticker = Column(String, index=True, nullable=True)
    name = Column(String, nullable=True)
    type = Column(String, nullable=False)
    shares = Column(Float, nullable=False)
    shares_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    price = Column(Float, nullable=False)
    price_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    amount = Column(Float, nullable=True)
    amount_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    currency = Column(String, default="USD")
    cash_amount = Column(Float, nullable=True)
    cash_amount_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    cash_currency = Column(String, nullable=True)
    date = Column(Date, nullable=False)
    notes = Column(String, nullable=True)
    source = Column(String, nullable=True)
    fx_to_czk = Column(Float, nullable=True)
    fx_to_czk_num = Column(Numeric(24, 12), nullable=True)  # wave-1 shadow, see money_numeric.py
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # Durable provider provenance (T212 snapshot-first sync plan, 2026-09-20,
    # §4.4), populated only by t212_sync.finalize_run -- NULL for every
    # legacy CSV/API/manual row. `source_event_id`/`source_event_stream`
    # identify the staged BrokerSyncEvent this row was finalized from
    # (migration 0016's partial unique index on
    # (workspace_id, portfolio_id, source, source_event_stream,
    # source_event_id) makes re-finalizing the same event a no-op rather than
    # a duplicate row). `executed_at` is the shared chronological ordering
    # key's input (see transaction_ordering.py) for ledger calculations and
    # recent-activity presentation.
    source_event_id = Column(String, nullable=True)
    source_event_stream = Column(String, nullable=True)
    source_account_fingerprint = Column(String(64), nullable=True)
    source_credential_generation = Column(Integer, nullable=True)
    source_instrument_id = Column(String, nullable=True)
    # T212 fill.type ("TRADE", "STOCK_SPLIT", "STOCK_DISTRIBUTION", ...) when
    # known -- lets a future corporate-action increment (plan §6.2) tell a
    # provider-labelled corporate-action fill apart from real user trading
    # without re-deriving it. finalize_run only ever imports "TRADE" fills as
    # of this increment; any other value sends the run to `needs_review`.
    source_fill_type = Column(String, nullable=True)
    executed_at = Column(DateTime(timezone=True), nullable=True)
    source_payload_hash = Column(String, nullable=True)
    source_mapper_version = Column(String, nullable=True)


class Watchlist(Base):
    __tablename__ = "watchlists"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_watchlist_workspace_id"),
        UniqueConstraint("workspace_id", "name", name="uq_watchlist_workspace_name"),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    name = Column(String, nullable=False)
    color = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class WatchlistItem(Base):
    __tablename__ = "watchlist_items"
    __table_args__ = (
        UniqueConstraint("workspace_id", "watchlist_id", "ticker", name="uq_watchlist_item_ticker"),
        ForeignKeyConstraint(
            ["workspace_id", "watchlist_id"],
            ["watchlists.workspace_id", "watchlists.id"],
            name="fk_watchlist_item_workspace_watchlist",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    watchlist_id = Column(Integer, nullable=False, index=True)
    ticker = Column(String, nullable=False, index=True)
    note = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Benchmark(Base):
    __tablename__ = "benchmarks"
    __table_args__ = (
        UniqueConstraint("workspace_id", "id", name="uq_benchmark_workspace_id"),
        UniqueConstraint("workspace_id", "portfolio_id", "name", name="uq_benchmark_workspace_portfolio_name"),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_benchmark_workspace_portfolio",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "(is_preset IS TRUE AND workspace_id IS NULL AND portfolio_id IS NULL) "
            "OR (is_preset IS FALSE AND workspace_id IS NOT NULL AND portfolio_id IS NOT NULL)",
            name="ck_benchmark_preset_scope",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id(nullable=True)
    portfolio_id = Column(Integer, nullable=True, index=True)
    name = Column(String, nullable=False)
    kind = Column(String, nullable=False)
    ticker = Column(String, nullable=True)
    is_default = Column(Boolean, default=False, index=True)
    is_preset = Column(Boolean, nullable=False, default=False, server_default="false")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class BenchmarkComponent(Base):
    __tablename__ = "benchmark_components"
    __table_args__ = (
        UniqueConstraint("workspace_id", "benchmark_id", "ticker", name="uq_benchmark_component_ticker"),
        ForeignKeyConstraint(
            ["workspace_id", "benchmark_id"],
            ["benchmarks.workspace_id", "benchmarks.id"],
            name="fk_benchmark_component_workspace_benchmark",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id(nullable=True)
    benchmark_id = Column(Integer, ForeignKey("benchmarks.id", ondelete="CASCADE"), nullable=False, index=True)
    ticker = Column(String, nullable=False)
    weight = Column(Float, nullable=False)


class BrokerConnection(Base):
    __tablename__ = "broker_connections"
    __table_args__ = (
        UniqueConstraint("workspace_id", "broker", "portfolio_id", name="uq_broker_workspace_portfolio"),
        # Referenced by BrokerSyncRun's composite (workspace_id, connection_id)
        # FK (T212 snapshot-first sync plan, Task 3) -- Postgres requires a
        # real unique constraint on the exact target column tuple, `id` being
        # already unique as the primary key is not enough.
        UniqueConstraint("workspace_id", "id", name="uq_broker_connection_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_broker_connection_workspace_portfolio",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    broker = Column(String, nullable=False)
    api_key_ciphertext = Column(LargeBinary, nullable=False)
    api_key_key_version = Column(String, nullable=False)
    api_secret_ciphertext = Column(LargeBinary, nullable=True)
    api_secret_key_version = Column(String, nullable=True)
    environment = Column(String, default="live")
    auto_sync = Column(Boolean, default=False)
    last_synced_at = Column(DateTime(timezone=True), nullable=True)
    # Records a successful positions fetch even when it returns no open
    # positions, so an empty snapshot remains distinct from never fetched.
    positions_snapshot_at = Column(DateTime(timezone=True), nullable=True)
    account_fingerprint = Column(String(64), nullable=True)
    t212_csv_covered_through = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # Dead-letter state: jobs.broker_autosync_pass increments consecutive_failures
    # on every failed pass and resets it on the next success. At
    # BROKER_AUTOSYNC_FAILURE_THRESHOLD it flips auto_sync off and
    # needs_attention on rather than retrying forever silently -- re-enabling
    # auto_sync through the normal update endpoints clears both.
    consecutive_failures = Column(Integer, nullable=False, default=0, server_default="0")
    needs_attention = Column(Boolean, nullable=False, default=False, server_default="false")
    last_error = Column(String, nullable=True)
    # T212 snapshot-first sync plan (2026-09-20), §4.1/§5.1: incremented on
    # every credential rotation (including re-entering the same credentials),
    # never on ordinary sync. A BrokerSyncRun copies the generation at
    # creation time; a worker must not commit progress for a run whose
    # generation is behind the connection's current one -- that run belongs
    # to superseded credentials and is fenced out (see t212_sync.claim_lease).
    credential_generation = Column(Integer, nullable=False, default=1, server_default="1")

    # T212 corporate-actions/incremental-sync plan (2026-09-24), Task C1:
    # per-stream history coverage. `history_complete_at` is set by a completed
    # initial/audit run; each frontier is that stream's newest finalized
    # provider event (timestamp, then id as tie-break) and only ever moves
    # forward. `last_full_audit_at` drives the 30-day audit (Task C3).
    history_complete_at = Column(DateTime(timezone=True), nullable=True)
    orders_frontier_at = Column(DateTime(timezone=True), nullable=True)
    orders_frontier_event_id = Column(String, nullable=True)
    dividends_frontier_at = Column(DateTime(timezone=True), nullable=True)
    dividends_frontier_event_id = Column(String, nullable=True)
    # Cash-transaction stream (plan 2026-10-03). A connection whose history was
    # read before this stream existed has no cash frontier, so its next run
    # walks the whole cash history once.
    cash_frontier_at = Column(DateTime(timezone=True), nullable=True)
    cash_frontier_event_id = Column(String, nullable=True)
    last_full_audit_at = Column(DateTime(timezone=True), nullable=True)

    def clear_history_coverage(self) -> None:
        """Forget all history coverage. Called whenever the ledger rows the
        frontiers vouch for are deleted (clear-all, CSV replace), so the next
        sync walks the whole history again instead of stopping early."""
        self.history_complete_at = None
        self.orders_frontier_at = None
        self.orders_frontier_event_id = None
        self.dividends_frontier_at = None
        self.dividends_frontier_event_id = None
        self.cash_frontier_at = None
        self.cash_frontier_event_id = None
        self.last_full_audit_at = None

    # `api_key`/`api_secret` are transparent encrypt-on-set/decrypt-on-get
    # properties over the ciphertext columns above -- every existing call
    # site (constructor kwargs, `conn.api_key`, `connection.api_key = ...`)
    # keeps working unchanged. The one thing this can't support is a SQL-
    # level filter like `BrokerConnection.api_key == value`, since ciphertext
    # is never equal across two encryptions of the same plaintext; compare
    # decrypted values in Python instead (see routers/broker.py's clash
    # check).
    @property
    def api_key(self) -> str:
        return get_secret_cipher().decrypt(
            EncryptedValue(self.api_key_ciphertext, self.api_key_key_version)
        )

    @api_key.setter
    def api_key(self, value: str) -> None:
        encrypted = get_secret_cipher().encrypt(value)
        self.api_key_ciphertext = encrypted.ciphertext
        self.api_key_key_version = encrypted.key_version

    @property
    def api_secret(self) -> str | None:
        if not self.api_secret_ciphertext:
            return None
        return get_secret_cipher().decrypt(
            EncryptedValue(self.api_secret_ciphertext, self.api_secret_key_version)
        )

    @api_secret.setter
    def api_secret(self, value: str | None) -> None:
        if not value:
            self.api_secret_ciphertext = None
            self.api_secret_key_version = None
            return
        encrypted = get_secret_cipher().encrypt(value)
        self.api_secret_ciphertext = encrypted.ciphertext
        self.api_secret_key_version = encrypted.key_version


class OptionsTrade(Base):
    __tablename__ = "options_trades"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id", "portfolio_id", "underlying", "strike", "expiry", "put_call",
            "open_date", "quantity", "open_price", name="uq_options_dedup",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_options_trade_workspace_portfolio",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    underlying = Column(String, nullable=False, index=True)
    strike = Column(Float, nullable=False)
    strike_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    expiry = Column(Date, nullable=False)
    put_call = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False)
    open_price = Column(Float, nullable=False)
    open_price_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    close_price = Column(Float, nullable=True)
    close_price_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    open_date = Column(Date, nullable=False)
    close_date = Column(Date, nullable=True)
    status = Column(String, nullable=False, default="closed")
    multiplier = Column(Integer, default=100)
    currency = Column(String, default="USD")
    pnl = Column(Float, nullable=True)
    pnl_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    commission = Column(Float, nullable=True, default=0.0)
    commission_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    source = Column(String, nullable=True)
    fx_to_czk = Column(Float, nullable=True)
    fx_to_czk_num = Column(Numeric(24, 12), nullable=True)  # wave-1 shadow, see money_numeric.py
    notes = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class BrokerBalance(Base):
    __tablename__ = "broker_balances"
    __table_args__ = (
        UniqueConstraint("workspace_id", "broker", "portfolio_id", name="uq_balance_workspace_portfolio"),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_broker_balance_workspace_portfolio",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    broker = Column(String, nullable=False)
    base_currency = Column(String, nullable=True)
    cash = Column(Float, nullable=True)
    cash_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    stock = Column(Float, nullable=True)
    stock_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    options_value = Column(Float, nullable=True)
    options_value_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    net_liquidation = Column(Float, nullable=True)
    net_liquidation_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    cash_by_currency = Column(String, nullable=True)
    # Snapshot-first sync plan (2026-09-20), §4.1: the three components behind
    # `cash` and the two behind `stock`'s unrealized P/L, persisted explicitly
    # so a future consumer doesn't have to re-derive them from the blended
    # totals. `broker_realized_pnl` is reconciliation-only provenance -- it
    # must never substitute for Portfyl's own FIFO realized P/L.
    cash_available = Column(Float, nullable=True)
    cash_available_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    cash_in_pies = Column(Float, nullable=True)
    cash_in_pies_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    cash_reserved = Column(Float, nullable=True)
    cash_reserved_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    stock_total_cost = Column(Float, nullable=True)
    stock_total_cost_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    stock_unrealized_pnl = Column(Float, nullable=True)
    stock_unrealized_pnl_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    broker_realized_pnl = Column(Float, nullable=True)
    broker_realized_pnl_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    as_of = Column(Date, nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class BrokerPosition(Base):
    """Current broker-reported open position snapshot (T212 snapshot-first
    sync plan, 2026-09-20, §4.1). Replaced atomically on every successful
    positions fetch -- a failed fetch leaves the previous snapshot in place,
    and a successful empty response clears it. This is a current-value
    surface only; it never substitutes for the transaction ledger in
    historical performance, FIFO, or tax calculations (see broker_cash.py and
    the plan's §2 data contract)."""

    __tablename__ = "broker_positions"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id", "broker", "portfolio_id", "provider_ticker",
            name="uq_broker_position_instrument",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_broker_position_workspace_portfolio",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    broker = Column(String, nullable=False)
    # Raw provider instrument identity (e.g. T212's "AAPL_US_EQ") and the
    # normalized Portfyl ticker derived from it (routers.broker's
    # _normalize_t212_ticker). Provider identity is the dedup/replace key;
    # the normalized ticker is what the rest of the app matches against.
    provider_ticker = Column(String, nullable=False)
    ticker = Column(String, nullable=False, index=True)
    name = Column(String, nullable=True)
    currency = Column(String, nullable=True)
    quantity = Column(Float, nullable=False)
    quantity_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    pie_quantity = Column(Float, nullable=True)
    pie_quantity_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    avg_price = Column(Float, nullable=False)
    avg_price_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    current_price = Column(Float, nullable=True)
    current_price_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    # T212 `/equity/positions` account-currency profit/loss fields --
    # provenance only, kept alongside the instrument-currency price fields
    # above rather than folded into a converted total at write time.
    ppl = Column(Float, nullable=True)
    ppl_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    fx_ppl = Column(Float, nullable=True)
    fx_ppl_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    initial_fill_date = Column(DateTime(timezone=True), nullable=True)
    as_of = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class BrokerSyncRun(Base):
    """A resumable order/dividend history backfill (T212 snapshot-first sync
    plan, 2026-09-20, Task 3). Progress is durable per stream
    (`*_next_page_path`/`*_complete`/`*_loaded`) so a run survives a browser
    close or a Cloud Run restart -- `jobs.broker_backfill_pass` is the only
    thing that advances a foreground-created run (see t212_sync.advance_run).
    `finalizing` means every required page is staged in BrokerSyncEvent;
    `completed` is written atomically with the finalized ledger rows and the
    connection's last_synced_at timestamp."""

    __tablename__ = "broker_sync_runs"
    __table_args__ = (
        # Referenced by BrokerSyncEvent's composite (workspace_id, run_id) FK.
        UniqueConstraint("workspace_id", "id", name="uq_broker_sync_run_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_broker_sync_run_workspace_portfolio",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "connection_id"],
            ["broker_connections.workspace_id", "broker_connections.id"],
            name="fk_broker_sync_run_workspace_connection",
            ondelete="CASCADE",
        ),
        CheckConstraint("mode IN ('initial', 'incremental', 'audit')", name="ck_broker_sync_run_mode"),
        CheckConstraint(
            "state IN ('pending','fetching','waiting_rate_limit','finalizing',"
            "'completed','needs_review','failed','cancelled')",
            name="ck_broker_sync_run_state",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    connection_id = Column(Integer, nullable=False, index=True)
    broker = Column(String, nullable=False)
    account_fingerprint = Column(String(64), nullable=True)
    # Copied from BrokerConnection.credential_generation at creation and never
    # updated -- a stale-generation run is fenced out by t212_sync.claim_lease
    # rather than silently continuing under superseded credentials.
    credential_generation = Column(Integer, nullable=False)
    mode = Column(String, nullable=False, default="incremental", server_default="incremental")
    state = Column(String, nullable=False, default="pending", server_default="pending")

    orders_next_page_path = Column(String, nullable=True)
    orders_complete = Column(Boolean, nullable=False, default=False, server_default="false")
    orders_loaded = Column(Integer, nullable=False, default=0, server_default="0")
    orders_rate_limit_reset_at = Column(DateTime(timezone=True), nullable=True)

    dividends_next_page_path = Column(String, nullable=True)
    dividends_complete = Column(Boolean, nullable=False, default=False, server_default="false")
    dividends_loaded = Column(Integer, nullable=False, default=0, server_default="0")
    dividends_rate_limit_reset_at = Column(DateTime(timezone=True), nullable=True)

    cash_next_page_path = Column(String, nullable=True)
    cash_complete = Column(Boolean, nullable=False, default=False, server_default="false")
    cash_loaded = Column(Integer, nullable=False, default=0, server_default="0")
    cash_rate_limit_reset_at = Column(DateTime(timezone=True), nullable=True)

    # Incremental stop-rule state (plan 2026-09-24, Task C2): consecutive
    # fully-known pages past the connection's frontier, and the oldest event
    # timestamp of the last page seen (for the newest-first ordering check).
    orders_known_streak = Column(Integer, nullable=False, default=0, server_default="0")
    orders_last_page_oldest_at = Column(DateTime(timezone=True), nullable=True)
    dividends_known_streak = Column(Integer, nullable=False, default=0, server_default="0")
    dividends_last_page_oldest_at = Column(DateTime(timezone=True), nullable=True)
    cash_known_streak = Column(Integer, nullable=False, default=0, server_default="0")
    cash_last_page_oldest_at = Column(DateTime(timezone=True), nullable=True)

    # Short-lived worker lease (plan §4.2): the foreground request and the
    # minutely broker_backfill job share the same claim function
    # (t212_sync.claim_lease) so at most one of them advances a run at a
    # time; an expired lease is recoverable by the next claimer.
    lease_token = Column(Uuid(as_uuid=True), nullable=True)
    lease_expires_at = Column(DateTime(timezone=True), nullable=True)

    started_at = Column(DateTime(timezone=True), server_default=func.now())
    last_progress_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(String, nullable=True)
    # Bounded, payload-free summary of why a run ended in needs_review
    # (fill type, normalized ticker, date). Never the raw provider payload.
    review_details = Column(JSON, nullable=True)
    retry_count = Column(Integer, nullable=False, default=0, server_default="0")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class BrokerSyncEvent(Base):
    """One staged raw provider event (order fill or dividend) belonging to a
    BrokerSyncRun (T212 snapshot-first sync plan, Task 3, §4.3). Transient
    operational data -- excluded from workspace export, cascades with its run
    or portfolio, never logged. Re-reading and re-staging an already-known
    page is harmless: the unique key dedups within one run."""

    __tablename__ = "broker_sync_events"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id", "run_id", "stream", "provider_event_id",
            name="uq_broker_sync_event_run_stream_identity",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_broker_sync_event_workspace_portfolio",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "run_id"],
            ["broker_sync_runs.workspace_id", "broker_sync_runs.id"],
            name="fk_broker_sync_event_workspace_run",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "stream IN ('orders', 'dividends', 'cash')", name="ck_broker_sync_event_stream",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    run_id = Column(Integer, nullable=False, index=True)
    broker = Column(String, nullable=False)
    account_fingerprint = Column(String(64), nullable=True)
    stream = Column(String, nullable=False)
    provider_event_id = Column(String, nullable=False)
    provider_timestamp = Column(DateTime(timezone=True), nullable=True)
    raw_payload = Column(JSON, nullable=False)
    received_at = Column(DateTime(timezone=True), server_default=func.now())


class BrokerCorporateAction(Base):
    """One provider-labelled corporate action (today only Trading 212
    STOCK_SPLIT) that Portfyl has recorded for a portfolio (plan 2026-09-24,
    Track B). `representation` says which single form changes quantities:
    normalized API trades ("api_normalized", applications below) or CSV
    split_open/split_close rows ("csv_rows", nothing applied). `run_id` is an
    audit integer only -- runs are purgeable operational data, so no FK."""

    __tablename__ = "broker_corporate_actions"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id", "portfolio_id", "account_fingerprint", "provider_instrument_id",
            "action_type", "effective_at", "provider_event_key",
            name="uq_broker_corporate_action_identity",
        ),
        UniqueConstraint("workspace_id", "id", name="uq_broker_corporate_action_workspace_id"),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_broker_corporate_action_workspace_portfolio",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "representation IN ('api_normalized', 'csv_rows')",
            name="ck_broker_corporate_action_representation",
        ),
        CheckConstraint(
            "ratio_numerator > 0 AND ratio_denominator > 0",
            name="ck_broker_corporate_action_ratio_positive",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    broker = Column(String, nullable=False)
    account_fingerprint = Column(String(64), nullable=False)
    provider_instrument_id = Column(String, nullable=False)
    ticker = Column(String, nullable=False)
    action_type = Column(String, nullable=False)
    effective_at = Column(DateTime(timezone=True), nullable=False)
    provider_event_key = Column(String, nullable=False)
    ratio_numerator = Column(Numeric(20, 10), nullable=False)
    ratio_denominator = Column(Numeric(20, 10), nullable=False)
    representation = Column(String, nullable=False)
    run_id = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class BrokerCorporateActionApplication(Base):
    """Records that one ledger Transaction was already adjusted for one
    BrokerCorporateAction, so a re-run never adjusts it twice. Keyed on the
    integer transaction id because CSV/legacy rows have no provider event id."""

    __tablename__ = "broker_corporate_action_applications"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id", "action_id", "transaction_id",
            name="uq_broker_corporate_action_application",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "action_id"],
            ["broker_corporate_actions.workspace_id", "broker_corporate_actions.id"],
            name="fk_broker_ca_application_workspace_action",
            ondelete="CASCADE",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "transaction_id"],
            ["transactions.workspace_id", "transactions.id"],
            name="fk_broker_ca_application_workspace_transaction",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    workspace_id = _workspace_id()
    action_id = Column(Integer, nullable=False, index=True)
    transaction_id = Column(Integer, nullable=False, index=True)
    shares_before = Column(Float, nullable=False)
    shares_before_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    price_before = Column(Float, nullable=False)
    price_before_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    shares_after = Column(Float, nullable=False)
    shares_after_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    price_after = Column(Float, nullable=False)
    price_after_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    applied_by_run_id = Column(Integer, nullable=True)
    applied_at = Column(DateTime(timezone=True), server_default=func.now())


class PolymarketPosition(Base):
    __tablename__ = "polymarket_positions"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id", "portfolio_id", "condition_id", "outcome", "asset_id",
            name="uq_poly_position",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_polymarket_position_workspace_portfolio",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    condition_id = Column(String, nullable=False, index=True)
    asset_id = Column(String, nullable=False)
    market_slug = Column(String, nullable=True)
    question = Column(String, nullable=False)
    outcome = Column(String, nullable=False)
    size = Column(Float, nullable=False)
    size_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    avg_price = Column(Float, nullable=False)
    avg_price_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    current_price = Column(Float, nullable=True)
    current_price_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    resolved_price = Column(Float, nullable=True)
    resolved_price_num = Column(Numeric(24, 10), nullable=True)  # wave-1 shadow, see money_numeric.py
    status = Column(String, nullable=False, default="open")
    pnl = Column(Float, nullable=True)
    pnl_num = Column(Numeric(24, 6), nullable=True)  # wave-1 shadow, see money_numeric.py
    source = Column(String, default="polymarket")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class DiscordWebhook(Base):
    __tablename__ = "discord_webhooks"
    __table_args__ = (
        UniqueConstraint("workspace_id", "portfolio_id", name="uq_discord_workspace_portfolio"),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_discord_webhook_workspace_portfolio",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    webhook_url_ciphertext = Column(LargeBinary, nullable=False)
    webhook_url_key_version = Column(String, nullable=False)
    notify_trades = Column(Boolean, default=True)
    notify_dividends = Column(Boolean, default=True)
    notify_milestones = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Transparent encrypt-on-set/decrypt-on-get, same rationale as
    # BrokerConnection.api_key/api_secret above.
    @property
    def webhook_url(self) -> str:
        return get_secret_cipher().decrypt(
            EncryptedValue(self.webhook_url_ciphertext, self.webhook_url_key_version)
        )

    @webhook_url.setter
    def webhook_url(self, value: str) -> None:
        encrypted = get_secret_cipher().encrypt(value)
        self.webhook_url_ciphertext = encrypted.ciphertext
        self.webhook_url_key_version = encrypted.key_version


class TradeNote(Base):
    __tablename__ = "trade_notes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["workspace_id", "transaction_id"],
            ["transactions.workspace_id", "transactions.id"],
            name="fk_trade_note_workspace_transaction",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    transaction_id = Column(Integer, nullable=False, unique=True, index=True)
    content = Column(String, nullable=False, default="")
    tags = Column(String, nullable=True)
    sentiment = Column(String, nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class CashInterestRate(Base):
    __tablename__ = "cash_interest_rates"
    __table_args__ = (
        UniqueConstraint("workspace_id", "portfolio_id", "currency", name="uq_cash_rate_workspace_currency"),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_cash_interest_rate_workspace_portfolio",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    currency = Column(String, nullable=False)
    annual_rate = Column(Float, nullable=False, default=0.0)
    enabled = Column(Boolean, nullable=False, default=False)
    start_date = Column(Date, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AllocationTarget(Base):
    """User-chosen target weight for one ticker in one portfolio (plan
    2026-10-10). A missing row means "no target"; a row with 0 is an explicit
    zero target. Replaced as a whole set by PUT /api/allocation-targets."""

    __tablename__ = "allocation_targets"
    __table_args__ = (
        UniqueConstraint("workspace_id", "portfolio_id", "ticker", name="uq_allocation_target_ticker"),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_allocation_target_workspace_portfolio",
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "target_pct >= 0 AND target_pct <= 100",
            name="ck_allocation_target_pct_range",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    ticker = Column(String(32), nullable=False)
    group_name = Column(String(40), nullable=True)
    target_pct = Column(Numeric(5, 2), nullable=False)
    display_order = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class BrokerRequest(Base):
    """A broker the user asked us to support ("notify me when my broker is
    supported", onboarding-flow plan Task 3). The name is free text typed by
    the user, stored whitespace-collapsed and always rendered as plain text.
    At most one row per workspace and case-insensitive name (see the index
    below), and at most MAX_PER_WORKSPACE rows per workspace (router)."""

    __tablename__ = "broker_requests"

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    broker_name = Column(String(60), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


Index(
    "uq_broker_requests_workspace_name",
    BrokerRequest.workspace_id,
    func.lower(BrokerRequest.broker_name),
    unique=True,
)


FEEDBACK_CATEGORIES = ("bug", "idea", "question", "other")
FEEDBACK_STATUSES = ("new", "seen", "planned", "done")
FEEDBACK_MESSAGE_MAX_LENGTH = 2000
FEEDBACK_PAGE_PATH_MAX_LENGTH = 200


class FeedbackMessage(Base):
    """A message typed into the in-app feedback form (roadmap W10, item 185).

    Tenant table with forced RLS. Free text from the user, so personal data:
    it is erased with the workspace (cascade) and with the user, and must be
    rendered as plain text only. `status` is changed by the operator, never by
    the tenant through the API."""

    __tablename__ = "feedback_messages"
    __table_args__ = (
        CheckConstraint(
            "category IN ('bug', 'idea', 'question', 'other')",
            name="ck_feedback_category",
        ),
        CheckConstraint(
            "length(message) BETWEEN 1 AND 2000",
            name="ck_feedback_message_length",
        ),
        CheckConstraint(
            "status IN ('new', 'seen', 'planned', 'done')",
            name="ck_feedback_status",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    user_id = Column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category = Column(String(16), nullable=False)
    message = Column(Text, nullable=False)
    page_path = Column(String(FEEDBACK_PAGE_PATH_MAX_LENGTH), nullable=True)
    status = Column(String(16), nullable=False, default="new", server_default="new")
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())


class DividendNotification(Base):
    __tablename__ = "dividend_notifications"
    __table_args__ = (
        UniqueConstraint(
            "workspace_id", "portfolio_id", "ticker", "ex_date",
            name="uq_dividend_notification_workspace",
        ),
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_dividend_notification_workspace_portfolio",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    ticker = Column(String, nullable=False)
    ex_date = Column(Date, nullable=False)
    sent_at = Column(DateTime(timezone=True), server_default=func.now())


class PriceAlert(Base):
    __tablename__ = "price_alerts"
    __table_args__ = (
        ForeignKeyConstraint(
            ["workspace_id", "portfolio_id"],
            ["portfolios.workspace_id", "portfolios.id"],
            name="fk_price_alert_workspace_portfolio",
            ondelete="CASCADE",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    public_id = _public_id()
    workspace_id = _workspace_id()
    portfolio_id = Column(Integer, nullable=False, index=True)
    ticker = Column(String, nullable=False, index=True)
    direction = Column(String, nullable=False)
    target_price = Column(Float, nullable=False)
    note = Column(String, nullable=True)
    enabled = Column(Boolean, nullable=False, default=True)
    status = Column(String, nullable=False, default="active", server_default="active")
    last_triggered_at = Column(DateTime(timezone=True), nullable=True)
    triggered_price = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# Money migration wave 1 (plan W4 item 82): fill every `<column>_num` shadow
# from its Float column on insert/update. Must run after all classes above.
import money_numeric  # noqa: E402  (imports models-free; needs the mappers to exist)

money_numeric.install_dual_write(Base)
