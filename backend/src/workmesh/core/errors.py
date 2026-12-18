from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status


def error_payload(
    detail: str, code: str, field_errors: list[dict[str, str]] | None = None
) -> dict[str, Any]:
    payload: dict[str, Any] = {"detail": detail, "code": code}
    if field_errors:
        payload["field_errors"] = field_errors
    return payload


def http_error(
    status_code: int,
    detail: str,
    code: str,
    field_errors: list[dict[str, str]] | None = None,
    headers: dict[str, str] | None = None,
) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail=error_payload(detail, code, field_errors),
        headers=headers,
    )


def unauthorized(detail: str = "Authentication required.") -> HTTPException:
    return http_error(status.HTTP_401_UNAUTHORIZED, detail, "UNAUTHORIZED")


def forbidden(detail: str = "You do not have permission to perform this action.") -> HTTPException:
    return http_error(status.HTTP_403_FORBIDDEN, detail, "FORBIDDEN")


def not_found(detail: str = "Resource not found.") -> HTTPException:
    return http_error(status.HTTP_404_NOT_FOUND, detail, "NOT_FOUND")


def conflict(detail: str, code: str = "CONFLICT") -> HTTPException:
    return http_error(status.HTTP_409_CONFLICT, detail, code)
