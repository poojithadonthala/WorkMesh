from __future__ import annotations

from fastapi.testclient import TestClient


def _register(client: TestClient, email: str, full_name: str) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": full_name, "password": "password123"},
    )
    assert response.status_code == 201, response.text


def _token(client: TestClient, email: str, password: str = "password123") -> str:
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_profile_password_and_project_member_visibility(client: TestClient) -> None:
    _register(client, "manager@example.com", "Manager One")
    _register(client, "employee@example.com", "Employee One")
    _register(client, "outsider@example.com", "Outside Member")
    manager_headers = {"Authorization": f"Bearer {_token(client, 'manager@example.com')}"}
    employee_headers = {"Authorization": f"Bearer {_token(client, 'employee@example.com')}"}
    outsider_headers = {"Authorization": f"Bearer {_token(client, 'outsider@example.com')}"}

    profile = client.patch(
        "/api/v1/auth/me",
        headers=employee_headers,
        json={
            "full_name": "Employee One Updated",
            "designation": "Quality Engineer",
            "employee_id": "EMP-204",
        },
    )
    assert profile.status_code == 200, profile.text
    body = profile.json()
    assert body["full_name"] == "Employee One Updated"
    assert body["designation"] == "Quality Engineer"
    assert body["employee_id"] == "EMP-204"

    project = client.post(
        "/api/v1/projects",
        headers=manager_headers,
        json={"name": "Shared profile visibility", "description": ""},
    )
    assert project.status_code == 201, project.text
    project_id = project.json()["id"]
    added = client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=manager_headers,
        json={"email": "employee@example.com", "role": "employee"},
    )
    assert added.status_code == 201, added.text
    added_body = added.json()
    assert added_body["designation"] == "Quality Engineer"
    assert added_body["employee_id"] == "EMP-204"

    members = client.get(f"/api/v1/projects/{project_id}/members", headers=manager_headers)
    assert members.status_code == 200, members.text
    employee = next(
        item for item in members.json()["items"] if item["email"] == "employee@example.com"
    )
    assert employee["designation"] == "Quality Engineer"
    assert employee["employee_id"] == "EMP-204"

    hidden = client.get(f"/api/v1/projects/{project_id}/members", headers=outsider_headers)
    assert hidden.status_code == 404

    # The self-profile endpoint has no user ID parameter; a member cannot edit another member.
    changed = client.patch(
        "/api/v1/auth/me",
        headers=manager_headers,
        json={"designation": "Project Lead", "employee_id": "MGR-001"},
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["employee_id"] == "MGR-001"
    refreshed = client.get(f"/api/v1/projects/{project_id}/members", headers=manager_headers)
    unchanged_employee = next(
        item for item in refreshed.json()["items"] if item["email"] == "employee@example.com"
    )
    assert unchanged_employee["designation"] == "Quality Engineer"
    assert unchanged_employee["employee_id"] == "EMP-204"


def test_change_password_requires_current_password_and_only_updates_own_account(
    client: TestClient,
) -> None:
    _register(client, "password@example.com", "Password User")
    headers = {"Authorization": f"Bearer {_token(client, 'password@example.com')}"}

    rejected = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "wrongpass123", "new_password": "newpassword456"},
    )
    assert rejected.status_code == 401

    changed = client.post(
        "/api/v1/auth/change-password",
        headers=headers,
        json={"current_password": "password123", "new_password": "newpassword456"},
    )
    assert changed.status_code == 200
    assert changed.json()["message"] == "Your password has been changed. Please sign in again."
    stale_session = client.get("/api/v1/auth/me", headers=headers)
    assert stale_session.status_code == 401
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "password@example.com", "password": "password123"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "password@example.com", "password": "newpassword456"},
        ).status_code
        == 200
    )
