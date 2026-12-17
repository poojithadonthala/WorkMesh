"""Knowledge (RAG) API routes (Stage 8)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from workmesh.api.deps import get_current_user
from workmesh.auth.models import User
from workmesh.db.session import get_db
from workmesh.knowledge import service as knowledge_service
from workmesh.knowledge.indexer import rebuild_project_index

router = APIRouter(prefix="/api/v1", tags=["knowledge"])


class AskRequest(BaseModel):
    question: str


class RebuildRequest(BaseModel):
    project_id: UUID


@router.post("/projects/{project_id}/knowledge/ask")
def ask_project_knowledge(
    project_id: UUID,
    payload: AskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return knowledge_service.answer_project_question(
        db, project_id=project_id, actor_id=current_user.id, question=payload.question
    )


@router.post("/projects/{project_id}/knowledge/rebuild")
def rebuild_project_knowledge(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from workmesh.core.authorization import require_project_member

    require_project_member(db, project_id=project_id, user_id=current_user.id)
    result = rebuild_project_index(db, project_id=project_id)
    return result
