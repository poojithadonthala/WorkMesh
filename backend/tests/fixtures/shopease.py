"""ShopEase end-to-end test fixtures (T080)."""

from __future__ import annotations

from dataclasses import dataclass

from fastapi.testclient import TestClient


@dataclass
class ShopEaseFixture:
    project_id: str
    manager_headers: dict[str, str]
    manager_user: dict
    employee_headers: dict[str, str]
    employee_user: dict


def create_shopease_fixture(client: TestClient) -> ShopEaseFixture:
    # Register manager + employee
    r1 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "shopease_mgr@example.com",
            "full_name": "ShopEase Manager",
            "password": "password123",
        },
    )
    assert r1.status_code == 201, r1.text
    r2 = client.post(
        "/api/v1/auth/register",
        json={
            "email": "shopease_emp@example.com",
            "full_name": "ShopEase Employee",
            "password": "password123",
        },
    )
    assert r2.status_code == 201, r2.text

    # Login
    lm = client.post(
        "/api/v1/auth/login",
        json={"email": "shopease_mgr@example.com", "password": "password123"},
    )
    assert lm.status_code == 200
    le = client.post(
        "/api/v1/auth/login",
        json={"email": "shopease_emp@example.com", "password": "password123"},
    )
    assert le.status_code == 200

    mgr_tok = lm.json()["access_token"]
    emp_tok = le.json()["access_token"]
    mgr_user = lm.json()["user"]
    emp_user = le.json()["user"]

    mgr_headers = {"Authorization": f"Bearer {mgr_tok}"}
    emp_headers = {"Authorization": f"Bearer {emp_tok}"}

    # Create project
    proj = client.post(
        "/api/v1/projects",
        json={"name": "ShopEase", "description": "ShopEase workspace"},
        headers=mgr_headers,
    )
    assert proj.status_code == 201, proj.text
    project_id = proj.json()["id"]

    # Add employee directly (approved)
    add = client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"email": "shopease_emp@example.com", "role": "employee"},
        headers=mgr_headers,
    )
    assert add.status_code == 201, add.text

    return ShopEaseFixture(
        project_id=project_id,
        manager_headers=mgr_headers,
        manager_user=mgr_user,
        employee_headers=emp_headers,
        employee_user=emp_user,
    )
