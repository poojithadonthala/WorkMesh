"""Text chunking for RAG (deterministic, overlap)."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    text: str
    ordinal: int


def _hash_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8", errors="ignore")).hexdigest()[:24]


def chunk_text(text: str, *, max_chars: int = 1200, overlap: int = 120) -> list[Chunk]:
    """Split text into overlapping chunks. Returns stable chunk IDs by content hash."""
    text = (text or "").strip()
    if not text:
        return []
    if max_chars <= 0:
        max_chars = 1200
    overlap = max(0, min(overlap, max_chars - 1)) if max_chars > 1 else 0

    chunks: list[Chunk] = []
    start = 0
    ordinal = 0
    while start < len(text):
        end = min(len(text), start + max_chars)
        piece = text[start:end].strip()
        if piece:
            cid = f"{_hash_text(piece)}-{ordinal}"
            chunks.append(Chunk(chunk_id=cid, text=piece, ordinal=ordinal))
            ordinal += 1
        if end >= len(text):
            break
        start = end - overlap
        if start < 0:
            start = 0
        # Avoid infinite loop if overlap >= max_chars
        if start >= end:
            start = end
    return chunks
