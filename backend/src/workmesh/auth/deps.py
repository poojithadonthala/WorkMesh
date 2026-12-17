from __future__ import annotations

from uuid import UUID

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from workmesh.auth.models import User
from workmesh.core.errors import unauthorized
from workmesh.core.security import decode_access_token
from workmesh.db.session import get_db

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if creds is None or not creds.credentials:
        raise unauthorized("Authentication required.")
    token = creds.credentials
    try:
        payload = decode_access_token(token)
    except jwt.ExpiredSignatureError:
        raise unauthorized("Authentication token has expired.") from None
    except jwt.InvalidTokenError:
        raise unauthorized("Invalid authentication token.") from None

    sub = payload.get("sub")
    if not sub:
        raise unauthorized("Invalid authentication token.")
    try:
        user_id = UUID(str(sub))
    except ValueError:
        raise unauthorized("Invalid authentication token.") from None

    user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if not user or not user.is_active:
        raise unauthorized("Authentication required.")
    token_version = payload.get("ver", 0)
    if not isinstance(token_version, int) or token_version != user.auth_version:
        raise unauthorized("Your sign-in has expired. Please sign in again.")
    return user
