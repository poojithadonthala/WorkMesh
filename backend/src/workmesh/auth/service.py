from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from workmesh.auth.models import User
from workmesh.auth.schemas import (
    ChangePasswordRequest,
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
)
from workmesh.core.errors import conflict, unauthorized
from workmesh.core.security import hash_password, normalize_email, verify_password


def register_user(db: Session, payload: RegisterRequest) -> User:
    email = normalize_email(str(payload.email))
    full_name = payload.full_name.strip()
    if not full_name:
        # defensive; schema min_length handles most cases
        raise ValueError("full_name required")
    existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if existing:
        raise conflict("An account with this email already exists.", "EMAIL_ALREADY_REGISTERED")

    user = User(
        email=email,
        full_name=full_name,
        designation=payload.designation,
        employee_id=payload.employee_id,
        password_hash=hash_password(payload.password),
        is_active=True,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise conflict(
            "An account with this email already exists.", "EMAIL_ALREADY_REGISTERED"
        ) from None
    db.refresh(user)
    return user


def authenticate_user(db: Session, payload: LoginRequest) -> User:
    email = normalize_email(str(payload.email))
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise unauthorized("Invalid email or password.")
    return user


def update_profile(db: Session, *, user: User, payload: ProfileUpdateRequest) -> User:
    fields = payload.model_fields_set
    if "full_name" in fields and payload.full_name is not None:
        user.full_name = payload.full_name
    if "designation" in fields:
        user.designation = payload.designation
    if "employee_id" in fields:
        user.employee_id = payload.employee_id
    db.commit()
    db.refresh(user)
    return user


def change_password(db: Session, *, user: User, payload: ChangePasswordRequest) -> None:
    if not verify_password(payload.current_password, user.password_hash):
        raise unauthorized("Current password is incorrect.")
    if verify_password(payload.new_password, user.password_hash):
        raise conflict(
            "Choose a password different from your current password.",
            "PASSWORD_UNCHANGED",
        )
    user.password_hash = hash_password(payload.new_password)
    user.auth_version += 1
    db.commit()
