"""add work update comments

Revision ID: 0002_work_update_comments
Revises: 0001_initial_baseline
Create Date: 2026-12-17 12:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_work_update_comments"
down_revision: str | Sequence[str] | None = "0001_initial_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "work_update_comments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("work_update_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("author_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["work_update_id"], ["work_updates.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_work_update_comments_update_created",
        "work_update_comments",
        ["work_update_id", "created_at"],
    )
    op.create_index("ix_work_update_comments_project", "work_update_comments", ["project_id"])
    op.create_index("ix_work_update_comments_author_id", "work_update_comments", ["author_id"])
    op.create_index(
        "ix_work_update_comments_work_update_id", "work_update_comments", ["work_update_id"]
    )


def downgrade() -> None:
    op.drop_index("ix_work_update_comments_work_update_id", table_name="work_update_comments")
    op.drop_index("ix_work_update_comments_author_id", table_name="work_update_comments")
    op.drop_index("ix_work_update_comments_project", table_name="work_update_comments")
    op.drop_index("ix_work_update_comments_update_created", table_name="work_update_comments")
    op.drop_table("work_update_comments")
