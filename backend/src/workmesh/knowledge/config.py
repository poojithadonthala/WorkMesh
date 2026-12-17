"""Knowledge (RAG) configuration (Stage 8). Feature-flagged and isolated."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class KnowledgeSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    rag_features_enabled: bool = Field(default=False, alias="RAG_FEATURES_ENABLED")
    chroma_persist_dir: str = Field(default="./.chroma_workmesh", alias="CHROMA_PERSIST_DIR")
    rag_chunk_max_chars: int = Field(default=1200, alias="RAG_CHUNK_MAX_CHARS")
    rag_chunk_overlap_chars: int = Field(default=120, alias="RAG_CHUNK_OVERLAP_CHARS")
    rag_top_k: int = Field(default=6, alias="RAG_TOP_K")
    rag_min_score: float = Field(default=0.0, alias="RAG_MIN_SCORE")


knowledge_settings = KnowledgeSettings()
