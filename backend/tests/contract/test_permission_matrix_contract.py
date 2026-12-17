"""Contract-level permission matrix checks (T087).

Verifies status codes for role/assignment rules across invitation, task, and update endpoints.
"""

from __future__ import annotations

from fastapi.testclient import TestClient


def _register(client: TestClient, email: str, name: str) -> dict:
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "password123"},
    )
    assert r.status_code == 201, r.text
    return r.json()


def _login(client: TestClient, email: str) -> tuple[str, dict]:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    assert r.status_code == 200, r.text
    body = r.json()
    return body["access_token"], body["user"]


def test_invitation_endpoints_require_manager(client: TestClient):
    _register(client, "pmc_mgr@example.com", "PMC Mgr")
    _register(client, "pmc_emp@example.com", "PMC Emp")
    mgr_tok, _ = _login(client, "pmc_mgr@example.com")
    emp_tok, _ = _login(client, "pmc_emp@example.com")

    proj = client.post(
        "/api/v1/projects",
        json={"name": "PMCProj", "description": ""},
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert proj.status_code == 201
    project_id = proj.json()["id"]

    # Non-member cannot access (no existence leak) -> 404
    res = client.post(
        f"/api/v1/projects/{project_id}/invitations",
        json={},
        headers={"Authorization": f"Bearer {emp_tok}"},
    )
    assert res.status_code == 404
    assert res.json()["code"] == "NOT_FOUND"


def test_task_endpoints_contract_matrix(client: TestClient):
    _register(client, "pmc_tm@example.com", "PMC TM")
    _register(client, "pmc_te@example.com", "PMC TE")
    _register(client, "pmc_to@example.com", "PMC TO")
    mgr_tok, _mgr_user = _login(client, "pmc_tm@example.com")
    emp_tok, emp_user = _login(client, "pmc_te@example.com")
    out_tok, _ = _login(client, "pmc_to@example.com")

    proj = client.post(
        "/api/v1/projects",
        json={"name": "TMProj", "description": ""},
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    project_id = proj.json()["id"]

    # add emp
    add = client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"email": "pmc_te@example.com", "role": "employee"},
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert add.status_code == 201

    # employee cannot create task
    create = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        json={
            "title": "T",
            "description": "",
            "assignee_id": emp_user["id"],
            "status": "todo",
            "priority": "low",
        },
        headers={"Authorization": f"Bearer {emp_tok}"},
    )
    assert create.status_code == 403

    # manager creates
    create_ok = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        json={
            "title": "T",
            "description": "",
            "assignee_id": emp_user["id"],
            "status": "todo",
            "priority": "low",
        },
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert create_ok.status_code == 201
    task_id = create_ok.json()["id"]

    # outsider cannot access
    r = client.get(f"/api/v1/tasks/{task_id}", headers={"Authorization": f"Bearer {out_tok}"})
    assert r.status_code == 404


def test_update_endpoints_contract_matrix(client: TestClient):
    _register(client, "pmc_um@example.com", "PMC UM")
    _register(client, "pmc_ue@example.com", "PMC UE")
    mgr_tok, _ = _login(client, "pmc_um@example.com")
    emp_tok, emp_user = _login(client, "pmc_ue@example.com")

    proj = client.post(
        "/api/v1/projects",
        json={"name": "UMProj", "description": ""},
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    project_id = proj.json()["id"]
    client.post(
        f"/api/v1/projects/{project_id}/members",
        json={"email": "pmc_ue@example.com", "role": "employee"},
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    task = client.post(
        f"/api/v1/projects/{project_id}/tasks",
        json={
            "title": "T",
            "description": "",
            "assignee_id": emp_user["id"],
            "status": "todo",
            "priority": "low",
        },
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    task_id = task.json()["id"]

    # non-assignee (manager) cannot create update for emp task
    r = client.post(
        f"/api/v1/tasks/{task_id}/updates",
        json={
            "completed_work": "x",
            "current_work": "y",
            "status": "in_progress",
            "priority": "low",
            "blocker": "b",
            "next_step": "n",
        },
        headers={"Authorization": f"Bearer {mgr_tok}"},
    )
    assert r.status_code == 403
