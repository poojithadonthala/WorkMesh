"""Unit tests for validation/pagination helpers (T077)."""

from __future__ import annotations

import pytest

from workmesh.core.pagination import (
    MAX_LIMIT,
    MIN_LIMIT,
    normalize_limit,
    normalize_offset,
)
from workmesh.core.validation import (
    normalize_email,
    validate_email,
    validate_evidence_reference_url,
    validate_password,
    validate_project_name,
    validate_task_title,
    validate_work_update_text,
)


def test_normalize_email_trims_and_lowers():
    assert normalize_email("  User@Example.COM  ") == "user@example.com"


def test_validate_email_rejects_invalid():
    with pytest.raises(ValueError):
        validate_email("not-an-email")
    with pytest.raises(ValueError):
        validate_email("")


def test_validate_password_bounds():
    with pytest.raises(ValueError):
        validate_password("short")
    with pytest.raises(ValueError):
        validate_password("a" * 129)
    assert validate_password("a" * 8) == "a" * 8


def test_validate_project_name_bounds():
    with pytest.raises(ValueError):
        validate_project_name("")
    with pytest.raises(ValueError):
        validate_project_name("a" * 121)
    assert validate_project_name("  ShopEase  ") == "ShopEase"


def test_validate_task_title_bounds():
    with pytest.raises(ValueError):
        validate_task_title("")
    assert validate_task_title("T" * 200) == "T" * 200


def test_validate_work_update_text_bounds():
    with pytest.raises(ValueError):
        validate_work_update_text("", field_name="Blocker")
    with pytest.raises(ValueError):
        validate_work_update_text("x" * 5001, field_name="Blocker")
    assert validate_work_update_text("ok", field_name="Blocker") == "ok"


def test_validate_evidence_reference_url():
    assert validate_evidence_reference_url(None) is None
    assert validate_evidence_reference_url("  ") is None
    with pytest.raises(ValueError):
        validate_evidence_reference_url("ftp://example.com/file")
    with pytest.raises(ValueError):
        validate_evidence_reference_url("http://" + "a" * 2100)
    assert validate_evidence_reference_url("https://example.com/a") == "https://example.com/a"


def test_normalize_limit_offset():
    assert normalize_limit(None) == 20
    assert normalize_limit(0) == MIN_LIMIT
    assert normalize_limit(999) == MAX_LIMIT
    assert normalize_limit(50) == 50
    assert normalize_offset(None) == 0
    assert normalize_offset(-1) == 0
    assert normalize_offset(5) == 5
