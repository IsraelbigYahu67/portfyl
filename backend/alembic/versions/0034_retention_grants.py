"""Grant the runtime role what the two new retention passes need.

* `DELETE` on `stripe_events`: the daily cleanup deletes finished webhook
  receipts older than 180 days (`retention.purge_stripe_events`).
* `UPDATE (metadata)` on `audit_logs`: the daily cleanup removes the User-Agent
  key from audit rows older than 90 days (`retention.purge_audit_user_agents`).
  The grant is column-level on purpose, so the runtime role still cannot change
  who, what or when of an audit event. Rows stay undeletable.

Grants only (no table or column changes), so it is safe to apply while older
Cloud Run instances are still serving; they simply do not use the new rights.
`beta_invites` already carries `DELETE` for the runtime role (0013), so the
erasure of an invite needs nothing here.

Revision ID: 0034_retention_grants
Revises: 0033_erasure_records
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op


revision: str = "0034_retention_grants"
down_revision: Union[str, Sequence[str], None] = "0033_erasure_records"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("GRANT DELETE ON TABLE stripe_events TO portfyl_runtime")
    op.execute("GRANT UPDATE (metadata) ON TABLE audit_logs TO portfyl_runtime")


def downgrade() -> None:
    op.execute("REVOKE UPDATE (metadata) ON TABLE audit_logs FROM portfyl_runtime")
    op.execute("REVOKE DELETE ON TABLE stripe_events FROM portfyl_runtime")
