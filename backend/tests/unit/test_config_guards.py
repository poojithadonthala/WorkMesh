"""Configuration guards that prevent shipping development secrets."""

from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError

from workmesh.config import (
    DEV_INVITATION_CODE_PEPPER,
    DEV_JWT_SECRET_KEY,
    Settings,
)


def test_production_rejects_default_jwt_secret() -> None:
    with pytest.raises(ValidationError) as exc:
        Settings(
            APP_ENV="production",
            JWT_SECRET_KEY=DEV_JWT_SECRET_KEY,
            INVITATION_CODE_PEPPER="custom-pepper",
        )
    message = str(exc.value)
    assert "Default development secrets" in message
    assert DEV_JWT_SECRET_KEY not in message


def test_production_rejects_default_invitation_pepper() -> None:
    with pytest.raises(ValidationError) as exc:
        Settings(
            APP_ENV="prod",
            JWT_SECRET_KEY="custom-jwt-secret",
            INVITATION_CODE_PEPPER=DEV_INVITATION_CODE_PEPPER,
        )
    assert "Default development secrets" in str(exc.value)


def test_production_accepts_custom_secrets(monkeypatch: Any) -> None:
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    monkeypatch.delenv("INVITATION_CODE_PEPPER", raising=False)
    settings = Settings(
        APP_ENV="production",
        JWT_SECRET_KEY="custom-jwt-secret",
        INVITATION_CODE_PEPPER="custom-pepper",
    )
    assert settings.app_env == "production"


def test_development_allows_defaults() -> None:
    settings = Settings(
        APP_ENV="development",
        JWT_SECRET_KEY=DEV_JWT_SECRET_KEY,
        INVITATION_CODE_PEPPER=DEV_INVITATION_CODE_PEPPER,
    )
    assert settings.jwt_secret_key == DEV_JWT_SECRET_KEY
    assert settings.invitation_code_pepper == DEV_INVITATION_CODE_PEPPER
