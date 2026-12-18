from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from workmesh.auth import service
from workmesh.auth.deps import get_current_user
from workmesh.auth.models import User
from workmesh.auth.schemas import (
    AuthResponse,
    ChangePasswordRequest,
    ChangePasswordResponse,
    LoginRequest,
    MeResponse,
    ProfileUpdateRequest,
    RegisterRequest,
    RegisterResponse,
    UserPublic,
)
from workmesh.core.rate_limit import RateLimitRule, enforce_rate_limit
from workmesh.core.security import create_access_token
from workmesh.db.session import get_db

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

LOGIN_RATE_LIMIT = RateLimitRule(name="auth_login", limit=5, window_seconds=60)
REGISTER_RATE_LIMIT = RateLimitRule(name="auth_register", limit=10, window_seconds=60)


@router.post("/register", response_model=RegisterResponse, status_code=201)
def register(
    payload: RegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> RegisterResponse:
    enforce_rate_limit(request, REGISTER_RATE_LIMIT)
    user = service.register_user(db, payload)
    return RegisterResponse(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        designation=user.designation,
        employee_id=user.employee_id,
        message="Account created. You can sign in now.",
    )


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> AuthResponse:
    enforce_rate_limit(request, LOGIN_RATE_LIMIT)
    user = service.authenticate_user(db, payload)
    token = create_access_token(
        subject=str(user.id),
        auth_version=user.auth_version,
    )
    return AuthResponse(
        access_token=token,
        token_type="bearer",  # nosec B106
        message="Signed in successfully.",
        user=UserPublic(
            id=str(user.id),
            email=user.email,
            full_name=user.full_name,
            designation=user.designation,
            employee_id=user.employee_id,
        ),
    )


@router.get("/me", response_model=MeResponse)
def me(current_user: User = Depends(get_current_user)) -> MeResponse:
    return MeResponse(
        id=str(current_user.id),
        email=current_user.email,
        full_name=current_user.full_name,
        designation=current_user.designation,
        employee_id=current_user.employee_id,
    )


@router.patch("/me", response_model=MeResponse)
def update_me(
    payload: ProfileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MeResponse:
    user = service.update_profile(db, user=current_user, payload=payload)
    return MeResponse(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        designation=user.designation,
        employee_id=user.employee_id,
    )


@router.post("/change-password", response_model=ChangePasswordResponse)
def change_password(
    payload: ChangePasswordRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ChangePasswordResponse:
    service.change_password(db, user=current_user, payload=payload)
    return ChangePasswordResponse(
        message="Your password has been changed. Please sign in again."
    )
