"""AI service layer (Stage 7).

- Enforces feature flag and authz at call sites (routers/services that call this).
- Uses Gemini adapter with safe error handling.
- Validates outputs against allowed schemas/labels.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from workmesh.ai.config import ai_settings
from workmesh.ai.gemini_client import AIProviderError, call_gemini_json
from workmesh.ai.prompts import (
    ALLOWED_CLASSIFICATION_LABELS,
    CLASSIFICATION_SYSTEM,
    EVIDENCE_ASSESSMENT_SYSTEM,
    SUMMARY_SYSTEM,
)
from workmesh.ai.schemas import (
    ClassificationResponse,
    EvidenceAssessmentResponse,
    SummaryResponse,
)
from workmesh.core.authorization import require_project_member
from workmesh.core.errors import http_error, not_found
from workmesh.updates.models import Evidence, WorkUpdate


def _now() -> datetime:
    return datetime.now(UTC)


def _ai_unavailable(detail: str = "AI service is temporarily unavailable.") -> None:
    raise http_error(503, detail, "AI_UNAVAILABLE")


def classify_update_text(*, text: str) -> ClassificationResponse:
    if not ai_settings.ai_features_enabled:
        raise http_error(403, "AI features are disabled.", "AI_DISABLED")
    user_prompt = f"Classify this work update text:\n\n{text}\n\nReturn only valid JSON."
    try:
        data = call_gemini_json(CLASSIFICATION_SYSTEM, user_prompt)
    except AIProviderError:
        _ai_unavailable("AI classification is temporarily unavailable.")

    label = data.get("label")
    if label not in ALLOWED_CLASSIFICATION_LABELS:
        _ai_unavailable("AI classification returned an invalid response.")
    confidence = float(data.get("confidence", 0.0))
    confidence = max(0.0, min(1.0, confidence))
    rationale = str(data.get("rationale", "")).strip() or "No rationale provided."
    evidence_used = data.get("evidence_used") or []
    if not isinstance(evidence_used, list):
        evidence_used = [str(evidence_used)]
    uncertainty = str(data.get("uncertainty", "")).strip() or "Uncertainty not specified by model."

    return ClassificationResponse(
        label=label,  # type: ignore[arg-type]
        confidence=confidence,
        rationale=rationale,
        evidence_used=[str(x) for x in evidence_used],
        uncertainty=uncertainty,
        ai_generated=True,
        requires_human_review=True,
        model=ai_settings.gemini_model,
        created_at=_now(),
    )


def summarize_project_updates(
    db: Session, *, project_id: UUID, actor_id: UUID, max_updates: int = 20
) -> SummaryResponse:
    if not ai_settings.ai_features_enabled:
        raise http_error(403, "AI features are disabled.", "AI_DISABLED")
    require_project_member(db, project_id=project_id, user_id=actor_id)

    rows = (
        db.execute(
            select(WorkUpdate)
            .where(WorkUpdate.project_id == project_id)
            .order_by(WorkUpdate.created_at.desc())
            .limit(max_updates)
        )
        .scalars()
        .all()
    )
    if not rows:
        return SummaryResponse(
            summary_text="No work updates available to summarize.",
            covered_scope=f"Project {project_id}, 0 updates",
            uncertainty="No updates were found in the selected scope.",
            ai_generated=True,
            requires_human_review=True,
            model=ai_settings.gemini_model,
            created_at=_now(),
        )

    # Build grounded context (do not send secrets; keep minimal)
    lines: list[str] = []
    for i, r in enumerate(rows, start=1):
        lines.append(
            f"[{i}] created_at={r.created_at.isoformat()} task_id={r.task_id} "
            f"status={r.status} priority={r.priority}\n"
            f"completed_work: {r.completed_work}\n"
            f"current_work: {r.current_work}\n"
            f"blocker: {r.blocker}\n"
            f"next_step: {r.next_step}\n"
        )
    context = "\n---\n".join(lines)
    user_prompt = (
        f"Summarize progress for project {project_id} using ONLY the updates below.\n\n"
        f"{context}\n\nReturn only valid JSON."
    )
    try:
        data = call_gemini_json(SUMMARY_SYSTEM, user_prompt)
    except AIProviderError:
        _ai_unavailable("AI summary is temporarily unavailable.")

    summary_text = str(data.get("summary_text", "")).strip()
    if not summary_text:
        summary_text = "Summary could not be generated from the provided updates."
    covered_scope = (
        str(data.get("covered_scope", "")).strip()
        or f"Project {project_id}, {len(rows)} recent updates"
    )
    uncertainty = (
        str(data.get("uncertainty", "")).strip()
        or "Review required; verify against source updates."
    )

    return SummaryResponse(
        summary_text=summary_text,
        covered_scope=covered_scope,
        uncertainty=uncertainty,
        ai_generated=True,
        requires_human_review=True,
        model=ai_settings.gemini_model,
        created_at=_now(),
    )


def assess_update_evidence(
    db: Session, *, update_id: UUID, actor_id: UUID
) -> EvidenceAssessmentResponse:
    if not ai_settings.ai_features_enabled:
        raise http_error(403, "AI features are disabled.", "AI_DISABLED")
    row = db.get(WorkUpdate, update_id)
    if not row:
        raise not_found("Work update not found.")
    require_project_member(db, project_id=row.project_id, user_id=actor_id)

    evidence_rows = (
        db.execute(select(Evidence).where(Evidence.work_update_id == row.id)).scalars().all()
    )
    evidence_parts: list[str] = []
    for ev in evidence_rows:
        if ev.reference_url:
            evidence_parts.append(f"URL (reference only, not verified): {ev.reference_url}")
        if ev.document_text:
            evidence_parts.append(f"Document text: {ev.document_text[:2000]}")
    evidence_text = "\n".join(evidence_parts) if evidence_parts else "(no evidence provided)"

    user_prompt = (
        "Assess evidence for this work update. Use only the provided information.\n\n"
        f"Update (completed_work): {row.completed_work}\n"
        f"Update (current_work): {row.current_work}\n"
        f"Update (blocker): {row.blocker}\n"
        f"Update (next_step): {row.next_step}\n\n"
        f"Evidence:\n{evidence_text}\n\n"
        "Return only valid JSON with result in "
        "{Pending review, Evidence supported, Needs clarification}."
    )
    try:
        data = call_gemini_json(EVIDENCE_ASSESSMENT_SYSTEM, user_prompt)
    except AIProviderError:
        _ai_unavailable("AI evidence assessment is temporarily unavailable.")

    result = data.get("result")
    allowed = {"Pending review", "Evidence supported", "Needs clarification"}
    if result not in allowed:
        result = "Needs clarification"
    rationale = str(data.get("rationale", "")).strip() or "Assessment requires human review."
    uncertainty = (
        str(data.get("uncertainty", "")).strip() or "Insufficient evidence or model uncertainty."
    )

    return EvidenceAssessmentResponse(
        result=result,  # type: ignore[arg-type]
        rationale=rationale,
        uncertainty=uncertainty,
        ai_generated=True,
        requires_human_review=True,
        model=ai_settings.gemini_model,
        created_at=_now(),
    )
