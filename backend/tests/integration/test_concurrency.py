"""Concurrency-related tests (T078).

Checks:
- No duplicate memberships created under race-like repeated attempts (idempotent/conflict behavior)
- Append-only work updates: multiple submissions preserved
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def _register(
    client: TestClient, email: str, full_name: str, password: str = "password123"
) -> dict:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": full_name, "password": password},
    )
    assert res.status_code == 201, res.text
    return res.json()


def _login(client: TestClient, email: str, password: str = "password123") -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_duplicate_pending_request_prevented(client: TestClient):
    _register(client, "mgr_conc@example.com", "Mgr Conc")
    _register(client, "emp_conc@example.com", "Emp Conc")
    mgr_tok = _login(client, "mgr_conc@example.com")

    proj_res = client.post(
        "/api/v1/projects",
        json={"name": "ConcProj", "description": ""},
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert proj_res.status_code == 201, proj_res.text
    project_id = proj_res.json()["id"]

    inv_res = client.post(
        f"/api/v1/projects/{project_id}/invitations",
        json={},
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert inv_res.status_code == 201, inv_res.text
    code = inv_res.json()["code"]

    emp_tok = _login(client, "emp_conc@example.com")
    r1 = client.post(
        "/api/v1/invitations/redeem",
        json={"code": code},
        headers={"Authorization": f"Bearer {emp_tok}"},
    )
    assert r1.status_code == 201, r1.text
    r2 = client.post(
        "/api/v1/invitations/redeem",
        json={"code": code},
        headers={"Authorization": f"Bearer {emp_tok}"},
    )
    assert r2.status_code == 409, r2.text


def test_concurrent_style_multiple_updates_preserved(client: TestClient):
    _register(client, "mgr_upd@example.com", "Mgr Upd")
    emp = _register(client, "emp_upd@example.com", "Emp Upd")
    mgr_tok = _login(client, "mgr_upd@example.com")
    emp_tok = _login(client, "emp_upd@example.com")

    proj_res = client.post(
        "/api/v1/projects",
        json={"name": "UpdProj", "description": ""},
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert proj_res.status_code == 201
    project_id = proj_res.json()["id"]

    add_res = client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"email": "emp_upd@example.com", "role": "employee"},
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert add_res.status_code == 201, add_res.text

    task_res = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        json={
            "title": "Task 1",
            "description": "",
            "assignee_id": str(emp["id"]),
            "status": "todo",
            "priority": "medium",
        },
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert task_res.status_code == 201, task_res.text
    task_id = task_res.json()["id"]

    for i in range(2):
        up = client.post(
            f"/api/v1/tasks/{task_id}/updates",
            json={
                "completed_work": f"done {i}",
                "current_work": f"doing {i}",
                "status": "in_progress",
                "priority": "medium",
                "blocker": "none",
                "next_step": "continue",
            },
            headers={"Authorization": f"Bearer {emp_tok}"},
        )
        assert up.status_code == 201, up.text

    list_res = client.get(
        f"/api/v1/tasks/{task_id}/updates",
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert list_res.status_code == 200
    items = list_res.json().get("items", [])
    assert len(items) >= 2
