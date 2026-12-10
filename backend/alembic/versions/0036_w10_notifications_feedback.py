"""Add the W10 tables: e-mail preferences, in-app feedback, lifecycle e-mail log.

Schema only (roadmap W10, items 182, 185 and 192); the routers, UI and the
sending job come later and code against these tables.

* `email_preferences`: one row per user, the two opt-in switches (lifecycle
  tips, product updates). A missing row means both are off. Billing, security
  and account notices are mandatory and have no column here.
* `feedback_messages`: a message a user typed into the in-app feedback form.
  Tenant table (workspace key, forced RLS, same shape as `broker_requests`).
  It is personal data and goes with the workspace and the user.
* `lifecycle_email_log`: which lifecycle e-mail was sent to which user for
  which period. UNIQUE (user_id, kind, period_key) makes sending idempotent.

RLS decision. `feedback_messages` is a tenant table and gets forced RLS on
`portfyl.workspace_id`. `email_preferences` and `lifecycle_email_log` are
user-level tables like `terms_acceptances` and the referral tables (0029,
0030): no workspace key and deliberately NO row-level security. The lifecycle
job reads every user's preferences and writes the log without a user context,
and the one-click unsubscribe from an e-mail runs without a session; a policy
keyed on `portfyl.user_id` would block both or need an escape hatch weaker than
the application predicate. The control is the `user_id` predicate in the code
and the narrowest grants that work (the log is append-only, no UPDATE).

Every foreign key to `users.id` / `workspaces.id` is ON DELETE CASCADE, which
`deploy/reapply-erasures.py` relies on after a backup restore.

Additive only (new tables, nothing existing is touched), so it is safe to
apply while older Cloud Run instances are still serving.

Revision ID: 0036_w10_notifications_feedback
Revises: 0035_money_numeric_shadow
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0036_w10_notifications_feedback"
down_revision: Union[str, Sequence[str], None] = "0035_money_numeric_shadow"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_WORKSPACE_SETTING = "NULLIF(current_setting('portfyl.workspace_id', true), '')::uuid"
_FEEDBACK = "feedback_messages"


def upgrade() -> None:
    op.create_table(
        "email_preferences",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("lifecycle_emails", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("product_updates", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_email_preferences_user_id", "email_preferences", ["user_id"], unique=True)

    op.create_table(
        _FEEDBACK,
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("public_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("category", sa.String(length=16), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("page_path", sa.String(length=200), nullable=True),
        sa.Column("status", sa.String(length=16), server_default="new", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint(
            "category IN ('bug', 'idea', 'question', 'other')",
            name="ck_feedback_category",
        ),
        sa.CheckConstraint(
            "length(message) BETWEEN 1 AND 2000",
            name="ck_feedback_message_length",
        ),
        sa.CheckConstraint(
            "status IN ('new', 'seen', 'planned', 'done')",
            name="ck_feedback_status",
        ),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_feedback_messages_public_id", _FEEDBACK, ["public_id"], unique=True)
    op.create_index("ix_feedback_messages_workspace_id", _FEEDBACK, ["workspace_id"])
    op.create_index("ix_feedback_messages_user_id", _FEEDBACK, ["user_id"])

    op.create_table(
        "lifecycle_email_log",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("period_key", sa.String(length=64), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "kind", "period_key", name="uq_lifecycle_email_log_user_kind_period"),
    )

    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE email_preferences TO portfyl_runtime")
    # Append-only: a claim is INSERT ... ON CONFLICT DO NOTHING, a failed send
    # deletes its claim. No UPDATE.
    op.execute("GRANT SELECT, INSERT, DELETE ON TABLE lifecycle_email_log TO portfyl_runtime")

    op.execute(f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE {_FEEDBACK} TO portfyl_runtime")
    op.execute(f"GRANT USAGE, SELECT ON SEQUENCE {_FEEDBACK}_id_seq TO portfyl_runtime")
    op.execute(f'ALTER TABLE "{_FEEDBACK}" ENABLE ROW LEVEL SECURITY')
    op.execute(f'ALTER TABLE "{_FEEDBACK}" FORCE ROW LEVEL SECURITY')
    op.execute(f"""
        CREATE POLICY {_FEEDBACK}_tenant_policy ON {_FEEDBACK}
        USING (workspace_id = {_WORKSPACE_SETTING})
        WITH CHECK (workspace_id = {_WORKSPACE_SETTING})
    """)


def downgrade() -> None:
    op.execute(f"DROP POLICY IF EXISTS {_FEEDBACK}_tenant_policy ON {_FEEDBACK}")
    op.execute(f'ALTER TABLE "{_FEEDBACK}" NO FORCE ROW LEVEL SECURITY')
    op.execute(f'ALTER TABLE "{_FEEDBACK}" DISABLE ROW LEVEL SECURITY')
    op.execute(f"REVOKE USAGE, SELECT ON SEQUENCE {_FEEDBACK}_id_seq FROM portfyl_runtime")
    op.execute(f"REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLE {_FEEDBACK} FROM portfyl_runtime")
    op.execute("REVOKE SELECT, INSERT, DELETE ON TABLE lifecycle_email_log FROM portfyl_runtime")
    op.execute("REVOKE SELECT, INSERT, UPDATE, DELETE ON TABLE email_preferences FROM portfyl_runtime")

    op.drop_table("lifecycle_email_log")
    for name in (
        "ix_feedback_messages_user_id",
        "ix_feedback_messages_workspace_id",
        "ix_feedback_messages_public_id",
    ):
        op.drop_index(name, table_name=_FEEDBACK)
    op.drop_table(_FEEDBACK)
    op.drop_index("ix_email_preferences_user_id", table_name="email_preferences")
    op.drop_table("email_preferences")
