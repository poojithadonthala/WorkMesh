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
    client: TestClient, project_id: str, manager_h: dict[str, str], assignee_id: str, title: str
) -> str:
    r = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        headers=manager_h,
        json={
            "title": title,
            "description": "",
            "assignee_id": assignee_id,
            "status": "todo",
            "priority": "medium",
        },
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def _payload(**overrides) -> dict:
    payload = {
        "completed_work": "Registration API",
        "current_work": "Login API",
        "status": "in_progress",
        "priority": "high",
        "blocker": "Need clarification.",
        "next_step": "Finish validation.",
    }
    payload.update(overrides)
    return payload


def _assert_error(response, status_code: int, code: str) -> dict:
    assert response.status_code == status_code, response.text
    body = response.json()
    assert body["code"] == code
    return body


def test_assignee_and_manager_update_permissions(client: TestClient) -> None:
    mgr_h, mgr = _auth(client, "updates-perm-mgr@example.com", "Permission Manager")
    emp_h, emp = _auth(client, "updates-perm-emp@example.com", "Permission Employee")
    other_h, _other = _auth(client, "updates-perm-other@example.com", "Other Employee")
    outsider_h, _outsider = _auth(client, "updates-perm-outsider@example.com", "Outsider")
    project_id = _create_project(client, mgr_h, "Permission Project")
    _add_employee(client, project_id, mgr_h, emp["email"])
    _add_employee(client, project_id, mgr_h, _other["email"])
    task_id = _create_task(client, project_id, mgr_h, emp["id"], "Assigned task")

    assert (
        client.post(f"/api/v1/tasks/{task_id}/updates", headers=emp_h, json=_payload()).status_code
        == 201
    )

    _assert_error(
        client.post(f"/api/v1/tasks/{task_id}/updates", headers=other_h, json=_payload()),
        403,
        "FORBIDDEN",
    )
    _assert_error(
        client.post(f"/api/v1/tasks/{task_id}/updates", headers=mgr_h, json=_payload()),
        403,
        "FORBIDDEN",
    )

    # Approved members can read the history, including the manager.
    assert client.get(f"/api/v1/tasks/{task_id}/updates", headers=mgr_h).status_code == 200
    assert client.get(f"/api/v1/tasks/{task_id}/updates", headers=other_h).status_code == 200

    _assert_error(
        client.post(f"/api/v1/tasks/{task_id}/updates", headers=outsider_h, json=_payload()),
        404,
        "NOT_FOUND",
    )
    _assert_error(
        client.get(f"/api/v1/tasks/{task_id}/updates", headers=outsider_h), 404, "NOT_FOUND"
    )
    _assert_error(
        client.get(f"/api/v1/projects/{project_id}/updates", headers=outsider_h), 404, "NOT_FOUND"
    )

    # Manager may submit when they are the current assignee.
    manager_task_id = _create_task(client, project_id, mgr_h, mgr["id"], "Manager assigned task")
    manager_update = client.post(
        f"/api/v1/tasks/{manager_task_id}/updates", headers=mgr_h, json=_payload()
    )
    assert manager_update.status_code == 201, manager_update.text
    assert manager_update.json()["author"]["id"] == mgr["id"]


