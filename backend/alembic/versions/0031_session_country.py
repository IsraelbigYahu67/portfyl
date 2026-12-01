"""Add auth_sessions.country (two-letter code of the sign-in country).

Used by the "your sessions" list so a user can recognise a device. Only the
country code is stored, never the IP address. Existing sessions get NULL.

Expand-only: one nullable column, no default, no backfill. `auth_sessions`
grants are table-level, so the runtime role needs no change, and older Cloud
Run instances that do not know the column keep working.

Revision ID: 0031_session_country
Revises: 0030_referrals
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0031_session_country"
down_revision: Union[str, Sequence[str], None] = "0030_referrals"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("auth_sessions", sa.Column("country", sa.String(length=2), nullable=True))


def downgrade() -> None:
    op.drop_column("auth_sessions", "country")
