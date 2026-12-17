from __future__ import annotations

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str):
    client.post(
        "/api/v1/auth/register", json={"email": email, "full_name": name, "password": "password123"}
    )
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    body = login.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, body["user"]


def test_me_membership_requests_are_scoped_and_filterable(client: TestClient):
    mgr_h, _ = _auth(client, "mgr@example.com", "Mgr")
    u1_h, u1 = _auth(client, "u1@example.com", "U1")
    u2_h, _ = _auth(client, "u2@example.com", "U2")
    pid = client.post(
        "/api/v1/projects", headers=mgr_h, json={"name": "P", "description": ""}
    ).json()["id"]
    code = client.post(f"/api/v1/projects/{pid}/invitations", headers=mgr_h, json={}).json()["code"]

    r1 = client.post("/api/v1/invitations/redeem", headers=u1_h, json={"code": code})
    r2 = client.post("/api/v1/invitations/redeem", headers=u2_h, json={"code": code})
    assert r1.status_code == 201 and r2.status_code == 201
    req1_id = r1.json()["request"]["id"]

    # reject u1, leave u2 pending
    rej = client.post(f"/api/v1/projects/{pid}/membership-requests/{req1_id}/reject", headers=mgr_h)
    assert rej.status_code == 200

    mine1 = client.get("/api/v1/me/membership-requests", headers=u1_h)
    assert mine1.status_code == 200
    items1 = mine1.json()["items"]
    assert all(i["project_id"] == pid for i in items1)
    assert {i["status"] for i in items1} == {"rejected"}
    # only own rows
    assert all("requester" not in i or i.get("requester") is None for i in items1)

    mine2 = client.get("/api/v1/me/membership-requests?status=pending", headers=u2_h)
    assert mine2.status_code == 200
    items2 = mine2.json()["items"]
    assert len(items2) == 1
    assert items2[0]["status"] == "pending"

    # filtered empty
    mine2rej = client.get("/api/v1/me/membership-requests?status=rejected", headers=u2_h)
    assert mine2rej.status_code == 200
    assert mine2rej.json()["items"] == []

    # does not grant project access
    denied = client.get(f"/api/v1/projects/{pid}", headers=u2_h)
    assert denied.status_code == 404
