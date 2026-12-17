"""ChromaDB persistent store (derived index). Project-isolated via metadata filters."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import chromadb
from chromadb.config import Settings

from workmesh.knowledge.config import knowledge_settings


class RagStore:
    def __init__(self, persist_dir: str | None = None) -> None:
        self._persist_dir = persist_dir or knowledge_settings.chroma_persist_dir
        Path(self._persist_dir).mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(
            path=self._persist_dir, settings=Settings(anonymized_telemetry=False)
        )
        self._col = self._client.get_or_create_collection(
            name="workmesh_knowledge",
            metadata={"hnsw:space": "cosine"},
        )

    def upsert(
        self,
        *,
        ids: list[str],
        documents: list[str],
        metadatas: list[dict[str, Any]],
        embeddings: list[list[float]],
    ) -> None:
        if not ids:
            return
        self._col.upsert(ids=ids, documents=documents, metadatas=metadatas, embeddings=embeddings)

    def query(
        self,
        *,
        project_id: str,
        query_embedding: list[float],
        top_k: int = 6,
    ) -> dict[str, Any]:
        res = self._col.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            where={"project_id": project_id},
            include=["documents", "metadatas", "distances"],
        )
        return res

    def delete_by_source_prefix(self, project_id: str, source_prefix: str) -> None:
        # Best-effort: fetch ids with where filter and delete
        try:
            existing = self._col.get(
                where={"project_id": project_id, "source_prefix": source_prefix}
            )
            ids = existing.get("ids") or []
            if ids:
                self._col.delete(ids=ids)
        except Exception:  # noqa: BLE001
            # Fallback: no-op if not supported
            pass

    def rebuild_project(self, project_id: str) -> None:
        try:
            existing = self._col.get(where={"project_id": project_id})
            ids = existing.get("ids") or []
            if ids:
                self._col.delete(ids=ids)
        except Exception:
            pass


_rag_store: RagStore | None = None


def get_rag_store() -> RagStore:
    global _rag_store
    if _rag_store is None:
        _rag_store = RagStore()
    return _rag_store
