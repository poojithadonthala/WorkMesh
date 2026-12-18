"""Non-leaking error responses for infrastructure failures."""

from __future__ import annotations

import asyncio
import json

from sqlalchemy.exc import SQLAlchemyError
from starlette.requests import Request

from workmesh.main import app, database_exception_handler


def test_database_handler_registered() -> None:
    assert app.exception_handlers[SQLAlchemyError] is database_exception_handler


def test_database_failure_returns_generic_503() -> None:
    request = Request({"type": "http", "method": "GET", "path": "/", "headers": []})
    response = asyncio.run(database_exception_handler(request, SQLAlchemyError("dsn=secret")))

    assert response.status_code == 503
    assert response.headers["retry-after"] == "1"
    assert json.loads(response.body) == {
        "detail": "Database service is temporarily unavailable.",
        "code": "DATABASE_UNAVAILABLE",
    }
    assert "secret" not in response.body.decode()
