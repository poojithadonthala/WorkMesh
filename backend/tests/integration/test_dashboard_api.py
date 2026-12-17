from __future__ import annotations

import time

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "password123"},
    )
    assert r.status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    assert login.status_code == 200
    body = login.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, body["user"]


def _create_project(client: TestClient, headers: dict[str, str], name: str) -> str:
    r = client.post("/api/v1/projects", headers=headers, json={"name": name, "description": ""})
    assert r.status_code == 201
    return r.json()["id"]


def _add_employee(
    client: TestClient, project_id: str, manager_h: dict[str, str], email: str
) -> None:
    r = client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=manager_h,
        json={"email": email, "role": "employee"},
    )
    assert r.status_code == 201


def _create_task(
    client: TestClient,
    project_id: str,
    manager_h: dict[str, str],
    assignee_id: str,
    title: str,
    *,
    status: str = "todo",
    priority: str = "medium",
) -> str:
    r = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=manager_h,
        json={
            "title": title,
            "description": "",
            "assignee_id": assignee_id,
            "status": status,
            "priority": priority,
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _submit(
    client: TestClient,
    task_id: str,
    headers: dict[str, str],
    *,
    current_work: str,
    blocker: str,
    status: str = "in_progress",
) -> None:
    r = client.post(
        f"/api/v1/tasks/{task_id}/updates",
        headers=headers,
        json={
            "completed_work": "Completed setup",
            "current_work": current_work,
            "status": status,
            "priority": "high",
            "blocker": blocker,
            "next_step": "Continue work",
        },
    )
    assert r.status_code == 201, r.text


def test_dashboard_summary_blocked_tasks_and_recent_activity(client: TestClient) -> None:
    mgr_h, mgr = _auth(client, "dash-summary-mgr@example.com", "Dash Manager")
    emp_h, emp = _auth(client, "dash-summary-emp@example.com", "Dash Employee")
    project_id = _create_project(client, mgr_h, "Dashboard Project")
    _add_employee(client, project_id, mgr_h, emp["email"])

    todo_task = _create_task(client, project_id, mgr_h, emp["id"], "Todo task")
    blocked_task = _create_task(
        client, project_id, mgr_h, emp["id"], "Blocked task", status="blocked", priority="high"
    )
    _create_task(
        client, project_id, mgr_h, mgr["id"], "Progress task", status="in_progress", priority="low"
    )

    _submit(
        client,
        blocked_task,
        emp_h,
        current_work="Investigating schema",
        blocker="Waiting on API schema",
        status="blocked",
    )
    time.sleep(0.02)
    _submit(
        client,
        todo_task,
        emp_h,
        current_work="Planning next step",
        blocker="No blocker",
        status="todo",
    )

    for headers in (emp_h, mgr_h):
        r = client.get(f"/api/v1/projects/{project_id}/dashboard", headers=headers)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["project"] == {"id": project_id, "name": "Dashboard Project"}
        assert body["task_summary"] == {
            "total": 3,
            "todo": 1,
            "in_progress": 1,
            "blocked": 1,
            "completed": 0,
        }
        assert len(body["blocked_tasks"]) == 1
        blocked = body["blocked_tasks"][0]
        assert blocked["title"] == "Blocked task"
        assert blocked["assignee"] == "Dash Employee"
        assert blocked["priority"] == "high"
        assert blocked["latest_blocker_update"]["blocker"] == "Waiting on API schema"
        assert blocked["latest_blocker_update"]["author"]["full_name"] == "Dash Employee"
        assert len(body["recent_updates"]) == 2
        assert body["recent_updates"][0]["current_work"] == "Planning next step"
        assert len(body["recent_activity"]) == 2
        assert body["recent_activity"][0]["type"] == "work_update_submitted"
        assert body["recent_activity"][0]["actor"]["full_name"] == "Dash Employee"
        assert body["recent_activity"][0]["task"]["title"] == "Todo task"


def test_activity_filters_and_pagination(client: TestClient) -> None:
    mgr_h, mgr = _auth(client, "dash-filter-mgr@example.com", "Filter Manager")
    emp_h, emp = _auth(client, "dash-filter-emp@example.com", "Filter Employee")
    project_id = _create_project(client, mgr_h, "Filter Project")
    _add_employee(client, project_id, mgr_h, emp["email"])
    task_a = _create_task(client, project_id, mgr_h, emp["id"], "Task A")
    task_b = _create_task(client, project_id, mgr_h, mgr["id"], "Task B")

    _submit(client, task_a, emp_h, current_work="A one", blocker="alpha")
    time.sleep(0.02)
    _submit(client, task_b, mgr_h, current_work="B one", blocker="beta")
    time.sleep(0.02)
    _submit(client, task_a, emp_h, current_work="A two", blocker="gamma")

    base = f"/api/v1/projects/{project_id}/activity"
    all_items = client.get(f"{base}?limit=20&offset=0", headers=mgr_h).json()["items"]
    assert [i["blocker"] for i in all_items] == ["gamma", "beta", "alpha"]

    by_task = client.get(f"{base}?task_id={task_a}&limit=20&offset=0", headers=mgr_h).json()[
        "items"
    ]
    assert [i["blocker"] for i in by_task] == ["gamma", "alpha"]
    by_member = client.get(f"{base}?member_id={emp['id']}&limit=20&offset=0", headers=mgr_h).json()[
        "items"
    ]
    assert [i["blocker"] for i in by_member] == ["gamma", "alpha"]

    first = client.get(f"{base}?limit=1&offset=0", headers=mgr_h)
    assert first.status_code == 200
    assert first.json()["items"][0]["blocker"] == "gamma"
    second = client.get(f"{base}?limit=1&offset=1", headers=mgr_h)
    assert second.status_code == 200
    assert second.json()["items"][0]["blocker"] == "beta"

    for query in ["limit=0", "limit=101", "offset=-1"]:
        r = client.get(f"{base}?{query}", headers=mgr_h)
        assert r.status_code == 400
        assert r.json()["code"] == "VALIDATION_ERROR"


def test_dashboard_member_visibility_and_cross_project_isolation(client: TestClient) -> None:
    mgr_h, mgr = _auth(client, "dash-iso-mgr@example.com", "Isolation Manager")
    emp_h, emp = _auth(client, "dash-iso-emp@example.com", "Isolation Employee")
    outsider_h, _outsider = _auth(client, "dash-iso-outsider@example.com", "Isolation Outsider")
    project_a = _create_project(client, mgr_h, "Isolation A")
    project_b = _create_project(client, mgr_h, "Isolation B")
    _add_employee(client, project_a, mgr_h, emp["email"])

    task_a = _create_task(client, project_a, mgr_h, emp["id"], "A task")
    task_b = _create_task(client, project_b, mgr_h, mgr["id"], "B task")
    _submit(client, task_a, emp_h, current_work="A work", blocker="a-blocker")
    _submit(client, task_b, mgr_h, current_work="B work", blocker="b-blocker")

    assert client.get(f"/api/v1/projects/{project_a}/dashboard", headers=emp_h).status_code == 200
    for path in (
        f"/api/v1/projects/{project_a}/dashboard",
        f"/api/v1/projects/{project_a}/activity",
    ):
        r = client.get(path, headers=outsider_h)
        assert r.status_code == 404
        assert r.json()["code"] == "NOT_FOUND"
    for path in (
        f"/api/v1/projects/{project_b}/dashboard",
        f"/api/v1/projects/{project_b}/activity",
    ):
        r = client.get(path, headers=emp_h)
        assert r.status_code == 404
        assert r.json()["code"] == "NOT_FOUND"

    assert (
        client.get(f"/api/v1/projects/{project_a}/dashboard", headers=outsider_h).status_code == 404
    )

    a_activity = client.get(
        f"/api/v1/projects/{project_a}/activity?limit=20&offset=0", headers=mgr_h
    ).json()["items"]
    b_activity = client.get(
        f"/api/v1/projects/{project_b}/activity?limit=20&offset=0", headers=mgr_h
    ).json()["items"]
    assert [i["blocker"] for i in a_activity] == ["a-blocker"]
    assert [i["blocker"] for i in b_activity] == ["b-blocker"]

    cross = client.get(f"/api/v1/projects/{project_a}/activity?task_id={task_b}", headers=mgr_h)
    assert cross.status_code == 404
    assert cross.json()["code"] == "NOT_FOUND"

    unauth = client.get(f"/api/v1/projects/{project_a}/dashboard")
    assert unauth.status_code == 401
    assert unauth.json()["code"] == "UNAUTHORIZED"
