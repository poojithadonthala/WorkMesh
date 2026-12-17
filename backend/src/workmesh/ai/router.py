"""AI API routes (Stage 7).

Endpoints are feature-flagged and require authentication + project authorization where applicable.
All responses are labeled AI-generated and require human review.
"""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from workmesh.ai import service as ai_service
from workmesh.ai.schemas import (
    ClassificationResponse,
    EvidenceAssessmentResponse,
    SummaryRequest,
    SummaryResponse,
)
from workmesh.api.deps import get_current_user
from workmesh.auth.models import User
from workmesh.db.session import get_db

router = APIRouter(prefix="/api/v1", tags=["ai"])


@router.post("/updates/{update_id}/classify", response_model=ClassificationResponse)
def classify_update(
    update_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Fetch update to enforce authz and build text
    from workmesh.core.authorization import require_project_member
    from workmesh.core.errors import not_found
    from workmesh.updates.models import WorkUpdate

    row = db.get(WorkUpdate, update_id)
    if not row:
        raise not_found("Work update not found.")
    require_project_member(db, project_id=row.project_id, user_id=current_user.id)
    text = (
        f"Completed: {row.completed_work}\n"
        f"Current: {row.current_work}\n"
        f"Status: {row.status}\n"
        f"Priority: {row.priority}\n"
        f"Blocker: {row.blocker}\n"
        f"Next step: {row.next_step}\n"
    )
    return ai_service.classify_update_text(text=text)


@router.post("/projects/{project_id}/ai/summaries", response_model=SummaryResponse)
def create_project_summary(
    project_id: UUID,
    payload: SummaryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Ensure path/body consistency
    if payload.project_id != project_id:
        from workmesh.core.errors import not_found

        raise not_found("Project not found.")
    return ai_service.summarize_project_updates(
        db, project_id=project_id, actor_id=current_user.id, max_updates=payload.max_updates
    )


@router.get("/updates/{update_id}/ai-assessment", response_model=EvidenceAssessmentResponse)
def get_update_ai_assessment(
    update_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return ai_service.assess_update_evidence(db, update_id=update_id, actor_id=current_user.id)
