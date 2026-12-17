from __future__ import annotations

import time
from uuid import UUID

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
    assert r.status_code == 201
    return r.json()["id"]


def _payload(**overrides) -> dict:
    payload = {
        "completed_work": "Completed registration API",
        "current_work": "Implementing login API",
        "status": "in_progress",
        "priority": "high",
        "blocker": "Need clarification on password reset.",
        "next_step": "Finish login validation.",
    }
    payload.update(overrides)
    return payload


def test_successful_submission_and_newest_first_history(client: TestClient) -> None:
    mgr_h, mgr = _auth(client, "updates-append-mgr@example.com", "Update Manager")
    emp_h, emp = _auth(client, "updates-append-emp@example.com", "Update Employee")
    project_id = _create_project(client, mgr_h, "Append Project")
    _add_employee(client, project_id, mgr_h, emp["email"])
    task_id = _create_task(client, project_id, mgr_h, emp["id"], "Append task")

    first = client.post(
        f"/api/v1/tasks/{task_id}/updates",
        headers=emp_h,
        json=_payload(evidence={"reference_url": "https://example.com/pr/12"}),
    )
    assert first.status_code == 201, first.text
    created = first.json()
    assert created["message"] == "Work update saved."
    assert created["project_id"] == project_id
    assert created["task_id"] == task_id
    assert created["author"] == {"id": emp["id"], "full_name": emp["full_name"]}
    assert created["evidence"][0]["reference_url"] == "https://example.com/pr/12"
    assert created["evidence"][0]["verification_status"] == "unverified"
    UUID(created["id"])
    assert created["created_at"]

    time.sleep(0.02)
    second = client.post(
        f"/api/v1/tasks/{task_id}/updates",
        headers=emp_h,
        json=_payload(
            completed_work="Completed login API",
            current_work="Writing integration tests",
            evidence={"document_text": "Relevant project excerpt."},
        ),
    )
    assert second.status_code == 201, second.text

    history = client.get(f"/api/v1/tasks/{task_id}/updates?limit=20&offset=0", headers=mgr_h)
    assert history.status_code == 200
    body = history.json()
    assert body["limit"] == 20
    assert body["offset"] == 0
    assert len(body["items"]) == 2
    # Contract: newest first (reverse-chronological event history).
    assert body["items"][0]["current_work"] == "Writing integration tests"
    assert body["items"][1]["current_work"] == "Implementing login API"

    project_history = client.get(
        f"/api/v1/projects/{project_id}/updates"
        f"?member_id={emp['id']}&task_id={task_id}&limit=20&offset=0",
        headers=mgr_h,
    )
    assert project_history.status_code == 200
    assert len(project_history.json()["items"]) == 2


def test_updates_are_append_only_and_no_mutation_routes_exist(client: TestClient) -> None:
    mgr_h, mgr = _auth(client, "updates-only-mgr@example.com", "Append Only Manager")
    emp_h, emp = _auth(client, "updates-only-emp@example.com", "Append Only Employee")
    project_id = _create_project(client, mgr_h, "Immutable Project")
    _add_employee(client, project_id, mgr_h, emp["email"])
    task_id = _create_task(client, project_id, mgr_h, emp["id"], "Immutable task")

    original = client.post(
        f"/api/v1/tasks/{task_id}/updates",
        headers=emp_h,
        json=_payload(completed_work="Original work", blocker="Original blocker"),
    )
    assert original.status_code == 201, original.text
    original_body = original.json()

    correction = client.post(
        f"/api/v1/tasks/{task_id}/updates",
        headers=emp_h,
        json=_payload(completed_work="Corrected work", blocker="No blocker"),
    )
    assert correction.status_code == 201, correction.text
    assert correction.json()["id"] != original_body["id"]

    history = client.get(f"/api/v1/tasks/{task_id}/updates", headers=emp_h)
    assert history.status_code == 200
    items = history.json()["items"]
    assert len(items) == 2
    original_record = next(i for i in items if i["id"] == original_body["id"])
    assert original_record["completed_work"] == "Original work"
    assert original_record["blocker"] == "Original blocker"

    schema = client.get("/openapi.json")
    assert schema.status_code == 200
    mutation_methods = {"put", "patch", "delete"}
    for path, operations in schema.json()["paths"].items():
        if "updates" in path:
            assert not mutation_methods.intersection(operations), path


def test_optional_evidence_forms_and_no_evidence_note_field(client: TestClient) -> None:
    mgr_h, mgr = _auth(client, "updates-evidence-mgr@example.com", "Evidence Manager")
    emp_h, emp = _auth(client, "updates-evidence-emp@example.com", "Evidence Employee")
    project_id = _create_project(client, mgr_h, "Evidence Project")
    _add_employee(client, project_id, mgr_h, emp["email"])
    task_id = _create_task(client, project_id, mgr_h, emp["id"], "Evidence task")

    both = client.post(
        f"/api/v1/tasks/{task_id}/updates",
        headers=emp_h,
        json=_payload(
            evidence={
                "reference_url": "http://example.com/docs",
                "document_text": "  employee supplied text  ",
                "note": "must not be stored",
            }
        ),
    )
    assert both.status_code == 201, both.text
    evidence = both.json()["evidence"]
    assert len(evidence) == 1
    assert evidence[0]["reference_url"] == "http://example.com/docs"
    assert evidence[0]["document_text"] == "employee supplied text"
    assert evidence[0]["verification_status"] == "unverified"
    assert "note" not in evidence[0]

    without = client.post(f"/api/v1/tasks/{task_id}/updates", headers=emp_h, json=_payload())
    assert without.status_code == 201, without.text
    assert without.json()["evidence"] == []

    empty = client.post(
        f"/api/v1/tasks/{task_id}/updates", headers=emp_h, json=_payload(evidence={})
    )
    assert empty.status_code == 201, empty.text
    assert empty.json()["evidence"] == []
