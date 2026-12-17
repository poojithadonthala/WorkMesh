from __future__ import annotations

from datetime import datetime
from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import BaseModel, field_validator

TaskStatus = Literal["todo", "in_progress", "blocked", "completed"]
TaskPriority = Literal["low", "medium", "high"]
EvidenceVerificationStatus = Literal[
    "unverified", "pending_review", "evidence_supported", "needs_clarification"
]


class EvidenceCreateRequest(BaseModel):
    reference_url: str | None = None
    document_text: str | None = None

    @field_validator("reference_url", mode="before")
    @classmethod
    def validate_reference_url(cls, value: object) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("reference_url must be a string")
        url = value.strip()
        if not url:
            raise ValueError("reference_url must be a valid HTTP/HTTPS URL")
        if len(url) > 2048:
            raise ValueError("reference_url must be at most 2048 characters")
        parts = urlsplit(url)
        if parts.scheme not in {"http", "https"} or not parts.netloc:
            raise ValueError("reference_url must be a valid HTTP/HTTPS URL")
        return url

    @field_validator("document_text", mode="before")
    @classmethod
    def validate_document_text(cls, value: object) -> str | None:
        if value is None:
            return None
        if not isinstance(value, str):
            raise ValueError("document_text must be a string")
        text = value.strip()
        if not text:
            raise ValueError("document_text must be 1-50000 characters when provided")
        if len(text) > 50000:
            raise ValueError("document_text must be at most 50000 characters")
        return text


class WorkUpdateCreateRequest(BaseModel):
    completed_work: str
    current_work: str
    status: TaskStatus
    priority: TaskPriority
    blocker: str
    next_step: str
    evidence: EvidenceCreateRequest | None = None

    @field_validator("completed_work", "current_work", "blocker", "next_step", mode="before")
    @classmethod
    def validate_required_text(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("Field is required")
        text = value.strip()
        if not text:
            raise ValueError("Field is required")
        if len(text) > 5000:
            raise ValueError("Field must be at most 5000 characters")
        return text


class AuthorSummary(BaseModel):
    id: UUID
    full_name: str


class EvidenceOut(BaseModel):
    id: UUID
    reference_url: str | None = None
    document_text: str | None = None
    verification_status: EvidenceVerificationStatus


class WorkUpdateOut(BaseModel):
    id: UUID
    project_id: UUID
    task_id: UUID
    author: AuthorSummary
    completed_work: str
    current_work: str
    status: TaskStatus
    priority: TaskPriority
    blocker: str
    next_step: str
    evidence: list[EvidenceOut]
    created_at: datetime
    message: str | None = None


class WorkUpdateListResponse(BaseModel):
    items: list[WorkUpdateOut]
    limit: int
    offset: int


class WorkUpdateCommentCreateRequest(BaseModel):
    body: str

    @field_validator("body", mode="before")
    @classmethod
    def validate_body(cls, value: object) -> str:
        if not isinstance(value, str):
            raise ValueError("Comment is required")
        text = value.strip()
        if not text:
            raise ValueError("Comment is required")
        if len(text) > 2000:
            raise ValueError("Comment must be at most 2000 characters")
        return text


class WorkUpdateCommentOut(BaseModel):
    id: UUID
    work_update_id: UUID
    project_id: UUID
    author: AuthorSummary
    body: str
    created_at: datetime
