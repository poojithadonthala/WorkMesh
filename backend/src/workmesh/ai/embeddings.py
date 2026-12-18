"""Gemini embeddings adapter (text-embedding-004 style)."""

from __future__ import annotations

import time
from typing import Any

import httpx

from workmesh.ai.config import ai_settings

_TRANSIENT_STATUS_CODES = {408, 429, 500, 502, 503, 504}


class EmbeddingProviderError(RuntimeError):
    pass


def _is_transient(status_code: int | None) -> bool:
    if status_code is None:
        return False
    return status_code in _TRANSIENT_STATUS_CODES


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed texts using Gemini embedContent API (batch via multiple calls if needed)."""
    if not ai_settings.ai_features_enabled:
        raise EmbeddingProviderError("AI features are disabled.")
    api_key = ai_settings.gemini_api_key
    if not api_key:
        raise EmbeddingProviderError("AI provider is not configured.")
    # Use embedding model; default commonly text-embedding-004
    model = getattr(ai_settings, "gemini_embedding_model", None) or "text-embedding-004"
    timeout = ai_settings.ai_provider_timeout_seconds

    out: list[list[float]] = []
    for text in texts:
        text = (text or "").strip()
        if not text:
            out.append([])
            continue
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:embedContent"
        )
        # Keep the key out of URLs, which are commonly logged by proxies and clients.
        headers = {"x-goog-api-key": api_key}
        payload = {"model": f"models/{model}", "content": {"parts": [{"text": text}]}}
        last_err: Exception | None = None
        for attempt in range(3):
            try:
                with httpx.Client(timeout=timeout) as client:
                    resp = client.post(url, json=payload, headers=headers)
                if resp.status_code >= 400:
                    if _is_transient(resp.status_code) and attempt < 2:
                        time.sleep(0.5 * (2**attempt))
                        continue
                    raise EmbeddingProviderError("Embedding provider request failed.")
                data: dict[str, Any] = resp.json()
                emb = data.get("embedding") or {}
                values = emb.get("values") or []
                if not isinstance(values, list) or not values:
                    raise EmbeddingProviderError("Embedding provider returned empty vector.")
                out.append([float(x) for x in values])
                break
            except (httpx.TimeoutException, httpx.TransportError) as e:
                last_err = e
                if attempt < 2:
                    time.sleep(0.5 * (2**attempt))
                    continue
                raise EmbeddingProviderError("Embedding provider unavailable or timed out.") from e
            except EmbeddingProviderError:
                raise
            except Exception as e:
                raise EmbeddingProviderError("Embedding provider request failed.") from e
        else:
            raise EmbeddingProviderError("Embedding provider request failed.") from last_err
    return out
