from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

TaskStatus = Literal["todo", "in_progress", "blocked", "completed"]
TaskPriority = Literal["low", "medium", "high"]


class TaskCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    assignee_id: UUID
    status: TaskStatus
    priority: TaskPriority


class TaskPatchRequest(BaseModel):
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    assignee_id: UUID | None = None


class TaskOut(BaseModel):
    id: UUID
    project_id: UUID
    title: str
    description: str
    assignee_id: UUID
    status: TaskStatus
    priority: TaskPriority
    created_by: UUID
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserSummary(BaseModel):
    id: UUID
    email: str
    full_name: str


class ProjectSummary(BaseModel):
    id: UUID
    name: str


class TaskDetailOut(TaskOut):
    project: ProjectSummary
    assignee: UserSummary


class TaskListResponse(BaseModel):
    items: list[TaskOut]
    limit: int
    offset: int
