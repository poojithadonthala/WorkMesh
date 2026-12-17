"""AI/ML feature configuration (Stage 7).

All AI features are gated behind AI_FEATURES_ENABLED. Secrets come from env only.
"""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AISettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    ai_features_enabled: bool = Field(default=False, alias="AI_FEATURES_ENABLED")
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-1.5-flash", alias="GEMINI_MODEL")
    gemini_embedding_model: str = Field(
        default="gemini-embedding-001",
        alias="GEMINI_EMBEDDING_MODEL",
    )
    ai_provider_timeout_seconds: float = Field(default=30.0, alias="AI_PROVIDER_TIMEOUT_SECONDS")


ai_settings = AISettings()
