from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from workmesh.auth.models import User
from workmesh.core.authorization import (
    can_manage_task,
    require_project_manager,
    require_project_member,
    require_task_assignee,
)
from workmesh.core.errors import forbidden, http_error, not_found
from workmesh.projects.models import Project, ProjectMember
from workmesh.tasks.models import Task
from workmesh.tasks.schemas import TaskCreateRequest, TaskPatchRequest


def _task_or_404(db: Session, task_id: UUID) -> Task:
    task = db.get(Task, task_id)
    if not task:
        raise not_found("Task not found.")
    return task


def _user_or_404(db: Session, user_id: UUID) -> User:
    user = db.get(User, user_id)
    if not user:
        raise not_found("User not found.")
    return user


def _require_assignee_is_project_member(
    db: Session, *, project_id: UUID, assignee_id: UUID
) -> None:
    member = db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == assignee_id,
        )
    ).scalar_one_or_none()
    if not member:
        raise http_error(400, "Assignee must be an approved project member.", "INVALID_ASSIGNEE")


def create_task(
    db: Session, *, project_id: UUID, actor_id: UUID, payload: TaskCreateRequest
) -> Task:
    # Manager-only. Non-members get 404 via require_project_member inside manager check.
    require_project_manager(db, project_id=project_id, user_id=actor_id)
    _user_or_404(db, payload.assignee_id)
    _require_assignee_is_project_member(db, project_id=project_id, assignee_id=payload.assignee_id)

    title = payload.title.strip()
    if not title:
        raise http_error(
            400,
            "Validation failed",
            "VALIDATION_ERROR",
            [{"field": "title", "message": "Title is required"}],
        )
    task = Task(
        project_id=project_id,
        title=title,
        description=(payload.description or "").strip(),
        assignee_id=payload.assignee_id,
        status=payload.status,
        priority=payload.priority,
        created_by=actor_id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def list_tasks(
    db: Session,
    *,
    project_id: UUID,
    actor_id: UUID,
    status: str | None,
    priority: str | None,
    assignee_id: UUID | None,
    mine: bool,
    limit: int,
    offset: int,
) -> list[Task]:
    require_project_member(db, project_id=project_id, user_id=actor_id)
    stmt = select(Task).where(Task.project_id == project_id)
    if status:
        stmt = stmt.where(Task.status == status)
    if priority:
        stmt = stmt.where(Task.priority == priority)
    if assignee_id:
        stmt = stmt.where(Task.assignee_id == assignee_id)
    if mine:
        stmt = stmt.where(Task.assignee_id == actor_id)
    stmt = stmt.order_by(Task.created_at.desc(), Task.id.desc()).limit(limit).offset(offset)
    return list(db.execute(stmt).scalars().all())


def get_task_detail(db: Session, *, task_id: UUID, actor_id: UUID) -> tuple[Task, Project, User]:
    task = _task_or_404(db, task_id)
    require_project_member(db, project_id=task.project_id, user_id=actor_id)
    project = db.get(Project, task.project_id)
    assignee = _user_or_404(db, task.assignee_id)
    if not project:
        raise not_found("Project not found.")
    return task, project, assignee


def patch_task(db: Session, *, task_id: UUID, actor_id: UUID, payload: TaskPatchRequest) -> Task:
    task = _task_or_404(db, task_id)
    membership = require_project_member(db, project_id=task.project_id, user_id=actor_id)

    data = payload.model_dump(exclude_unset=True)
    if not data:
        raise http_error(400, "At least one field must be provided.", "VALIDATION_ERROR")

    is_manager = can_manage_task(membership)
    is_assignee = task.assignee_id == actor_id

    # Field-level permissions
    if "priority" in data or "assignee_id" in data:
        if not is_manager:
            raise forbidden("Only the project manager can change priority or assignee.")

    if "status" in data and not is_manager:
        # employee may change status only when current assignee
        require_task_assignee(db, task=task, user_id=actor_id)

    # If manager is also not assignee, manager can still change status (allowed by contract)
    # but employee non-assignee cannot (handled above).
    if "status" in data and not is_manager and not is_assignee:
        # defensive; require_task_assignee already raised
        raise forbidden("Only the current assignee can change task status.")

    if "assignee_id" in data and data["assignee_id"] is not None:
        new_assignee = data["assignee_id"]
        _user_or_404(db, new_assignee)
        _require_assignee_is_project_member(
            db, project_id=task.project_id, assignee_id=new_assignee
        )
        task.assignee_id = new_assignee

    if "priority" in data and data["priority"] is not None:
        task.priority = data["priority"]

    if "status" in data and data["status"] is not None:
        task.status = data["status"]

    db.add(task)
    db.commit()
    db.refresh(task)
    return task
