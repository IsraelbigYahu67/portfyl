"""Add the referral program tables (behind PORTFYL_REFERRALS_ENABLED).

`referral_codes`, `referrals` and `referral_rewards` are global, non-tenant
tables, like the trial guards of 0027: they carry user and workspace ids and
HMAC fingerprints, never portfolio data, and no API takes their ids.

They are deliberately NOT under row-level security. A row belongs to two
tenants at once (the referrer's code and reward, the invited person's
registration), and it is written in contexts that belong to neither: the
invitee's own registration, the Stripe webhook (system actor) and the reward
job. A policy keyed on `portfyl.user_id` / `portfyl.workspace_id` would either
block those writers or need an escape hatch weaker than the application
predicates. Instead the runtime role gets the narrowest grants that work (no
DELETE: foreign-key cascades run as the table owner), and the single read route
filters on the signed-in user's own id. The isolation matrix records this.

Additive only (new tables), so it is safe to apply while older Cloud Run
instances are still serving.

Revision ID: 0030_referrals
Revises: 0029_terms_acceptances
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0030_referrals"
down_revision: Union[str, Sequence[str], None] = "0029_terms_acceptances"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_TABLES = ("referral_codes", "referrals", "referral_rewards")


def upgrade() -> None:
    op.create_table(
        "referral_codes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("code_hash", sa.String(length=64), nullable=False),
        sa.Column("email_fingerprint", sa.String(length=64), nullable=True),
        sa.Column("ip_fingerprint", sa.String(length=64), nullable=True),
        sa.Column("ip_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_referral_codes_user_id", "referral_codes", ["user_id"], unique=True)
    op.create_index("ix_referral_codes_workspace_id", "referral_codes", ["workspace_id"])
    op.create_index("ix_referral_codes_code_hash", "referral_codes", ["code_hash"], unique=True)

    op.create_table(
        "referrals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("public_id", sa.Uuid(), nullable=False),
        sa.Column("referrer_user_id", sa.Uuid(), nullable=False),
        sa.Column("referrer_workspace_id", sa.Uuid(), nullable=False),
        sa.Column("referred_user_id", sa.Uuid(), nullable=True),
        sa.Column("referred_workspace_id", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(), server_default="pending", nullable=False),
        sa.Column("reason", sa.String(), nullable=True),
        sa.Column("ip_fingerprint", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("qualified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rewarded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("rejected_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('pending', 'qualified', 'rewarded', 'rejected')",
            name="ck_referral_status",
        ),
        sa.CheckConstraint(
            "referred_user_id IS NULL OR referrer_user_id <> referred_user_id",
            name="ck_referral_not_self",
        ),
        sa.ForeignKeyConstraint(["referrer_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["referrer_workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["referred_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["referred_workspace_id"], ["workspaces.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("referred_user_id"),
        sa.UniqueConstraint("referred_workspace_id"),
    )
    op.create_index("ix_referrals_public_id", "referrals", ["public_id"], unique=True)
    op.create_index("ix_referrals_referrer_user_id", "referrals", ["referrer_user_id"])
    op.create_index("ix_referrals_referrer_workspace_id", "referrals", ["referrer_workspace_id"])
    op.create_index("ix_referrals_status", "referrals", ["status"])

    op.create_table(
        "referral_rewards",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("referral_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("reward_kind", sa.String(), nullable=False),
        sa.Column("status", sa.String(), server_default="earned", nullable=False),
        sa.Column("earned_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("grant_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "reward_kind IN ('pro_grant', 'stripe_credit')",
            name="ck_referral_reward_kind",
        ),
        sa.CheckConstraint(
            "status IN ('earned', 'granted', 'applied')",
            name="ck_referral_reward_status",
        ),
        sa.CheckConstraint(
            "reward_kind <> 'pro_grant' OR grant_expires_at IS NOT NULL",
            name="ck_referral_reward_grant_end",
        ),
        sa.ForeignKeyConstraint(["referral_id"], ["referrals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("referral_id"),
    )
    op.create_index("ix_referral_rewards_workspace_id", "referral_rewards", ["workspace_id"])
    op.create_index("ix_referral_rewards_status", "referral_rewards", ["status"])

    # No DELETE: cascades (account and workspace deletion) are executed by the
    # table owner, and nothing in the application deletes these rows.
    for table in _TABLES:
        op.execute(f"GRANT SELECT, INSERT, UPDATE ON TABLE {table} TO portfyl_runtime")


def downgrade() -> None:
    for table in reversed(_TABLES):
        op.execute(f"REVOKE SELECT, INSERT, UPDATE ON TABLE {table} FROM portfyl_runtime")
    op.drop_index("ix_referral_rewards_status", table_name="referral_rewards")
    op.drop_index("ix_referral_rewards_workspace_id", table_name="referral_rewards")
    op.drop_table("referral_rewards")
    op.drop_index("ix_referrals_status", table_name="referrals")
    op.drop_index("ix_referrals_referrer_workspace_id", table_name="referrals")
    op.drop_index("ix_referrals_referrer_user_id", table_name="referrals")
    op.drop_index("ix_referrals_public_id", table_name="referrals")
    op.drop_table("referrals")
    op.drop_index("ix_referral_codes_code_hash", table_name="referral_codes")
    op.drop_index("ix_referral_codes_workspace_id", table_name="referral_codes")
    op.drop_index("ix_referral_codes_user_id", table_name="referral_codes")
    op.drop_table("referral_codes")
