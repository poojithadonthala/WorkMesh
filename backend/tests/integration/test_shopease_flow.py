"""ShopEase end-to-end integration flow (T081)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.fixtures.shopease import create_shopease_fixture


def test_shopease_flow_basic(client: TestClient):
    fx = create_shopease_fixture(client)

    # Manager creates task assigned to employee
    task = client.post(
        f"/api/v1/projects/{fx.project_id}/tasks",
        json={
            "title": "Develop login API",
            "description": "Implement login",
            "assignee_id": fx.employee_user["id"],
            "status": "todo",
            "priority": "high",
        },
        headers=fx.manager_headers,
    )
    assert task.status_code == 201, task.text
    task_id = task.json()["id"]

    # Employee submits update
    upd = client.post(
        f"/api/v1/tasks/{task_id}/updates",
        json={
            "completed_work": "Registration API",
            "current_work": "Login API",
            "status": "in_progress",
            "priority": "high",
            "blocker": "Need password reset clarification.",
            "next_step": "Finish login validation.",
        },
        headers=fx.employee_headers,
    )
    assert upd.status_code == 201, upd.text

    # Dashboard shows data
    dash = client.get(
        f"/api/v1/projects/{fx.project_id}/dashboard",
        headers=fx.manager_headers,
    )
    assert dash.status_code == 200, dash.text
    body = dash.json()
    assert "task_summary" in body or "tasks" in body or "blocked_tasks" in body
