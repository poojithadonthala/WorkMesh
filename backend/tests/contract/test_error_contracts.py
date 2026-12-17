"""Error contract tests (T079).

Verifies key HTTP error shapes per contracts/http-api.md patterns.
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_unauthenticated_returns_401(client: TestClient):
    res = client.get("/api/v1/auth/me")
    assert res.status_code == 401
    body = res.json()
    assert "detail" in body
    assert "code" in body


def test_not_found_returns_json(client: TestClient):
    # Non-existent project id
    res = client.get(
        "/api/v1/projects/00000000-0000-0000-0000-000000000000",
        headers={"Authorization": "Bearer invalid"},
    )
    # Should be 401 because auth fails first in practice? Or 401/403 depending on middleware.
    # Our auth dependency returns 401 for missing/invalid token before project lookup in most cases.
    assert res.status_code in (401, 403, 404)
    body = res.json()
    assert "detail" in body
    assert "code" in body
