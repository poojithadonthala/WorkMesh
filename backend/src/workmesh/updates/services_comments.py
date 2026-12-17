"""Work update discussion services (append-only progress updates remain unchanged)."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from workmesh.auth.models import User
from workmesh.core.authorization import require_project_member
from workmesh.core.errors import forbidden, not_found
from workmesh.updates.models import WorkUpdate, WorkUpdateComment
from workmesh.updates.schemas import WorkUpdateCommentCreateRequest


def _author_summary(db: Session, author_id: UUID) -> dict:
    user = db.get(User, author_id)
    if not user:
        return {"id": author_id, "full_name": "Unknown"}
    return {"id": user.id, "full_name": user.full_name}


def _comment_out(db: Session, row: WorkUpdateComment) -> dict:
    return {
        "id": row.id,
        "work_update_id": row.work_update_id,
        "project_id": row.project_id,
        "author": _author_summary(db, row.author_id),
        "body": row.body,
        "created_at": row.created_at,
    }


def _update_or_404(db: Session, update_id: UUID) -> WorkUpdate:
    row = db.get(WorkUpdate, update_id)
    if not row:
        raise not_found("Progress update not found.")
    return row


def list_comments(
    db: Session, *, update_id: UUID, actor_id: UUID, limit: int = 100, offset: int = 0
) -> list[dict]:
    update = _update_or_404(db, update_id)
    require_project_member(db, project_id=update.project_id, user_id=actor_id)
    rows = (
        db.execute(
            select(WorkUpdateComment)
            .where(WorkUpdateComment.work_update_id == update.id)
            .order_by(WorkUpdateComment.created_at.asc(), WorkUpdateComment.id.asc())
            .limit(limit)
            .offset(offset)
        )
        .scalars()
        .all()
    )
    return [_comment_out(db, row) for row in rows]


def create_comment(
    db: Session, *, update_id: UUID, actor_id: UUID, payload: WorkUpdateCommentCreateRequest
) -> dict:
    update = _update_or_404(db, update_id)
    require_project_member(db, project_id=update.project_id, user_id=actor_id)
    comment = WorkUpdateComment(
        project_id=update.project_id,
        work_update_id=update.id,
        author_id=actor_id,
        body=payload.body,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return _comment_out(db, comment)


def update_comment(
    db: Session, *, comment_id: UUID, actor_id: UUID, payload: WorkUpdateCommentCreateRequest
) -> dict:
    comment = db.get(WorkUpdateComment, comment_id)
    if not comment:
        raise not_found("Comment not found.")
    membership = require_project_member(db, project_id=comment.project_id, user_id=actor_id)
    if comment.author_id != actor_id and membership.role != "manager":
        raise forbidden("Only the author or a project manager can edit this comment.")
    comment.body = payload.body
    db.commit()
    db.refresh(comment)
    return _comment_out(db, comment)


def delete_comment(db: Session, *, comment_id: UUID, actor_id: UUID) -> None:
    comment = db.get(WorkUpdateComment, comment_id)
    if not comment:
        raise not_found("Comment not found.")
    membership = require_project_member(db, project_id=comment.project_id, user_id=actor_id)
    if comment.author_id != actor_id and membership.role != "manager":
        raise forbidden("Only the author or a project manager can delete this comment.")
    db.delete(comment)
    db.commit()
