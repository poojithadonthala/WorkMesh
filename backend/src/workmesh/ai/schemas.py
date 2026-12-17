"""Pydantic schemas for AI endpoints (Stage 7)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

AIClassificationLabel = Literal["Development", "Testing", "Research", "Deployment", "Blocker"]
EvidenceAssessmentResult = Literal["Pending review", "Evidence supported", "Needs clarification"]


class ClassificationResponse(BaseModel):
    label: AIClassificationLabel
    confidence: float = Field(ge=0.0, le=1.0)
    rationale: str
    evidence_used: list[str] = Field(default_factory=list)
    uncertainty: str
    ai_generated: bool = True
    requires_human_review: bool = True
    model: str
    created_at: datetime


class SummaryRequest(BaseModel):
    project_id: UUID
    # Optional: limit to recent N updates (service may cap)
    max_updates: int = Field(default=20, ge=1, le=100)


class SummaryResponse(BaseModel):
    summary_text: str
    covered_scope: str
    uncertainty: str
    ai_generated: bool = True
    requires_human_review: bool = True
    model: str
    created_at: datetime


class EvidenceAssessmentResponse(BaseModel):
    result: EvidenceAssessmentResult
    rationale: str
    uncertainty: str
    ai_generated: bool = True
    requires_human_review: bool = True
    model: str
    created_at: datetime
