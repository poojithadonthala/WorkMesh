from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from workmesh.auth.models import User
from workmesh.core.authorization import require_project_member, require_task_assignee
from workmesh.core.errors import not_found
from workmesh.tasks.models import Task
from workmesh.updates.models import Evidence, WorkUpdate
from workmesh.updates.schemas import WorkUpdateCreateRequest


def _task_or_404(db: Session, task_id: UUID) -> Task:
    task = db.get(Task, task_id)
    if not task:
        raise not_found("Task not found.")
    return task


def _author_summary(db: Session, author_id: UUID) -> dict:
    user = db.get(User, author_id)
    if not user:
        return {"id": author_id, "full_name": "Unknown"}
    return {"id": user.id, "full_name": user.full_name}


def _evidence_out(row: Evidence) -> dict:
    return {
        "id": row.id,
        "reference_url": row.reference_url,
        "document_text": row.document_text,
        "verification_status": row.verification_status,
    }


def _update_out(db: Session, row: WorkUpdate, *, message: str | None = None) -> dict:
    evidence_rows = (
        db.execute(
            select(Evidence)
            .where(Evidence.work_update_id == row.id)
            .order_by(Evidence.created_at.asc(), Evidence.id.asc())
        )
        .scalars()
        .all()
    )
    return {
        "id": row.id,
        "project_id": row.project_id,
        "task_id": row.task_id,
        "author": _author_summary(db, row.author_id),
        "completed_work": row.completed_work,
        "current_work": row.current_work,
        "status": row.status,
        "priority": row.priority,
        "blocker": row.blocker,
        "next_step": row.next_step,
        "evidence": [_evidence_out(e) for e in evidence_rows],
        "created_at": row.created_at,
        "message": message,
    }


def create_work_update(
    db: Session, *, task_id: UUID, actor_id: UUID, payload: WorkUpdateCreateRequest
) -> dict:
    task = _task_or_404(db, task_id)
    # Non-members receive the existing project-scoped 404 (no existence leak).
    require_project_member(db, project_id=task.project_id, user_id=actor_id)
    require_task_assignee(db, task=task, user_id=actor_id)

    update = WorkUpdate(
        project_id=task.project_id,
        task_id=task.id,
        author_id=actor_id,
        completed_work=payload.completed_work,
        current_work=payload.current_work,
        status=payload.status,
        priority=payload.priority,
        blocker=payload.blocker,
        next_step=payload.next_step,
    )
    db.add(update)
    db.flush()  # obtain update.id for the evidence FK; commit happens once below.

    evidence_payload = payload.evidence
    if evidence_payload is not None and (
        evidence_payload.reference_url is not None or evidence_payload.document_text is not None
    ):
        db.add(
            Evidence(
                project_id=task.project_id,
                work_update_id=update.id,
                submitted_by=actor_id,
                reference_url=evidence_payload.reference_url,
                document_text=evidence_payload.document_text,
                verification_status="unverified",
            )
        )

    db.commit()
    db.refresh(update)
    return _update_out(db, update, message="Work update saved.")


def list_task_updates(
    db: Session, *, task_id: UUID, actor_id: UUID, limit: int, offset: int
) -> list[dict]:
    task = _task_or_404(db, task_id)
    require_project_member(db, project_id=task.project_id, user_id=actor_id)
    rows = (
        db.execute(
            select(WorkUpdate)
            .where(WorkUpdate.task_id == task.id)
            .order_by(WorkUpdate.created_at.desc(), WorkUpdate.id.desc())
            .limit(limit)
            .offset(offset)
        )
        .scalars()
        .all()
    )
    return [_update_out(db, row) for row in rows]


def list_project_updates(
    db: Session,
    *,
    project_id: UUID,
    actor_id: UUID,
    member_id: UUID | None,
    task_id: UUID | None,
    limit: int,
    offset: int,
) -> list[dict]:
    require_project_member(db, project_id=project_id, user_id=actor_id)

    stmt = select(WorkUpdate).where(WorkUpdate.project_id == project_id)
    if member_id is not None:
        stmt = stmt.where(WorkUpdate.author_id == member_id)
    if task_id is not None:
        # Keep task filtering inside the authorized project scope.
        task = db.get(Task, task_id)
        if not task or task.project_id != project_id:
            raise not_found("Task not found.")
        stmt = stmt.where(WorkUpdate.task_id == task_id)

    rows = (
        db.execute(
            stmt.order_by(WorkUpdate.created_at.desc(), WorkUpdate.id.desc())
            .limit(limit)
            .offset(offset)
        )
        .scalars()
        .all()
    )
    return [_update_out(db, row) for row in rows]
