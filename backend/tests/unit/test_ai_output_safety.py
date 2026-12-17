"""AI output safety tests (T067).

Verifies:
- Allowed classification labels only
- Uncertainty is present when model omits it
- No "correctness proven" claims in generated fields (basic sanity checks)
"""

from __future__ import annotations

from unittest.mock import patch

import pytest

from workmesh.ai import service as ai_service
from workmesh.ai.config import ai_settings
from workmesh.ai.prompts import ALLOWED_CLASSIFICATION_LABELS


def test_classification_rejects_invalid_label():
    # Simulate provider returning an invalid label
    fake = {
        "label": "NotARealLabel",
        "confidence": 0.9,
        "rationale": "r",
        "evidence_used": [],
        "uncertainty": "some",
    }
    with patch("workmesh.ai.service.call_gemini_json", return_value=fake):
        with patch.object(ai_settings, "ai_features_enabled", True):
            with patch.object(ai_settings, "gemini_model", "test-model"):
                with pytest.raises(Exception) as exc:
                    ai_service.classify_update_text(text="did some work")
    msg = str(exc.value).lower()
    assert "invalid classification label" in msg or "forbidden" in msg


def test_classification_allows_only_allowed_labels():
    # Ensure our allowed set is exactly the spec set
    assert set(ALLOWED_CLASSIFICATION_LABELS) == {
        "Development",
        "Testing",
        "Research",
        "Deployment",
        "Blocker",
    }


def test_classification_normalizes_confidence_and_uncertainty():
    fake = {
        "label": "Development",
        "confidence": 5.0,  # out of range
        "rationale": "",
        "evidence_used": "not-a-list",
        "uncertainty": "",
    }
    with patch("workmesh.ai.service.call_gemini_json", return_value=fake):
        with patch.object(ai_settings, "ai_features_enabled", True):
            with patch.object(ai_settings, "gemini_model", "test-model"):
                res = ai_service.classify_update_text(text="implemented feature X")
    assert res.label == "Development"
    assert 0.0 <= res.confidence <= 1.0
    assert res.uncertainty  # should be filled
    assert res.ai_generated is True
    assert res.requires_human_review is True


def test_no_correctness_claim_language_in_basic_fields():
    # Basic guard: our prompts instruct no correctness claims; this test checks we don't add them
    fake = {
        "label": "Testing",
        "confidence": 0.8,
        "rationale": "Ran unit tests based on provided notes.",
        "evidence_used": ["update text"],
        "uncertainty": "Did not see test logs.",
    }
    with patch("workmesh.ai.service.call_gemini_json", return_value=fake):
        with patch.object(ai_settings, "ai_features_enabled", True):
            with patch.object(ai_settings, "gemini_model", "test-model"):
                res = ai_service.classify_update_text(text="ran tests")
    combined = (res.rationale + " " + res.uncertainty).lower()
    assert "proved correct" not in combined
    assert "proven correct" not in combined
    assert "code is correct" not in combined
    assert "guaranteed correct" not in combined
