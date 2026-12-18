from __future__ import annotations

from fastapi.testclient import TestClient


def _register(client: TestClient, email: str = "manager@example.com"):
    return client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "full_name": "Manager One",
            "designation": "Project Manager",
            "employee_id": "EMP-100",
            "password": "password123",
        },
    )


def test_register_login_me_happy_path(client: TestClient) -> None:
    r = _register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "manager@example.com"
    assert body["full_name"] == "Manager One"
    assert body["designation"] == "Project Manager"
    assert body["employee_id"] == "EMP-100"
    assert body["message"] == "Account created. You can sign in now."
    assert "id" in body

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "manager@example.com", "password": "password123"},
    )
    assert login.status_code == 200
    login_body = login.json()
    token = login_body["access_token"]
    assert login_body["token_type"] == "bearer"
    assert login_body["message"] == "Signed in successfully."
    assert login_body["user"]["email"] == "manager@example.com"
    assert login_body["user"]["full_name"] == "Manager One"
    assert login_body["user"]["designation"] == "Project Manager"
    assert login_body["user"]["employee_id"] == "EMP-100"

    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    me_body = me.json()
    assert me_body["email"] == "manager@example.com"
    assert me_body["full_name"] == "Manager One"
    assert me_body["designation"] == "Project Manager"
    assert me_body["employee_id"] == "EMP-100"
    assert me_body["id"] == body["id"]


def test_register_duplicate_email_returns_conflict(client: TestClient) -> None:
    assert _register(client, "dup@example.com").status_code == 201
    r = _register(client, "dup@example.com")
    assert r.status_code == 409
    assert r.json()["code"] == "EMAIL_ALREADY_REGISTERED"


def test_login_wrong_password_returns_401(client: TestClient) -> None:
    assert _register(client, "wrong@example.com").status_code == 201
    r = client.post(
        "/api/v1/auth/login", json={"email": "wrong@example.com", "password": "badpass123"}
    )
    assert r.status_code == 401
    assert r.json()["code"] == "UNAUTHORIZED"
    assert "invalid" in r.json()["detail"].lower()


def test_me_requires_auth(client: TestClient) -> None:
    r = client.get("/api/v1/auth/me")
    assert r.status_code == 401
    assert r.json()["code"] == "UNAUTHORIZED"


def test_register_validation_error_shape(client: TestClient) -> None:
    r = client.post(
        "/api/v1/auth/register",
        json={"email": "not-an-email", "full_name": "", "password": "short"},
    )
    assert r.status_code == 400
    body = r.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["detail"] == "Validation failed"
    assert isinstance(body.get("field_errors"), list)
