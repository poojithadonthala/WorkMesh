from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from workmesh.auth.models import User
from workmesh.core.authorization import require_project_member
from workmesh.core.errors import not_found
from workmesh.projects.models import Project
from workmesh.tasks.models import Task
from workmesh.updates import service as update_service
from workmesh.updates.models import WorkUpdate

STATUS_KEYS = ("todo", "in_progress", "blocked", "completed")


def _project_or_404(db: Session, project_id: UUID) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise not_found("Project not found.")
    return project


def _user_full_name(user: User | None) -> str:
    return user.full_name if user else "Unknown"


def list_history(
    db: Session,
    *,
    project_id: UUID,
    actor_id: UUID,
    member_id: UUID | None,
    task_id: UUID | None,
    limit: int,
    offset: int,
) -> list[dict]:
    """Project-scoped append-only history, reusing the work-update query rules."""
    return update_service.list_project_updates(
        db,
        project_id=project_id,
        actor_id=actor_id,
        member_id=member_id,
        task_id=task_id,
        limit=limit,
        offset=offset,
    )


def list_activity(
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

    stmt = (
        select(WorkUpdate, Task, User)
        .join(Task, WorkUpdate.task_id == Task.id)
        .join(User, WorkUpdate.author_id == User.id)
        .where(WorkUpdate.project_id == project_id)
    )
    if member_id is not None:
        stmt = stmt.where(WorkUpdate.author_id == member_id)
    if task_id is not None:
        task = db.get(Task, task_id)
        if not task or task.project_id != project_id:
            raise not_found("Task not found.")
        stmt = stmt.where(WorkUpdate.task_id == task_id)

    rows = db.execute(
        stmt.order_by(WorkUpdate.created_at.desc(), WorkUpdate.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()
    return [
        {
            "type": "work_update_submitted",
            "actor": {"id": user.id, "full_name": user.full_name},
            "task": {"id": task.id, "title": task.title},
            "created_at": update.created_at,
            "update_id": update.id,
            "status": update.status,
            "blocker": update.blocker,
        }
        for update, task, user in rows
    ]


def _latest_blocker(db: Session, task_id: UUID) -> dict | None:
    row = db.execute(
        select(WorkUpdate, User)
        .join(User, WorkUpdate.author_id == User.id)
        .where(WorkUpdate.task_id == task_id, WorkUpdate.status == "blocked")
        .order_by(WorkUpdate.created_at.desc(), WorkUpdate.id.desc())
        .limit(1)
    ).one_or_none()
    if row is None:
        return None
    update, author = row
    return {
        "blocker": update.blocker,
        "created_at": update.created_at,
        "author": {"id": author.id, "full_name": author.full_name},
    }


def get_dashboard(db: Session, *, project_id: UUID, actor_id: UUID) -> dict:
    require_project_member(db, project_id=project_id, user_id=actor_id)
    project = _project_or_404(db, project_id)

    task_rows = db.execute(
        select(Task, User)
        .outerjoin(User, Task.assignee_id == User.id)
        .where(Task.project_id == project_id)
        .order_by(Task.created_at.desc(), Task.id.desc())
    ).all()

    summary = {key: 0 for key in STATUS_KEYS}
    blocked_tasks: list[dict] = []
    for task, assignee in task_rows:
        if task.status in summary:
            summary[task.status] += 1
        if task.status == "blocked":
            blocked_tasks.append(
                {
                    "id": task.id,
                    "title": task.title,
                    "assignee": _user_full_name(assignee),
                    "priority": task.priority,
                    "latest_blocker_update": _latest_blocker(db, task.id),
                }
            )

    return {
        "project": {"id": project.id, "name": project.name},
        "task_summary": {"total": len(task_rows), **summary},
        "blocked_tasks": blocked_tasks,
        "recent_updates": list_history(
            db,
            project_id=project_id,
            actor_id=actor_id,
            member_id=None,
            task_id=None,
            limit=20,
            offset=0,
        ),
        "recent_activity": list_activity(
            db,
            project_id=project_id,
            actor_id=actor_id,
            member_id=None,
            task_id=None,
            limit=20,
            offset=0,
        ),
    }
