from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from workmesh.auth.deps import get_current_user
from workmesh.auth.models import User
from workmesh.db.session import get_db
from workmesh.tasks import service
from workmesh.tasks.schemas import (
    ProjectSummary,
    TaskCreateRequest,
    TaskDetailOut,
    TaskListResponse,
    TaskOut,
    TaskPatchRequest,
    UserSummary,
)

router = APIRouter(prefix="/api/v1", tags=["tasks"])


@router.post("/projects/{project_id}/tasks", response_model=TaskOut, status_code=201)
def create_task(
    project_id: UUID,
    payload: TaskCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TaskOut:
    task = service.create_task(db, project_id=project_id, actor_id=current_user.id, payload=payload)
    return TaskOut.model_validate(task)


@router.get("/projects/{project_id}/tasks", response_model=TaskListResponse)
def list_tasks(
    project_id: UUID,
    status: str | None = Query(default=None, pattern="^(todo|in_progress|blocked|completed)$"),
    priority: str | None = Query(default=None, pattern="^(low|medium|high)$"),
    assignee_id: UUID | None = None,
    mine: bool = False,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TaskListResponse:
    items = service.list_tasks(
        db,
        project_id=project_id,
        actor_id=current_user.id,
        status=status,
        priority=priority,
        assignee_id=assignee_id,
        mine=mine,
        limit=limit,
        offset=offset,
    )
    return TaskListResponse(
        items=[TaskOut.model_validate(t) for t in items],
        limit=limit,
        offset=offset,
    )


@router.get("/tasks/{task_id}", response_model=TaskDetailOut)
def get_task(
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TaskDetailOut:
    task, project, assignee = service.get_task_detail(db, task_id=task_id, actor_id=current_user.id)
    return TaskDetailOut(
        id=task.id,
        project_id=task.project_id,
        title=task.title,
        description=task.description,
        assignee_id=task.assignee_id,
        status=task.status,
        priority=task.priority,
        created_by=task.created_by,
        created_at=task.created_at,
        updated_at=task.updated_at,
        project=ProjectSummary(id=project.id, name=project.name),
        assignee=UserSummary(id=assignee.id, email=assignee.email, full_name=assignee.full_name),
    )


@router.patch("/tasks/{task_id}", response_model=TaskOut)
def patch_task(
    task_id: UUID,
    payload: TaskPatchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> TaskOut:
    task = service.patch_task(db, task_id=task_id, actor_id=current_user.id, payload=payload)
    return TaskOut.model_validate(task)
