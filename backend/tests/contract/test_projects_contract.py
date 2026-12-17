from __future__ import annotations

from fastapi.testclient import TestClient


def _register(client: TestClient, email: str, name: str = "User"):
    r = client.post(
        "/api/v1/auth/register", json={"email": email, "full_name": name, "password": "password123"}
    )
    assert r.status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, login.json()["user"]


def test_project_create_list_get_and_members_contract(client: TestClient):
    manager_h, manager = _register(client, "mgr@example.com", "Manager")
    member_h, member = _register(client, "emp@example.com", "Employee")

    created = client.post(
        "/api/v1/projects", headers=manager_h, json={"name": "Alpha", "description": "Desc"}
    )
    assert created.status_code == 201
    body = created.json()
    assert body["name"] == "Alpha"
    assert body["description"] == "Desc"
    assert body["created_by"] == manager["id"]
    project_id = body["id"]

    listed = client.get("/api/v1/projects", headers=manager_h)
    assert listed.status_code == 200
    lbody = listed.json()
    assert lbody["limit"] == 20 and lbody["offset"] == 0
    assert lbody["items"][0]["id"] == project_id
    assert lbody["items"][0]["my_role"] == "manager"

    detail = client.get(f"/api/v1/projects/{project_id}", headers=manager_h)
    assert detail.status_code == 200
    assert detail.json()["my_role"] == "manager"

    add = client.post(
        f"/api/v1/projects/{project_id}/members",
        headers=manager_h,
        json={"email": "emp@example.com", "role": "employee"},
    )
    assert add.status_code == 201
    mbody = add.json()
    assert mbody["project_id"] == project_id
    assert mbody["user_id"] == member["id"]
    assert mbody["role"] == "employee"
    assert mbody["email"] == "emp@example.com"
    assert "message" in mbody

    members = client.get(f"/api/v1/projects/{project_id}/members", headers=manager_h)
    assert members.status_code == 200
    items = members.json()["items"]
    assert len(items) == 2
    assert {i["user_id"] for i in items} == {manager["id"], member["id"]}

    # member can read
    detail_emp = client.get(f"/api/v1/projects/{project_id}", headers=member_h)
    assert detail_emp.status_code == 200
    assert detail_emp.json()["my_role"] == "employee"
