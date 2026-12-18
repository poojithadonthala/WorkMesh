from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

ProjectRole = Literal["manager", "employee"]


class ProjectCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)


class ProjectOut(BaseModel):
    id: UUID
    name: str
    description: str
    created_by: UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class ProjectListItem(BaseModel):
    id: UUID
    name: str
    description: str
    my_role: ProjectRole


class ProjectListResponse(BaseModel):
    items: list[ProjectListItem]
    limit: int
    offset: int


class ProjectDetailOut(ProjectOut):
    my_role: ProjectRole


class AddMemberRequest(BaseModel):
    email: EmailStr
    role: ProjectRole = "employee"


class ProjectMemberOut(BaseModel):
    id: UUID
    project_id: UUID
    user_id: UUID
    email: EmailStr
    full_name: str
    designation: str | None = None
    employee_id: str | None = None
    role: ProjectRole
    joined_at: datetime
    source: str
    message: str | None = None


class ProjectMemberListItem(BaseModel):
    id: UUID
    project_id: UUID
    user_id: UUID
    email: EmailStr
    full_name: str
    designation: str | None = None
    employee_id: str | None = None
    role: ProjectRole
    joined_at: datetime
    source: str


class ProjectMemberListResponse(BaseModel):
    items: list[ProjectMemberListItem]
    limit: int
    offset: int
