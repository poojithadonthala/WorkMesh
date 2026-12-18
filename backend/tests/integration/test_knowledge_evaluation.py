from workmesh.knowledge.service import _ai_unavailable_response


def test_ai_unavailable_response_is_safe_and_ungrounded():
    result = _ai_unavailable_response(
        project_id="00000000-0000-0000-0000-000000000001",
        error=RuntimeError("provider unavailable"),
        stage="generation",
    )
    assert result["answer"]
    assert result["citations"] == []
    assert result["grounded"] is False
    assert result["failed_stage"] == "generation"
    assert "provider unavailable" not in result["answer"].lower()
