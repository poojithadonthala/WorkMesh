"""Gemini provider adapter.

- Uses environment-based configuration (no keys in code).
- Enforces timeouts and bounded retries for transient failures only.
- Never logs prompts/keys; returns structured errors.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any

import httpx

from workmesh.ai.config import ai_settings

logger = logging.getLogger(__name__)
_TRANSIENT_STATUS_CODES = {408, 429, 500, 502, 503, 504}


class AIProviderError(RuntimeError):
    """Raised when the AI provider fails after retries or on permanent errors."""


def _is_transient(status_code: int | None) -> bool:
    if status_code is None:
        return False
    return status_code in _TRANSIENT_STATUS_CODES


def _extract_text_from_gemini_response(data: dict[str, Any]) -> str:
    """Best-effort extraction of text from Gemini generateContent response."""
    try:
        candidates = data.get("candidates") or []
        if not candidates:
            return ""
        content = candidates[0].get("content") or {}
        parts = content.get("parts") or []
        texts = [p.get("text", "") for p in parts if isinstance(p, dict)]
        return "\n".join(t for t in texts if t).strip()
    except Exception:
        return ""


def call_gemini_text(
    system_prompt: str,
    user_prompt: str,
    *,
    max_retries: int = 2,
    temperature: float = 0.2,
) -> str:
    """Call Gemini generateContent and return text with bounded retries."""
    if not ai_settings.ai_features_enabled:
        raise AIProviderError("AI features are disabled.")

    api_key = ai_settings.gemini_api_key
    if not api_key:
        raise AIProviderError("AI provider is not configured.")

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{ai_settings.gemini_model}:generateContent"
    )
    # Send the key in a header so it is not captured in URL logs or proxy access logs.
    headers = {"x-goog-api-key": api_key}

    payload = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": temperature},
    }

    timeout = ai_settings.ai_provider_timeout_seconds
    last_err: Exception | None = None

    for attempt in range(max_retries + 1):
        try:
            started_at = time.perf_counter()
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(url, json=payload, headers=headers)
            elapsed_ms = round((time.perf_counter() - started_at) * 1000, 2)

            if resp.status_code >= 400:
                try:
                    error_data = resp.json().get("error", {})
                    error_status = error_data.get("status", "UNKNOWN")
                    error_message = error_data.get("message", "No details")
                except Exception:
                    error_status = "UNKNOWN"
                    error_message = "Unparseable provider response"

                if _is_transient(resp.status_code) and attempt < max_retries:
                    time.sleep(0.5 * (2**attempt))
                    continue

                raise AIProviderError(
                    f"Gemini HTTP {resp.status_code} ({error_status}): {error_message[:300]}"
                )

            data = resp.json()
            text = _extract_text_from_gemini_response(data)

            if not text:
                raise AIProviderError("AI provider returned empty output.")

            usage = data.get("usageMetadata", {})
            # Log only non-sensitive usage metadata; never log prompts, keys or responses.
            logger.info(
                "Gemini request completed model=%s prompt_tokens=%s output_tokens=%s "
                "total_tokens=%s latency_ms=%s http_status=%s",
                ai_settings.gemini_model,
                usage.get("promptTokenCount", "unknown"),
                usage.get("candidatesTokenCount", "unknown"),
                usage.get("totalTokenCount", "unknown"),
                elapsed_ms,
                resp.status_code,
            )

            return text

        except (httpx.TimeoutException, httpx.TransportError) as e:
            last_err = e

            if attempt < max_retries:
                time.sleep(0.5 * (2**attempt))
                continue

            raise AIProviderError("AI provider is unavailable or timed out.") from e

        except AIProviderError:
            raise

        except Exception as e:
            raise AIProviderError("AI provider request failed.") from e

    raise AIProviderError("AI provider request failed.") from last_err


def call_gemini_json(
    system_prompt: str,
    user_prompt: str,
    *,
    max_retries: int = 2,
) -> dict[str, Any]:
    """Call Gemini and parse JSON output.

    Retries transient provider failures only.
    Does not retry validation or JSON parse errors.
    """
    text = call_gemini_text(
        system_prompt,
        user_prompt,
        max_retries=max_retries,
        temperature=0.2,
    )

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")

        if start >= 0 and end > start:
            return json.loads(text[start : end + 1])

        raise AIProviderError("AI output was not valid JSON.") from None
