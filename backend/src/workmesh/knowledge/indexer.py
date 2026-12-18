"""Knowledge indexing from PostgreSQL (approved sources)."""

from __future__ import annotations

import hashlib
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from workmesh.ai.embeddings import EmbeddingProviderError, embed_texts
from workmesh.knowledge.chunking import chunk_text
from workmesh.knowledge.config import knowledge_settings
from workmesh.knowledge.store import get_rag_store
from workmesh.tasks.models import Task
from workmesh.updates.models import Evidence, WorkUpdate


def _doc_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()


def build_indexable_docs(db: Session, *, project_id: UUID) -> list[dict[str, Any]]:
    """Build documents from tasks, work updates, and evidence text (no URLs crawled)."""
    docs: list[dict[str, Any]] = []

    # Tasks
    tasks = db.execute(select(Task).where(Task.project_id == project_id)).scalars().all()
    for t in tasks:
        text = (
            f"Task: {t.title}\nDescription: {t.description or ''}\n"
            f"Status: {t.status} Priority: {t.priority}"
        )
        docs.append(
            {
                "source_type": "task",
                "source_id": str(t.id),
                "title": t.title[:200],
                "text": text,
                "created_at": t.created_at.isoformat() if t.created_at else "",
            }
        )

    # Work updates + evidence text
    updates = (
        db.execute(
            select(WorkUpdate)
            .where(WorkUpdate.project_id == project_id)
            .order_by(WorkUpdate.created_at.desc())
        )
        .scalars()
        .all()
    )
    for u in updates:
        text = (
            f"WorkUpdate ({u.created_at.isoformat() if u.created_at else ''}):\n"
            f"Completed: {u.completed_work}\nCurrent: {u.current_work}\n"
            f"Status: {u.status} Priority: {u.priority}\nBlocker: {u.blocker}\n"
            f"Next: {u.next_step}"
        )
        docs.append(
            {
                "source_type": "work_update",
                "source_id": str(u.id),
                "title": f"Work update {u.id}",
                "text": text,
                "created_at": u.created_at.isoformat() if u.created_at else "",
            }
        )
        # Evidence document_text only (no URL crawling)
        evidences = (
            db.execute(select(Evidence).where(Evidence.work_update_id == u.id)).scalars().all()
        )
        for ev in evidences:
            if ev.document_text and ev.document_text.strip():
                docs.append(
                    {
                        "source_type": "evidence_text",
                        "source_id": str(ev.id),
                        "title": f"Evidence for update {u.id}",
                        "text": ev.document_text.strip()[:50000],
                        "created_at": ev.created_at.isoformat() if ev.created_at else "",
                    }
                )
    return docs


def rebuild_project_index(db: Session, *, project_id: UUID) -> dict[str, Any]:
    """Rebuild Chroma index for a project from PostgreSQL sources."""
    store = get_rag_store()
    store.rebuild_project(str(project_id))

    docs = build_indexable_docs(db, project_id=project_id)
    if not docs:
        return {"project_id": str(project_id), "indexed_docs": 0, "chunks": 0}

    all_ids: list[str] = []
    all_texts: list[str] = []
    all_metas: list[dict[str, Any]] = []

    for d in docs:
        chunks = chunk_text(
            d["text"],
            max_chars=knowledge_settings.rag_chunk_max_chars,
            overlap=knowledge_settings.rag_chunk_overlap_chars,
        )
        for ch in chunks:
            chunk_id = f"{project_id}:{d['source_type']}:{d['source_id']}:{ch.chunk_id}"
            all_ids.append(chunk_id)
            all_texts.append(ch.text)
            all_metas.append(
                {
                    "project_id": str(project_id),
                    "source_type": d["source_type"],
                    "source_id": d["source_id"],
                    "title": d.get("title", "")[:200],
                    "created_at": d.get("created_at", ""),
                    "source_prefix": f"{d['source_type']}:{d['source_id']}",
                }
            )

    if not all_texts:
        return {"project_id": str(project_id), "indexed_docs": len(docs), "chunks": 0}

    try:
        embeddings = embed_texts(all_texts)
    except EmbeddingProviderError as e:
        raise RuntimeError("Embedding provider failed during index rebuild.") from e

    # Filter out empty embeddings
    ids_f, texts_f, metas_f, embs_f = [], [], [], []
    for i, emb in enumerate(embeddings):
        if emb:
            ids_f.append(all_ids[i])
            texts_f.append(all_texts[i])
            metas_f.append(all_metas[i])
            embs_f.append(emb)
    if not ids_f:
        return {
            "project_id": str(project_id),
            "indexed_docs": len(docs),
            "chunks": 0,
            "warning": "no embeddings produced",
        }

    store.upsert(ids=ids_f, documents=texts_f, metadatas=metas_f, embeddings=embs_f)
    return {"project_id": str(project_id), "indexed_docs": len(docs), "chunks": len(ids_f)}
