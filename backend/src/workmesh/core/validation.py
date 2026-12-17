"""Common validation helpers (T076).

These helpers centralize rules referenced by specs (trim, length bounds, email normalization).
"""

from __future__ import annotations

import re
from urllib.parse import urlsplit

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(value: str) -> str:
    return value.strip().lower()


def validate_email(value: str) -> str:
    v = normalize_email(value)
    if not v or not EMAIL_RE.match(v):
        raise ValueError("Invalid email address.")
    if len(v) > 320:
        raise ValueError("Email must be at most 320 characters.")
    return v


def validate_password(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("Password is required.")
    if len(value) < 8 or len(value) > 128:
        raise ValueError("Password must be 8-128 characters.")
    return value


def validate_project_name(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("Project name is required.")
    v = value.strip()
    if len(v) < 1 or len(v) > 120:
        raise ValueError("Project name must be 1-120 characters.")
    return v


def validate_project_description(value: str | None) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("Project description must be a string.")
    v = value.strip()
    if len(v) > 2000:
        raise ValueError("Project description must be at most 2000 characters.")
    return v


def validate_task_title(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("Task title is required.")
    v = value.strip()
    if len(v) < 1 or len(v) > 200:
        raise ValueError("Task title must be 1-200 characters.")
    return v


def validate_task_description(value: str | None) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("Task description must be a string.")
    v = value.strip()
    if len(v) > 5000:
        raise ValueError("Task description must be at most 5000 characters.")
    return v


def validate_work_update_text(value: str, *, field_name: str = "Field") -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} is required.")
    v = value.strip()
    if len(v) < 1 or len(v) > 5000:
        raise ValueError(f"{field_name} must be 1-5000 characters.")
    return v


def validate_evidence_reference_url(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("reference_url must be a string.")
    v = value.strip()
    if not v:
        return None
    if len(v) > 2048:
        raise ValueError("reference_url must be at most 2048 characters.")
    parts = urlsplit(v)
    if parts.scheme not in {"http", "https"} or not parts.netloc:
        raise ValueError("reference_url must be a valid HTTP/HTTPS URL.")
    return v


def validate_evidence_document_text(value: str | None) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("document_text must be a string.")
    v = value.strip()
    if not v:
        return None
    if len(v) < 1 or len(v) > 50000:
        raise ValueError("document_text must be 1-50000 characters when provided.")
    return v
