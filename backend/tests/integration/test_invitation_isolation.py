from __future__ import annotations

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str):
    client.post(
        "/api/v1/auth/register", json={"email": email, "full_name": name, "password": "password123"}
    )
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    body = login.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, body["user"]


def test_invitation_management_is_project_isolated(client: TestClient):
    mgr_a_h, _ = _auth(client, "a@example.com", "A")
    mgr_b_h, _ = _auth(client, "b@example.com", "B")
    outsider_h, _ = _auth(client, "outsider@example.com", "Out")

    pa = client.post(
        "/api/v1/projects", headers=mgr_a_h, json={"name": "A", "description": ""}
    ).json()["id"]
    pb = client.post(
        "/api/v1/projects", headers=mgr_b_h, json={"name": "B", "description": ""}
    ).json()["id"]

    inv = client.post(f"/api/v1/projects/{pa}/invitations", headers=mgr_a_h, json={}).json()

    # other manager cannot list/revoke invitations for project A (no access/leak)
    list_other = client.get(f"/api/v1/projects/{pa}/invitations", headers=mgr_b_h)
    assert list_other.status_code == 404
    revoke_other = client.post(
        f"/api/v1/projects/{pa}/invitations/{inv['id']}/revoke", headers=mgr_b_h
    )
    assert revoke_other.status_code == 404

    # outsider cannot see project A requests either
    reqs = client.get(f"/api/v1/projects/{pa}/membership-requests", headers=outsider_h)
    assert reqs.status_code == 404

    # outsider cannot approve request in project A
    # create request by outsider via code, then ensure manager B cannot approve it
    redeem = client.post(
        "/api/v1/invitations/redeem", headers=outsider_h, json={"code": inv["code"]}
    )
    assert redeem.status_code == 201
    req_id = redeem.json()["request"]["id"]
    approve_other = client.post(
        f"/api/v1/projects/{pa}/membership-requests/{req_id}/approve", headers=mgr_b_h
    )
    assert approve_other.status_code == 404

    # control: manager A can still approve
    approve = client.post(
        f"/api/v1/projects/{pa}/membership-requests/{req_id}/approve", headers=mgr_a_h
    )
    assert approve.status_code == 200

    # project B unaffected
    pb_members = client.get(f"/api/v1/projects/{pb}/members", headers=mgr_b_h)
    assert pb_members.status_code == 200
    assert all(m["email"] != "outsider@example.com" for m in pb_members.json()["items"])


def test_invalid_or_revoked_code_returns_generic_404(client: TestClient):
    mgr_h, _ = _auth(client, "m@example.com", "M")
    emp_h, _ = _auth(client, "e@example.com", "E")
    pid = client.post(
        "/api/v1/projects", headers=mgr_h, json={"name": "P", "description": ""}
    ).json()["id"]
    inv = client.post(f"/api/v1/projects/{pid}/invitations", headers=mgr_h, json={}).json()

    bad = client.post("/api/v1/invitations/redeem", headers=emp_h, json={"code": "not-a-real-code"})
    assert bad.status_code == 404
    assert bad.json()["code"] == "INVITATION_NOT_FOUND"
    assert "not found" in bad.json()["detail"].lower()

    revoke = client.post(f"/api/v1/projects/{pid}/invitations/{inv['id']}/revoke", headers=mgr_h)
    assert revoke.status_code == 200
    revoked = client.post("/api/v1/invitations/redeem", headers=emp_h, json={"code": inv["code"]})
    assert revoked.status_code == 404
    assert revoked.json()["code"] == "INVITATION_NOT_FOUND"
