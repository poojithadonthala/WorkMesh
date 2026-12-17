from __future__ import annotations

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str):
    client.post(
        "/api/v1/auth/register", json={"email": email, "full_name": name, "password": "password123"}
    )
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, login.json()["user"]


def test_create_project_creates_manager_membership_and_lists(client: TestClient):
    h, user = _auth(client, "owner@example.com", "Owner")
    r = client.post("/api/v1/projects", headers=h, json={"name": "Proj", "description": ""})
    assert r.status_code == 201
    pid = r.json()["id"]

    lst = client.get("/api/v1/projects", headers=h)
    assert lst.status_code == 200
    assert lst.json()["items"][0]["id"] == pid
    assert lst.json()["items"][0]["my_role"] == "manager"

    members = client.get(f"/api/v1/projects/{pid}/members", headers=h)
    assert members.status_code == 200
    assert members.json()["items"][0]["user_id"] == user["id"]
    assert members.json()["items"][0]["role"] == "manager"


def test_direct_add_duplicate_rejected_and_non_manager_forbidden(client: TestClient):
    mgr_h, _ = _auth(client, "m@example.com", "Mgr")
    emp_h, _ = _auth(client, "e@example.com", "Emp")
    other_h, _ = _auth(client, "o@example.com", "Other")
    p = client.post("/api/v1/projects", headers=mgr_h, json={"name": "P", "description": ""}).json()
    pid = p["id"]

    add = client.post(
        f"/api/v1/projects/{pid}/members",
        headers=mgr_h,
        json={"email": "e@example.com", "role": "employee"},
    )
    assert add.status_code == 201

    dup = client.post(
        f"/api/v1/projects/{pid}/members",
        headers=mgr_h,
        json={"email": "e@example.com", "role": "employee"},
    )
    assert dup.status_code == 409
    assert dup.json()["code"] == "ALREADY_MEMBER"

    forbidden = client.post(
        f"/api/v1/projects/{pid}/members",
        headers=emp_h,
        json={"email": "o@example.com", "role": "employee"},
    )
    assert forbidden.status_code == 403

    # outsider cannot see project/members
    hidden = client.get(f"/api/v1/projects/{pid}", headers=other_h)
    assert hidden.status_code == 404
    hidden_members = client.get(f"/api/v1/projects/{pid}/members", headers=other_h)
    assert hidden_members.status_code == 404
