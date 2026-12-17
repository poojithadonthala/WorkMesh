from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from workmesh.core.errors import forbidden, not_found
from workmesh.projects.models import ProjectMember
from workmesh.tasks.models import Task


def get_project_membership(db: Session, *, project_id: UUID, user_id: UUID) -> ProjectMember | None:
    return db.execute(
        select(ProjectMember).where(
            ProjectMember.project_id == project_id,
            ProjectMember.user_id == user_id,
        )
    ).scalar_one_or_none()


def require_project_member(db: Session, *, project_id: UUID, user_id: UUID) -> ProjectMember:
    membership = get_project_membership(db, project_id=project_id, user_id=user_id)
    if membership is None:
        # Hide project existence/details from non-members.
        raise not_found("Project not found.")
    return membership


def require_project_manager(db: Session, *, project_id: UUID, user_id: UUID) -> ProjectMember:
    membership = require_project_member(db, project_id=project_id, user_id=user_id)
    if membership.role != "manager":
        raise forbidden("Manager role is required for this action.")
    return membership


def require_task_assignee(db: Session, *, task: Task, user_id: UUID) -> None:
    if task.assignee_id != user_id:
        raise forbidden("Only the current task assignee can perform this action.")


def can_manage_task(membership: ProjectMember) -> bool:
    return membership.role == "manager"
