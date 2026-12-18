from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "password123"},
    )
    assert r.status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, login.json()["user"]


def test_project_and_task_idor_hidden_as_404(client: TestClient):
    owner_h, _ = _auth(client, "idor-owner@example.com", "Owner")
    other_h, _ = _auth(client, "idor-other@example.com", "Other")

    # project owned by owner
    proj = client.post(
        "/api/v1/projects", headers=owner_h, json={"name": "Secret", "description": ""}
    )
    assert proj.status_code == 201
    pid = proj.json()["id"]

    # non-member cannot read project
    r = client.get(f"/api/v1/projects/{pid}", headers=other_h)
    assert r.status_code == 404
    assert r.json()["code"] == "NOT_FOUND"

    # create task as owner
    # need assignee (owner)
    me = client.get("/api/v1/auth/me", headers=owner_h).json()
    task = client.post(
        f"/api/v1/projects/{pid}/tasks",
        headers=owner_h,
        json={
            "title": "T1",
            "description": "",
            "assignee_id": me["id"],
            "status": "todo",
            "priority": "medium",
        },
    )
    assert task.status_code == 201
    tid = task.json()["id"]

    # outsider cannot read task by id (no leak)
    r2 = client.get(f"/api/v1/tasks/{tid}", headers=other_h)
    assert r2.status_code == 404

    # outsider cannot post update to task (no leak)
    r3 = client.post(
        f"/api/v1/tasks/{tid}/updates",
        headers=other_h,
        json={
            "completed_work": "x",
            "current_work": "y",
            "status": "todo",
            "priority": "low",
            "blocker": "none",
            "next_step": "z",
        },
    )
    assert r3.status_code == 404

    # random ids also 404
    missing = client.get(f"/api/v1/projects/{uuid4()}", headers=owner_h)
    assert missing.status_code == 404
