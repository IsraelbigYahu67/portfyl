"""Add the global legal_evidence table.

Proof of a terms acceptance, a withdrawal or a refund that outlives the account
(DirectCase answer 9.1). Global and non-tenant, outside RLS like
`erasure_records`, with no foreign key to `users` or `workspaces` and no
CASCADE: erasing a workspace or user must not touch it. It holds no e-mail or
name, only an HMAC of the user id (`subject_ref`), Stripe ids, versions and
amounts. `expires_at` is NULL while the account lives (for a `terms_accepted`
row) and is set by the erasure.

Additive only (a new table), so it is safe to apply while older Cloud Run
instances are still serving.

Revision ID: 0039_legal_evidence
Revises: 0038_referral_revocation
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "0039_legal_evidence"
down_revision: Union[str, Sequence[str], None] = "0038_referral_revocation"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "legal_evidence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("subject_ref", sa.String(), nullable=False),
        sa.Column("stripe_ref", sa.String(), nullable=True),
        sa.Column("payload", postgresql.JSONB(), nullable=False),
        sa.Column("paid", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "kind IN ('terms_accepted', 'withdrawal', 'refund')",
            name="ck_legal_evidence_kind",
        ),
    )
    op.create_index("ix_legal_evidence_subject_kind", "legal_evidence", ["subject_ref", "kind"])
    op.create_index("ix_legal_evidence_expires_at", "legal_evidence", ["expires_at"])
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE legal_evidence TO portfyl_runtime")


def downgrade() -> None:
    op.execute("REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLE legal_evidence FROM portfyl_runtime")
    op.drop_index("ix_legal_evidence_expires_at", table_name="legal_evidence")
    op.drop_index("ix_legal_evidence_subject_kind", table_name="legal_evidence")
    op.drop_table("legal_evidence")
