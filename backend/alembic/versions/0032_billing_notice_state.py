"""Add billing_customers.notice_lang / notice_email and subscriptions.past_due_notified_at.

``notice_lang`` and ``notice_email`` are the app language and address of the
owner at their last billing action (order, cancel, withdraw), so the "payment
failed" e-mail sent from a Stripe webhook can be written and addressed without
reading the user (a webhook session has no user identity under RLS; the
address is the one Stripe already holds for the customer). ``past_due_notified_at`` marks that the
"payment failed" e-mail went out for the current failed-payment episode, so a
redelivered webhook or the daily reconcile does not mail twice.

Expand-only: three nullable columns, no default, no backfill. Both tables have
table-level grants, so the runtime role needs no change, and older Cloud Run
instances that do not know the columns keep working.

Revision ID: 0032_billing_notice_state
Revises: 0031_session_country
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0032_billing_notice_state"
down_revision: Union[str, Sequence[str], None] = "0031_session_country"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("billing_customers", sa.Column("notice_lang", sa.String(length=8), nullable=True))
    op.add_column("billing_customers", sa.Column("notice_email", sa.String(length=320), nullable=True))
    op.add_column(
        "subscriptions",
        sa.Column("past_due_notified_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("subscriptions", "past_due_notified_at")
    op.drop_column("billing_customers", "notice_email")
    op.drop_column("billing_customers", "notice_lang")
