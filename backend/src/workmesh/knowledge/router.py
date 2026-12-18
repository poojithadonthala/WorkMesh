"""Knowledge (RAG) API routes (Stage 8)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from workmesh.api.deps import get_current_user
from workmesh.auth.models import User
from workmesh.core.errors import http_error
from workmesh.core.rate_limit import RateLimitRule, enforce_rate_limit
from workmesh.db.session import get_db
from workmesh.knowledge import service as knowledge_service
from workmesh.knowledge.indexer import rebuild_project_index

router = APIRouter(prefix="/api/v1", tags=["knowledge"])
KNOWLEDGE_ASK_RATE_LIMIT = RateLimitRule(name="knowledge_ask", limit=10, window_seconds=60)
KNOWLEDGE_REBUILD_RATE_LIMIT = RateLimitRule(name="knowledge_rebuild", limit=3, window_seconds=300)


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class RebuildRequest(BaseModel):
    project_id: UUID


@router.post("/projects/{project_id}/knowledge/ask")
def ask_project_knowledge(
    project_id: UUID,
    payload: AskRequest,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from workmesh.core.authorization import require_project_member

    # Authz before rate-limit to avoid existence/limit side channels for non-members.
    require_project_member(db, project_id=project_id, user_id=current_user.id)
    enforce_rate_limit(request, KNOWLEDGE_ASK_RATE_LIMIT, str(current_user.id), str(project_id))
    return knowledge_service.answer_project_question(
        db, project_id=project_id, actor_id=current_user.id, question=payload.question
    )


@router.post("/projects/{project_id}/knowledge/rebuild")
def rebuild_project_knowledge(
    project_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from workmesh.core.authorization import require_project_member

    require_project_member(db, project_id=project_id, user_id=current_user.id)
    enforce_rate_limit(
        request, KNOWLEDGE_REBUILD_RATE_LIMIT, str(current_user.id), str(project_id)
    )
    try:
        result = rebuild_project_index(db, project_id=project_id)
    except Exception as exc:
        raise http_error(
            503, "Knowledge index rebuild is temporarily unavailable.", "KNOWLEDGE_UNAVAILABLE"
        ) from exc
    return result
