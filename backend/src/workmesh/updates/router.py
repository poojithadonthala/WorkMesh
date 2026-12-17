from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from workmesh.auth.deps import get_current_user
from workmesh.auth.models import User
from workmesh.db.session import get_db
from workmesh.updates import service
from workmesh.updates import services_comments as comment_service
from workmesh.updates.schemas import (
    WorkUpdateCommentCreateRequest,
    WorkUpdateCommentOut,
    WorkUpdateCreateRequest,
    WorkUpdateListResponse,
    WorkUpdateOut,
)

router = APIRouter(prefix="/api/v1", tags=["work-updates"])


@router.post("/tasks/{task_id}/updates", response_model=WorkUpdateOut, status_code=201)
def create_work_update(
    task_id: UUID,
    payload: WorkUpdateCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WorkUpdateOut:
    data = service.create_work_update(
        db, task_id=task_id, actor_id=current_user.id, payload=payload
    )
    return WorkUpdateOut.model_validate(data)


@router.get(
    "/tasks/{task_id}/updates",
    response_model=WorkUpdateListResponse,
    response_model_exclude_none=True,
)
def list_task_updates(
    task_id: UUID,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WorkUpdateListResponse:
    items = service.list_task_updates(
        db, task_id=task_id, actor_id=current_user.id, limit=limit, offset=offset
    )
    return WorkUpdateListResponse(
        items=[WorkUpdateOut.model_validate(i) for i in items], limit=limit, offset=offset
    )


@router.get(
    "/projects/{project_id}/updates",
    response_model=WorkUpdateListResponse,
    response_model_exclude_none=True,
)
def list_project_updates(
    project_id: UUID,
    member_id: UUID | None = None,
    task_id: UUID | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WorkUpdateListResponse:
    items = service.list_project_updates(
        db,
        project_id=project_id,
        actor_id=current_user.id,
        member_id=member_id,
        task_id=task_id,
        limit=limit,
        offset=offset,
    )
    return WorkUpdateListResponse(
        items=[WorkUpdateOut.model_validate(i) for i in items], limit=limit, offset=offset
    )


@router.get("/updates/{update_id}/comments", response_model=list[WorkUpdateCommentOut])
def list_update_comments(
    update_id: UUID,
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[WorkUpdateCommentOut]:
    items = comment_service.list_comments(
        db, update_id=update_id, actor_id=current_user.id, limit=limit, offset=offset
    )
    return [WorkUpdateCommentOut.model_validate(i) for i in items]


@router.post(
    "/updates/{update_id}/comments", response_model=WorkUpdateCommentOut, status_code=201
)
def create_update_comment(
    update_id: UUID,
    payload: WorkUpdateCommentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WorkUpdateCommentOut:
    data = comment_service.create_comment(
        db, update_id=update_id, actor_id=current_user.id, payload=payload
    )
    return WorkUpdateCommentOut.model_validate(data)


@router.patch("/comments/{comment_id}", response_model=WorkUpdateCommentOut)
def edit_update_comment(
    comment_id: UUID,
    payload: WorkUpdateCommentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> WorkUpdateCommentOut:
    data = comment_service.update_comment(
        db, comment_id=comment_id, actor_id=current_user.id, payload=payload
    )
    return WorkUpdateCommentOut.model_validate(data)


@router.delete("/comments/{comment_id}", status_code=204)
def remove_update_comment(
    comment_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    comment_service.delete_comment(db, comment_id=comment_id, actor_id=current_user.id)
