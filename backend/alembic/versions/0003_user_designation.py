"""add user company designation

Revision ID: 0003_user_designation
Revises: 0002_work_update_comments
Create Date: 2026-12-17 17:30:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_user_designation"
down_revision: str | Sequence[str] | None = "0002_work_update_comments"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("designation", sa.String(length=120), nullable=True))
    op.add_column(
        "users", sa.Column("auth_version", sa.Integer(), server_default="0", nullable=False)
    )


def downgrade() -> None:
    op.drop_column("users", "auth_version")
    op.drop_column("users", "designation")
