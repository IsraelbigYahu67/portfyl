"""Referral revocation and the Stripe credit: wider statuses, new columns.

Owner decisions of 2026-12-19: a referrer who already pays gets their next
monthly invoice free (a Stripe coupon applied to their subscription), and a
reward is cancelled when the invitee gets their money back inside the 14-day
withdrawal window.

Expand-only, so it is safe to apply while older Cloud Run instances still serve:

* `ck_referral_status` also allows `revoked`;
  `ck_referral_reward_status` also allows `consumed`, `revoked` and
  `revoked_late`. Both are replaced inside this one transaction (drop and add
  take a brief ACCESS EXCLUSIVE lock on two tiny tables), and every value the
  old code writes is still allowed.
* new nullable columns (or ones with a server default), no rewrite and no
  backfill: `referrals.revoked_at`; `referral_rewards.stripe_subscription_id`,
  `stripe_discount_id`, `apply_attempts`, `consumed_at`, `revoked_at`,
  `revocation_settled_at`.

Old code does not break on the new values: it reads `grant_expires_at` for the
Pro grant (the new code sets it to the revocation time, so an old instance
sees the grant as ended), counts only `rewarded` referrals and `earned`
rewards, and a `revoked` referral is neither `pending` nor `qualified`.

The runtime role's grants (`SELECT, INSERT, UPDATE` per table, 0030) already
cover new columns.

Downgrade maps the new values onto old ones before it narrows the checks
(a development convenience; production only ever moves forward).

Revision ID: 0038_referral_revocation
Revises: 0037_transactions_finite_numbers
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0038_referral_revocation"
down_revision: Union[str, Sequence[str], None] = "0037_transactions_finite_numbers"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_OLD_REFERRAL = "('pending', 'qualified', 'rewarded', 'rejected')"
_NEW_REFERRAL = "('pending', 'qualified', 'rewarded', 'rejected', 'revoked')"
_OLD_REWARD = "('earned', 'granted', 'applied')"
_NEW_REWARD = "('earned', 'granted', 'applied', 'consumed', 'revoked', 'revoked_late')"


def _swap_checks(referral_values: str, reward_values: str) -> None:
    op.execute("ALTER TABLE referrals DROP CONSTRAINT IF EXISTS ck_referral_status")
    op.execute(
        f"ALTER TABLE referrals ADD CONSTRAINT ck_referral_status "
        f"CHECK (status IN {referral_values})"
    )
    op.execute("ALTER TABLE referral_rewards DROP CONSTRAINT IF EXISTS ck_referral_reward_status")
    op.execute(
        f"ALTER TABLE referral_rewards ADD CONSTRAINT ck_referral_reward_status "
        f"CHECK (status IN {reward_values})"
    )


def upgrade() -> None:
    op.add_column("referrals", sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("referral_rewards", sa.Column("stripe_subscription_id", sa.String(), nullable=True))
    op.add_column("referral_rewards", sa.Column("stripe_discount_id", sa.String(), nullable=True))
    op.add_column(
        "referral_rewards",
        sa.Column("apply_attempts", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column("referral_rewards", sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("referral_rewards", sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column(
        "referral_rewards",
        sa.Column("revocation_settled_at", sa.DateTime(timezone=True), nullable=True),
    )
    _swap_checks(_NEW_REFERRAL, _NEW_REWARD)


def downgrade() -> None:
    op.execute("UPDATE referrals SET status = 'rejected' WHERE status = 'revoked'")
    op.execute("UPDATE referral_rewards SET status = 'applied' WHERE status = 'consumed'")
    op.execute("UPDATE referral_rewards SET status = 'granted' WHERE status IN ('revoked', 'revoked_late')")
    _swap_checks(_OLD_REFERRAL, _OLD_REWARD)
    op.drop_column("referral_rewards", "revocation_settled_at")
    op.drop_column("referral_rewards", "revoked_at")
    op.drop_column("referral_rewards", "consumed_at")
    op.drop_column("referral_rewards", "apply_attempts")
    op.drop_column("referral_rewards", "stripe_discount_id")
    op.drop_column("referral_rewards", "stripe_subscription_id")
    op.drop_column("referrals", "revoked_at")
