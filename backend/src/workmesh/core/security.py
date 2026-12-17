from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from passlib.context import CryptContext

from workmesh.config import settings

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return _pwd_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return _pwd_context.verify(plain_password, password_hash)


def create_access_token(
    subject: str, expires_minutes: int | None = None, auth_version: int = 0
) -> str:
    expire_minutes = expires_minutes or settings.jwt_access_token_expire_minutes
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "ver": auth_version,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])


def normalize_email(email: str) -> str:
    return email.strip().lower()


def generate_invitation_code() -> str:
    # URL-safe, high-entropy code; plaintext returned once, never stored.
    return secrets.token_urlsafe(24)


def hash_invitation_code(code: str) -> str:
    pepper = settings.invitation_code_pepper.encode("utf-8")
    return hmac.new(pepper, code.encode("utf-8"), hashlib.sha256).hexdigest()


def invitation_code_prefix(code: str) -> str:
    return code[:8]
