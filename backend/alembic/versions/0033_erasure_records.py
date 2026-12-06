"""Add the global erasure_records table.

One row per erased workspace, holding only random UUIDs and a Stripe customer
id (never an e-mail or portfolio data). It is global and non-tenant, outside
RLS like `stripe_events`, and it has no foreign key: the workspace it describes
is gone. It lets a backup restore repeat the deletion and lets the Stripe
customer be deleted after the workspace.

Additive only (a new table), so it is safe to apply while older Cloud Run
instances are still serving.

Revision ID: 0033_erasure_records
Revises: 0032_billing_notice_state
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0033_erasure_records"
down_revision: Union[str, Sequence[str], None] = "0032_billing_notice_state"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "erasure_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("stripe_customer_id", sa.String(), nullable=True),
        sa.Column("stripe_customer_deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("stripe_attempts", sa.Integer(), server_default="0", nullable=False),
        sa.Column("erased_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_erasure_records_workspace_id", "erasure_records", ["workspace_id"])
    op.create_index("ix_erasure_records_erased_at", "erasure_records", ["erased_at"])
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE erasure_records TO portfyl_runtime")


def downgrade() -> None:
    op.execute("REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLE erasure_records FROM portfyl_runtime")
    op.drop_index("ix_erasure_records_erased_at", table_name="erasure_records")
    op.drop_index("ix_erasure_records_workspace_id", table_name="erasure_records")
    op.drop_table("erasure_records")
