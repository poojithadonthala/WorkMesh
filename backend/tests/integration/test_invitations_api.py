from __future__ import annotations

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str):
    client.post(
        "/api/v1/auth/register", json={"email": email, "full_name": name, "password": "password123"}
    )
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    body = login.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, body["user"]


def test_invitation_generate_list_revoke_redeem_approve_flow(client: TestClient):
    mgr_h, _ = _auth(client, "mgr@example.com", "Manager")
    emp_h, emp = _auth(client, "emp@example.com", "Employee")
    project = client.post(
        "/api/v1/projects", headers=mgr_h, json={"name": "P", "description": ""}
    ).json()
    pid = project["id"]

    created = client.post(f"/api/v1/projects/{pid}/invitations", headers=mgr_h, json={})
    assert created.status_code == 201
    cbody = created.json()
    assert cbody["project_id"] == pid
    assert cbody["status"] == "active"
    assert "code" in cbody and len(cbody["code"]) >= 20
    assert cbody["code_prefix"] == cbody["code"][:8]

    listed = client.get(f"/api/v1/projects/{pid}/invitations", headers=mgr_h)
    assert listed.status_code == 200
    items = listed.json()["items"]
    assert len(items) == 1
    assert "code" not in items[0]  # only prefix exposed
    assert items[0]["code_prefix"] == cbody["code_prefix"]

    redeem = client.post("/api/v1/invitations/redeem", headers=emp_h, json={"code": cbody["code"]})
    assert redeem.status_code == 201
    rbody = redeem.json()
    assert rbody["already_member"] is False
    assert rbody["request"]["status"] == "pending"
    assert rbody["request"]["project_id"] == pid
    request_id = rbody["request"]["id"]

    # pending duplicate
    dup = client.post("/api/v1/invitations/redeem", headers=emp_h, json={"code": cbody["code"]})
    assert dup.status_code == 409
    assert dup.json()["code"] == "PENDING_REQUEST_EXISTS"

    # manager sees pending request
    reqs = client.get(f"/api/v1/projects/{pid}/membership-requests?status=pending", headers=mgr_h)
    assert reqs.status_code == 200
    assert reqs.json()["items"][0]["id"] == request_id
    assert reqs.json()["items"][0]["requester"]["id"] == emp["id"]

    # non-member cannot access project before approval
    denied = client.get(f"/api/v1/projects/{pid}", headers=emp_h)
    assert denied.status_code == 404

    approve = client.post(
        f"/api/v1/projects/{pid}/membership-requests/{request_id}/approve", headers=mgr_h
    )
    assert approve.status_code == 200
    abody = approve.json()
    assert abody["request"]["status"] == "approved"
    assert abody["membership"]["user_id"] == emp["id"]
    assert abody["idempotent"] is False

    # now member can access
    ok = client.get(f"/api/v1/projects/{pid}", headers=emp_h)
    assert ok.status_code == 200
    assert ok.json()["my_role"] == "employee"

    # repeat approval idempotent
    approve2 = client.post(
        f"/api/v1/projects/{pid}/membership-requests/{request_id}/approve", headers=mgr_h
    )
    assert approve2.status_code == 200
    assert approve2.json()["idempotent"] is True
    assert approve2.json()["request"]["status"] == "approved"

    # already member redeem conflict
    conflict = client.post(
        "/api/v1/invitations/redeem", headers=emp_h, json={"code": cbody["code"]}
    )
    assert conflict.status_code == 409
    assert conflict.json()["code"] == "ALREADY_MEMBER"

    # revoke flow (new code)
    created2 = client.post(f"/api/v1/projects/{pid}/invitations", headers=mgr_h, json={})
    inv2 = created2.json()["id"]
    revoked = client.post(f"/api/v1/projects/{pid}/invitations/{inv2}/revoke", headers=mgr_h)
    assert revoked.status_code == 200
    assert revoked.json()["status"] == "revoked"


def test_rejection_resubmission_and_non_pending_decisions(client: TestClient):
    mgr_h, _ = _auth(client, "m2@example.com", "Manager")
    emp_h, _ = _auth(client, "e2@example.com", "Employee")
    pid = client.post(
        "/api/v1/projects", headers=mgr_h, json={"name": "P2", "description": ""}
    ).json()["id"]
    code = client.post(f"/api/v1/projects/{pid}/invitations", headers=mgr_h, json={}).json()["code"]

    r1 = client.post("/api/v1/invitations/redeem", headers=emp_h, json={"code": code})
    assert r1.status_code == 201
    req1 = r1.json()["request"]["id"]
    rej = client.post(f"/api/v1/projects/{pid}/membership-requests/{req1}/reject", headers=mgr_h)
    assert rej.status_code == 200
    assert rej.json()["request"]["status"] == "rejected"

    # resubmit same active code creates NEW pending request
    r2 = client.post("/api/v1/invitations/redeem", headers=emp_h, json={"code": code})
    assert r2.status_code == 201
    req2 = r2.json()["request"]["id"]
    assert req2 != req1
    assert r2.json()["request"]["status"] == "pending"

    # old rejected preserved in own history
    mine = client.get("/api/v1/me/membership-requests?limit=20&offset=0", headers=emp_h)
    assert mine.status_code == 200
    statuses = [i["status"] for i in mine.json()["items"]]
    assert "rejected" in statuses and "pending" in statuses

    # cannot reject/approve non-pending (req1 rejected already)
    bad = client.post(f"/api/v1/projects/{pid}/membership-requests/{req1}/approve", headers=mgr_h)
    assert bad.status_code == 409
    bad2 = client.post(f"/api/v1/projects/{pid}/membership-requests/{req1}/reject", headers=mgr_h)
    assert bad2.status_code == 409
