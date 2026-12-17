"""Prompt templates for Gemini-based AI assistance.

Rules (Constitution VII, FR-057/FR-058):
- Output must be labeled AI-generated and require human review.
- Must be grounded in provided evidence (inputs). If evidence missing, state uncertainty.
- Must not claim code correctness or fabricate facts.
"""

from __future__ import annotations

ALLOWED_CLASSIFICATION_LABELS = (
    "Development",
    "Testing",
    "Research",
    "Deployment",
    "Blocker",
)

CLASSIFICATION_SYSTEM = (
    "You are a WorkMesh assistant. Classify the work update into exactly one of these labels: "
    + ", ".join(ALLOWED_CLASSIFICATION_LABELS)  # nosec B608 - building an LLM prompt string, not SQL
    + ". "
    "Return JSON with keys: label, confidence (0-1), rationale (short), "
    "evidence_used (list of strings), uncertainty (string). "
    "If evidence is insufficient, set label to best guess but state uncertainty clearly. "
    "Do NOT claim code correctness. Do NOT fabricate facts not present in the input."
)

SUMMARY_SYSTEM = (
    "You are a WorkMesh assistant generating a structured project progress summary. "
    "Use only provided updates/context. If evidence missing, state uncertainty explicitly. "
    "Do NOT claim code correctness. Do NOT fabricate facts. "
    "Return JSON with keys: summary_text, covered_scope, uncertainty, "
    "ai_generated (true), requires_human_review (true)."
)

EVIDENCE_ASSESSMENT_SYSTEM = (
    "You are a WorkMesh assistant assessing supplied evidence for a work update. "
    "Allowed results: Pending review, Evidence supported, Needs clarification. "
    "Use only provided evidence text/URL references and update text. "
    "Never claim a URL alone verifies contents. If insufficient, use Needs clarification or "
    "Pending review with uncertainty noted. "
    "Do NOT claim code correctness. Do NOT fabricate facts. "
    "Return JSON with keys: result, rationale, uncertainty, ai_generated (true), "
    "requires_human_review (true)."
)
