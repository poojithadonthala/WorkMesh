from __future__ import annotations

from fastapi.testclient import TestClient

from workmesh.core.security import create_access_token


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_protected_endpoint_requires_auth(client: TestClient) -> None:
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 401
    body = r.json()
    assert body["code"] == "UNAUTHORIZED"
    assert "detail" in body


def test_invalid_token_returns_401(client: TestClient) -> None:
    r = client.get("/api/v1/auth/me", headers=_auth_header("not-a-jwt"))
    assert r.status_code == 401
    assert r.json()["code"] == "UNAUTHORIZED"


def test_expired_token_returns_401(client: TestClient) -> None:
    expired = create_access_token("00000000-0000-0000-0000-000000000000", expires_minutes=-1)
    r = client.get("/api/v1/auth/me", headers=_auth_header(expired))
    assert r.status_code == 401
    assert r.json()["code"] == "UNAUTHORIZED"


def test_forbidden_and_not_found_errors_are_consistent_json(client: TestClient) -> None:
    # manager-only endpoint returns 403 for authenticated non-manager member
    mgr = client.post(
        "/api/v1/auth/register",
        json={"email": "mgr@example.com", "full_name": "Mgr", "password": "password123"},
    )
    emp = client.post(
        "/api/v1/auth/register",
        json={"email": "emp@example.com", "full_name": "Emp", "password": "password123"},
    )
    assert mgr.status_code == 201 and emp.status_code == 201

    mgr_login = client.post(
        "/api/v1/auth/login", json={"email": "mgr@example.com", "password": "password123"}
    ).json()
    emp_login = client.post(
        "/api/v1/auth/login", json={"email": "emp@example.com", "password": "password123"}
    ).json()
    mgr_h = {"Authorization": f"Bearer {mgr_login['access_token']}"}
    emp_h = {"Authorization": f"Bearer {emp_login['access_token']}"}

    project = client.post(
        "/api/v1/projects", headers=mgr_h, json={"name": "P", "description": ""}
    ).json()
    pid = project["id"]
    add = client.post(
        f"/api/v1/projects/{pid}/members",
        headers=mgr_h,
        json={"email": "emp@example.com", "role": "employee"},
    )
    assert add.status_code == 201

    forbidden = client.post(f"/api/v1/projects/{pid}/invitations", headers=emp_h, json={})
    assert forbidden.status_code == 403
    fbody = forbidden.json()
    assert fbody["code"] == "FORBIDDEN"
    assert isinstance(fbody["detail"], str)

    # non-member gets 404 (no existence leak) with consistent error shape
    outsider_reg = client.post(
        "/api/v1/auth/register",
        json={"email": "out@example.com", "full_name": "Out", "password": "password123"},
    )
    assert outsider_reg.status_code == 201
    out_login = client.post(
        "/api/v1/auth/login", json={"email": "out@example.com", "password": "password123"}
    ).json()
    out_h = {"Authorization": f"Bearer {out_login['access_token']}"}

    missing = client.get(f"/api/v1/projects/{pid}", headers=out_h)
    assert missing.status_code == 404
    mbody = missing.json()
    assert mbody["code"] == "NOT_FOUND"
    assert isinstance(mbody["detail"], str)
