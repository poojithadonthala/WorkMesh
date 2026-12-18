from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from workmesh.api.deps import get_current_user
from workmesh.auth.models import User
from workmesh.db.session import get_db
from workmesh.projects import service
from workmesh.projects.schemas import (
    AddMemberRequest,
    ProjectCreateRequest,
    ProjectDetailOut,
    ProjectListItem,
    ProjectListResponse,
    ProjectMemberListItem,
    ProjectMemberListResponse,
    ProjectMemberOut,
    ProjectOut,
)

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(
    payload: ProjectCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project, _membership = service.create_project(
        db, creator=current_user, name=payload.name, description=payload.description
    )
    return ProjectOut.model_validate(project)


@router.get("", response_model=ProjectListResponse)
def list_projects(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = service.list_projects_for_user(db, user_id=current_user.id, limit=limit, offset=offset)
    return ProjectListResponse(
        items=[
            ProjectListItem(id=p.id, name=p.name, description=p.description, my_role=role)
            for p, role in rows
        ],
        limit=limit,
        offset=offset,
    )


@router.get("/{project_id}", response_model=ProjectDetailOut)
def get_project(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project, role = service.get_project_for_member(
        db, project_id=project_id, user_id=current_user.id
    )
    return ProjectDetailOut(
        id=project.id,
        name=project.name,
        description=project.description,
        created_by=project.created_by,
        created_at=project.created_at,
        my_role=role,
    )


@router.post("/{project_id}/members", response_model=ProjectMemberOut, status_code=201)
def add_project_member(
    project_id: UUID,
    payload: AddMemberRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    member, user, _existed = service.add_project_member_direct(
        db,
        project_id=project_id,
        actor_user_id=current_user.id,
        email=str(payload.email),
        role=payload.role,
    )
    return ProjectMemberOut(
        id=member.id,
        project_id=member.project_id,
        user_id=member.user_id,
        email=user.email,
        full_name=user.full_name,
        designation=user.designation,
        employee_id=user.employee_id,
        role=member.role,
        joined_at=member.joined_at,
        source=member.source,
        message="Member added to project.",
    )


@router.get("/{project_id}/members", response_model=ProjectMemberListResponse)
def list_project_members(
    project_id: UUID,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = service.list_project_members(
        db, project_id=project_id, user_id=current_user.id, limit=limit, offset=offset
    )
    items = [
        ProjectMemberListItem(
            id=member.id,
            project_id=member.project_id,
            user_id=member.user_id,
            email=user.email,
            full_name=user.full_name,
            designation=user.designation,
            employee_id=user.employee_id,
            role=member.role,
            joined_at=member.joined_at,
            source=member.source,
        )
        for member, user in rows
    ]
    return ProjectMemberListResponse(items=items, limit=limit, offset=offset)
