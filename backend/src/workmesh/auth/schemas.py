from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field, field_validator


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=120)
    designation: str | None = Field(default=None, max_length=120)
    employee_id: str | None = Field(default=None, max_length=64)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("designation")
    @classmethod
    def clean_designation(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("employee_id")
    @classmethod
    def clean_employee_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    designation: str | None = Field(default=None, max_length=120)
    employee_id: str | None = Field(default=None, max_length=64)

    @field_validator("full_name")
    @classmethod
    def clean_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Full name must contain at least one non-space character.")
        return cleaned

    @field_validator("designation")
    @classmethod
    def clean_designation(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("employee_id")
    @classmethod
    def clean_employee_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class ChangePasswordResponse(BaseModel):
    message: str


class UserPublic(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    designation: str | None = None
    employee_id: str | None = None


class RegisterResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    designation: str | None = None
    employee_id: str | None = None
    message: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic
    message: str


class MeResponse(BaseModel):
    id: str
    email: EmailStr
    full_name: str
    designation: str | None = None
    employee_id: str | None = None
