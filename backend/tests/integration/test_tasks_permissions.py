from __future__ import annotations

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


def _create_project(client: TestClient, headers: dict[str, str], name: str = "Proj") -> str:
    r = client.post("/api/v1/projects", headers=headers, json={"name": name, "description": ""})
    assert r.status_code == 201
    return r.json()["id"]


def _add_member(client: TestClient, project_id: str, manager_h: dict[str, str], email: str) -> None:
    r = client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=manager_h,
        json={"email": email, "role": "employee"},
    )
    assert r.status_code == 201


def test_task_permission_matrix_manager_employee_non_member(client: TestClient) -> None:
    mgr_h, mgr = _auth(client, "mgr@example.com", "Manager")
    emp_h, emp = _auth(client, "emp@example.com", "Employee")
    other_h, other = _auth(client, "other@example.com", "Other")
    out_h, _outsider = _auth(client, "outsider@example.com", "Outsider")

    project_id = _create_project(client, mgr_h)
    _add_member(client, project_id, mgr_h, "emp@example.com")
    _add_member(client, project_id, mgr_h, "other@example.com")

    # Manager can create/assign task
    create = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=mgr_h,
        json={
            "title": "Develop login API",
            "description": "Implement login endpoint",
            "assignee_id": emp["id"],
            "status": "todo",
            "priority": "high",
        },
    )
    assert create.status_code == 201
    task = create.json()
    task_id = task["id"]
    assert task["assignee_id"] == emp["id"]
    assert task["status"] == "todo"
    assert task["priority"] == "high"

    # Project members can list/get
    lst = client.get(f"/api/v1/projects/{project_id}/tasks", headers=emp_h)
    assert lst.status_code == 200
    assert lst.json()["items"][0]["id"] == task_id
    detail = client.get(f"/api/v1/tasks/{task_id}", headers=other_h)
    assert detail.status_code == 200
    assert detail.json()["project"]["id"] == project_id
    assert detail.json()["assignee"]["id"] == emp["id"]

    # Employee (assignee) can change status only for own assigned task
    status_ok = client.patch(
        f"/api/v1/tasks/{task_id}", headers=emp_h, json={"status": "in_progress"}
    )
    assert status_ok.status_code == 200
    assert status_ok.json()["status"] == "in_progress"

    # Employee cannot change priority or assignee
    bad_priority = client.patch(f"/api/v1/tasks/{task_id}", headers=emp_h, json={"priority": "low"})
    assert bad_priority.status_code == 403
    assert bad_priority.json()["code"] == "FORBIDDEN"

    bad_reassign = client.patch(
        f"/api/v1/tasks/{task_id}", headers=emp_h, json={"assignee_id": other["id"]}
    )
    assert bad_reassign.status_code == 403
    assert bad_reassign.json()["code"] == "FORBIDDEN"

    # Non-assignee employee cannot change status on someone else's task
    other_status = client.patch(
        f"/api/v1/tasks/{task_id}", headers=other_h, json={"status": "blocked"}
    )
    assert other_status.status_code == 403
    assert other_status.json()["code"] == "FORBIDDEN"

    # Manager can reassign and change priority
    mgr_update = client.patch(
        f"/api/v1/tasks/{task_id}",
        headers=mgr_h,
        json={"assignee_id": other["id"], "priority": "medium", "status": "blocked"},
    )
    assert mgr_update.status_code == 200
    body = mgr_update.json()
    assert body["assignee_id"] == other["id"]
    assert body["priority"] == "medium"
    assert body["status"] == "blocked"

    # After reassignment, new assignee can change status; old assignee cannot
    new_assignee_status = client.patch(
        f"/api/v1/tasks/{task_id}", headers=other_h, json={"status": "completed"}
    )
    assert new_assignee_status.status_code == 200
    assert new_assignee_status.json()["status"] == "completed"

    old_assignee_status = client.patch(
        f"/api/v1/tasks/{task_id}", headers=emp_h, json={"status": "todo"}
    )
    assert old_assignee_status.status_code == 403

    # Non-member cannot access project tasks (no existence leak)
    non_member_list = client.get(f"/api/v1/projects/{project_id}/tasks", headers=out_h)
    assert non_member_list.status_code == 404
    assert non_member_list.json()["code"] == "NOT_FOUND"

    non_member_get = client.get(f"/api/v1/tasks/{task_id}", headers=out_h)
    assert non_member_get.status_code == 404
    assert non_member_get.json()["code"] == "NOT_FOUND"

    non_member_patch = client.patch(
        f"/api/v1/tasks/{task_id}", headers=out_h, json={"status": "todo"}
    )
    assert non_member_patch.status_code == 404


def test_create_task_rejects_non_member_assignee(client: TestClient) -> None:
    mgr_h, _mgr = _auth(client, "mgr2@example.com", "Manager2")
    _emp_h, emp = _auth(client, "emp2@example.com", "Employee2")
    project_id = _create_project(client, mgr_h)

    # emp2 is not a project member
    r = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=mgr_h,
        json={
            "title": "Task",
            "description": "",
            "assignee_id": emp["id"],
            "status": "todo",
            "priority": "low",
        },
    )
    assert r.status_code == 400
    assert r.json()["code"] == "INVALID_ASSIGNEE"


def test_employee_cannot_create_task(client: TestClient) -> None:
    mgr_h, _mgr = _auth(client, "mgr3@example.com", "Manager3")
    emp_h, emp = _auth(client, "emp3@example.com", "Employee3")
    project_id = _create_project(client, mgr_h)
    _add_member(client, project_id, mgr_h, "emp3@example.com")

    r = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=emp_h,
        json={
            "title": "Nope",
            "description": "",
            "assignee_id": emp["id"],
            "status": "todo",
            "priority": "low",
        },
    )
    assert r.status_code == 403
    assert r.json()["code"] == "FORBIDDEN"
