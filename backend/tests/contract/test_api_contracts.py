"""Contract tests for validation/pagination JSON responses (T077)."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_validation_error_shape_on_invalid_registration(client: TestClient):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": "bad", "full_name": "", "password": "short"},
    )
    assert res.status_code == 400
    body = res.json()
    assert body.get("code") == "VALIDATION_ERROR"
    assert "detail" in body
    assert "field_errors" in body
    assert isinstance(body["field_errors"], list)
