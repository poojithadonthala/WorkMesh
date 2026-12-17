from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from workmesh.tasks.schemas import TaskPriority
from workmesh.updates.schemas import WorkUpdateOut


class ProjectSummary(BaseModel):
    id: UUID
    name: str


class ActorSummary(BaseModel):
    id: UUID
    full_name: str


class TaskRef(BaseModel):
    id: UUID
    title: str


class ActivityOut(BaseModel):
    type: str
    actor: ActorSummary
    task: TaskRef
    created_at: datetime
    update_id: UUID | None = None
    status: str | None = None
    blocker: str | None = None


class ActivityListResponse(BaseModel):
    items: list[ActivityOut]
    limit: int
    offset: int


class TaskSummary(BaseModel):
    total: int
    todo: int
    in_progress: int
    blocked: int
    completed: int


class LatestBlockerOut(BaseModel):
    blocker: str
    created_at: datetime
    author: ActorSummary


class BlockedTaskOut(BaseModel):
    id: UUID
    title: str
    assignee: str
    priority: TaskPriority
    latest_blocker_update: LatestBlockerOut | None = None


class DashboardOut(BaseModel):
    project: ProjectSummary
    task_summary: TaskSummary
    blocked_tasks: list[BlockedTaskOut]
    recent_updates: list[WorkUpdateOut]
    recent_activity: list[ActivityOut]
