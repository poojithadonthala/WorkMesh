"""add user employee id

Revision ID: 0004_user_employee_id
Revises: 0003_user_designation
Create Date: 2026-12-18 12:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_user_employee_id"
down_revision: str | Sequence[str] | None = "0003_user_designation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("users", sa.Column("employee_id", sa.String(length=64), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "employee_id")
