"""Gemini transport safety: keys stay out of URLs and logs."""

from __future__ import annotations

import logging
from typing import Any

from workmesh.ai import embeddings, gemini_client
from workmesh.ai.config import ai_settings

TEST_KEY = "unit-test-gemini-key-do-not-log"


class _FakeResponse:
    def __init__(self, payload: dict[str, Any]) -> None:
        self.status_code = 200
        self._payload = payload

    def json(self) -> dict[str, Any]:
        return self._payload


class _RecordingClient:
    def __init__(self, payload: dict[str, Any], calls: list[dict[str, Any]]) -> None:
        self._payload = payload
        self._calls = calls

    def __enter__(self) -> _RecordingClient:
        return self

    def __exit__(self, *_args: object) -> bool:
        return False

    def post(self, url: str, **kwargs: Any) -> _FakeResponse:
        self._calls.append({"url": url, **kwargs})
        return _FakeResponse(self._payload)


def _configure(monkeypatch: Any) -> None:
    monkeypatch.setattr(ai_settings, "ai_features_enabled", True)
    monkeypatch.setattr(ai_settings, "gemini_api_key", TEST_KEY)
    monkeypatch.setattr(ai_settings, "gemini_model", "test-model")


def test_gemini_text_uses_header_and_does_not_log_key(
    monkeypatch: Any, caplog: Any
) -> None:
    _configure(monkeypatch)
    calls: list[dict[str, Any]] = []
    payload = {
        "candidates": [{"content": {"parts": [{"text": "grounded answer"}]}}],
        "usageMetadata": {
            "promptTokenCount": 10,
            "candidatesTokenCount": 4,
            "totalTokenCount": 14,
        },
    }
    monkeypatch.setattr(
        gemini_client.httpx,
        "Client",
        lambda **_kwargs: _RecordingClient(payload, calls),
    )

    with caplog.at_level(logging.INFO, logger="workmesh.ai.gemini_client"):
        text = gemini_client.call_gemini_text("system", "user prompt", max_retries=0)

    assert text == "grounded answer"
    assert len(calls) == 1
    assert "?key=" not in calls[0]["url"]
    assert TEST_KEY not in calls[0]["url"]
    assert calls[0]["headers"]["x-goog-api-key"] == TEST_KEY
    assert "Gemini request completed" in caplog.text
    assert TEST_KEY not in caplog.text
    assert "user prompt" not in caplog.text


def test_gemini_embeddings_use_header_and_no_key_in_url(monkeypatch: Any) -> None:
    _configure(monkeypatch)
    calls: list[dict[str, Any]] = []
    payload = {"embedding": {"values": [0.1, 0.2, 0.3]}}
    monkeypatch.setattr(
        embeddings.httpx,
        "Client",
        lambda **_kwargs: _RecordingClient(payload, calls),
    )

    vectors = embeddings.embed_texts(["project question"])

    assert vectors == [[0.1, 0.2, 0.3]]
    assert len(calls) == 1
    assert "?key=" not in calls[0]["url"]
    assert TEST_KEY not in calls[0]["url"]
    assert calls[0]["headers"]["x-goog-api-key"] == TEST_KEY
