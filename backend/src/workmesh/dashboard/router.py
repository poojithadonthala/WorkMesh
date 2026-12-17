from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from workmesh.auth.deps import get_current_user
from workmesh.auth.models import User
from workmesh.dashboard import service
from workmesh.dashboard.schemas import ActivityListResponse, ActivityOut, DashboardOut
from workmesh.db.session import get_db

router = APIRouter(prefix="/api/v1/projects", tags=["dashboard"])


@router.get("/{project_id}/dashboard", response_model=DashboardOut)
def get_dashboard(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> DashboardOut:
    data = service.get_dashboard(db, project_id=project_id, actor_id=current_user.id)
    return DashboardOut.model_validate(data)


@router.get("/{project_id}/activity", response_model=ActivityListResponse)
def list_activity(
    project_id: UUID,
    member_id: UUID | None = None,
    task_id: UUID | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ActivityListResponse:
    items = service.list_activity(
        db,
        project_id=project_id,
        actor_id=current_user.id,
        member_id=member_id,
        task_id=task_id,
        limit=limit,
        offset=offset,
    )
    return ActivityListResponse(
        items=[ActivityOut.model_validate(item) for item in items],
        limit=limit,
        offset=offset,
    )
