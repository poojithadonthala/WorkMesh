from __future__ import annotations

import jwt
import pytest

from workmesh.config import settings
from workmesh.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_and_verify() -> None:
    password = "password123"
    hashed = hash_password(password)
    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_jwt_sign_and_validate_contains_subject_and_expiry() -> None:
    token = create_access_token("user-123", expires_minutes=5)
    payload = decode_access_token(token)
    assert payload["sub"] == "user-123"
    assert "iat" in payload
    assert "exp" in payload
    assert payload["exp"] > payload["iat"]


def test_jwt_expired_token_is_rejected() -> None:
    token = create_access_token("user-123", expires_minutes=-1)
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_jwt_invalid_token_is_rejected() -> None:
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token("not-a-token")


def test_jwt_wrong_secret_is_rejected() -> None:
    token = jwt.encode(
        {"sub": "user-123"},
        "wrong-test-secret-key-that-is-at-least-32-bytes-long",
        algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)