def test_cross_project_isolation(client: TestClient) -> None:
    mgr_h, mgr = _auth(client, "updates-cross-mgr@example.com", "Cross Manager")
    emp_h, emp = _auth(client, "updates-cross-emp@example.com", "Cross Employee")
    project_a = _create_project(client, mgr_h, "Project A")
    project_b = _create_project(client, mgr_h, "Project B")
    _add_employee(client, project_a, mgr_h, emp["email"])

    task_a = _create_task(client, project_a, mgr_h, emp["id"], "A task")
    task_b = _create_task(client, project_b, mgr_h, mgr["id"], "B task")
    assert (
        client.post(f"/api/v1/tasks/{task_a}/updates", headers=emp_h, json=_payload()).status_code
        == 201
    )
    assert (
        client.post(f"/api/v1/tasks/{task_b}/updates", headers=mgr_h, json=_payload()).status_code
        == 201
    )

    # Employee is not a member of project B: no task or project history access.
    _assert_error(client.get(f"/api/v1/tasks/{task_b}/updates", headers=emp_h), 404, "NOT_FOUND")
    _assert_error(
        client.get(f"/api/v1/projects/{project_b}/updates", headers=emp_h), 404, "NOT_FOUND"
    )

    a_items = client.get(f"/api/v1/projects/{project_a}/updates", headers=mgr_h).json()["items"]
    b_items = client.get(f"/api/v1/projects/{project_b}/updates", headers=mgr_h).json()["items"]
    assert len(a_items) == 1
    assert len(b_items) == 1
    assert a_items[0]["project_id"] == project_a
    assert b_items[0]["project_id"] == project_b
    assert a_items[0]["id"] != b_items[0]["id"]

    _assert_error(
        client.get(f"/api/v1/projects/{project_a}/updates?task_id={task_b}", headers=mgr_h),
        404,
        "NOT_FOUND",
    )


def test_validation_and_error_responses(client: TestClient) -> None:
    mgr_h, mgr = _auth(client, "updates-validation-mgr@example.com", "Validation Manager")
    emp_h, emp = _auth(client, "updates-validation-emp@example.com", "Validation Employee")
    project_id = _create_project(client, mgr_h, "Validation Project")
    _add_employee(client, project_id, mgr_h, emp["email"])
    task_id = _create_task(client, project_id, mgr_h, emp["id"], "Validation task")
    url = f"/api/v1/tasks/{task_id}/updates"

    unauthenticated = _assert_error(client.post(url, json=_payload()), 401, "UNAUTHORIZED")
    assert unauthenticated["detail"] == "Authentication required."

    invalid_cases = [
        (_payload(completed_work="   "), None),
        (_payload(next_step="x" * 5001), "next_step"),
        (_payload(status="unknown"), "status"),
        (_payload(priority="urgent"), "priority"),
        (_payload(evidence={"reference_url": "ftp://example.com"}), "reference_url"),
        (
            _payload(evidence={"reference_url": "https://example.com/" + "a" * 2048}),
            "reference_url",
        ),
        (_payload(evidence={"document_text": "x" * 50001}), "document_text"),
        (_payload(evidence={"document_text": "   "}), "document_text"),
    ]
    for payload, expected_field in invalid_cases:
        body = _assert_error(client.post(url, headers=emp_h, json=payload), 400, "VALIDATION_ERROR")
        assert body["detail"] == "Validation failed"
        if expected_field:
            assert any(expected_field in e["field"] for e in body["field_errors"]), body

    missing = dict(_payload())
    missing.pop("next_step")
    _assert_error(client.post(url, headers=emp_h, json=missing), 400, "VALIDATION_ERROR")

    for query in ["limit=0", "limit=101", "offset=-1"]:
        _assert_error(client.get(f"{url}?{query}", headers=emp_h), 400, "VALIDATION_ERROR")
    _assert_error(
        client.get(f"/api/v1/projects/{project_id}/updates?member_id=not-a-uuid", headers=mgr_h),
        400,
        "VALIDATION_ERROR",
    )


def test_json_request_body_size_limit(client: TestClient) -> None:
    mgr_h, mgr = _auth(client, "updates-size-mgr@example.com", "Size Manager")
    emp_h, emp = _auth(client, "updates-size-emp@example.com", "Size Employee")
    project_id = _create_project(client, mgr_h, "Size Project")
    _add_employee(client, project_id, mgr_h, emp["email"])
    task_id = _create_task(client, project_id, mgr_h, emp["id"], "Size task")

    body = _assert_error(
        client.post(
            f"/api/v1/tasks/{task_id}/updates",
            headers=emp_h,
            json=_payload(evidence={"document_text": "x" * 70000}),
        ),
        400,
        "VALIDATION_ERROR",
    )
    assert any(e["field"] == "body" for e in body["field_errors"]), body
