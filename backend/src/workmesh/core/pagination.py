"""Pagination helpers (T076)."""

from __future__ import annotations

DEFAULT_LIMIT = 20
MIN_LIMIT = 1
MAX_LIMIT = 100
DEFAULT_OFFSET = 0
MIN_OFFSET = 0


def normalize_limit(value: int | None) -> int:
    if value is None:
        return DEFAULT_LIMIT
    if value < MIN_LIMIT:
        return MIN_LIMIT
    if value > MAX_LIMIT:
        return MAX_LIMIT
    return value


def normalize_offset(value: int | None) -> int:
    if value is None:
        return DEFAULT_OFFSET
    if value < MIN_OFFSET:
        return MIN_OFFSET
    return value
