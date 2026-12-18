from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import workmesh.core.rate_limit as rl
from workmesh.core.rate_limit import RateLimitRule


def _register(client: TestClient, email: str, name: str = "User"):
    return client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "password123"},
    )


def _login(client: TestClient, email: str, password: str = "password123"):
    return client.post("/api/v1/auth/login", json={"email": email, "password": password})


def _auth_headers(client: TestClient, email: str, name: str):
    reg = _register(client, email, name)
    assert reg.status_code == 201
    login = _login(client, email)
    assert login.status_code == 200
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_security_headers_present_on_health(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.headers["x-content-type-options"] == "nosniff"
    assert res.headers["x-frame-options"] == "DENY"
    assert res.headers["referrer-policy"] == "no-referrer"
    assert "camera=()" in res.headers["permissions-policy"]
    assert res.headers["cross-origin-resource-policy"] == "same-site"
    assert "default-src 'none'" in res.headers["content-security-policy"]


def test_login_rate_limit_blocks_then_resets_window(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    clock = {"now": 1000.0}

    def fake_monotonic():
        return clock["now"]

    monkeypatch.setattr(rl.time, "monotonic", fake_monotonic)
    monkeypatch.setattr(
        "workmesh.auth.router.LOGIN_RATE_LIMIT",
        RateLimitRule(name="auth_login", limit=2, window_seconds=60),
    )

    _register(client, "limit@example.com", "Limit User")

    ok1 = _login(client, "limit@example.com", "wrongpass1")
    ok2 = _login(client, "limit@example.com", "wrongpass2")
    assert ok1.status_code == 401
    assert ok2.status_code == 401

    blocked = _login(client, "limit@example.com", "wrongpass3")
    assert blocked.status_code == 429
    body = blocked.json()
    assert body["code"] == "RATE_LIMITED"
    assert blocked.headers.get("retry-after") is not None
    assert int(blocked.headers["retry-after"]) >= 1

    # Same endpoint still blocked within window.
    blocked_again = _login(client, "limit@example.com", "wrongpass4")
    assert blocked_again.status_code == 429

    # After window passes, requests are allowed again.
    clock["now"] += 61
    after_reset = _login(client, "limit@example.com", "wrongpass5")
    assert after_reset.status_code == 401
    assert after_reset.json()["code"] == "UNAUTHORIZED"


def test_register_rate_limit_returns_429(client: TestClient, monkeypatch: pytest.MonkeyPatch):
    clock = {"now": 2000.0}
    monkeypatch.setattr(rl.time, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(
        "workmesh.auth.router.REGISTER_RATE_LIMIT",
        RateLimitRule(name="auth_register", limit=2, window_seconds=60),
    )

    r1 = _register(client, "r1@example.com", "R1")
    r2 = _register(client, "r2@example.com", "R2")
    r3 = _register(client, "r3@example.com", "R3")
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r3.status_code == 429
    assert r3.json()["code"] == "RATE_LIMITED"
    assert r3.headers.get("retry-after")


def test_invitation_redeem_rate_limit_returns_429(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    clock = {"now": 3000.0}
    monkeypatch.setattr(rl.time, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(
        "workmesh.projects.invitation_router.INVITE_REDEEM_RATE_LIMIT",
        RateLimitRule(name="invitation_redeem", limit=2, window_seconds=60),
    )

    headers = _auth_headers(client, "redeemer@example.com", "Redeemer")
    payload = {"code": "INV-INVALIDCODE12345"}
    r1 = client.post("/api/v1/invitations/redeem", headers=headers, json=payload)
    r2 = client.post("/api/v1/invitations/redeem", headers=headers, json=payload)
    r3 = client.post("/api/v1/invitations/redeem", headers=headers, json=payload)
    # Invalid code is a normal 404 (no existence leak), then rate limit kicks in.
    assert r1.status_code == 404
    assert r2.status_code == 404
    assert r3.status_code == 429
    assert r3.headers.get("retry-after")
    assert r3.json()["code"] == "RATE_LIMITED"


def test_knowledge_ask_rate_limit_and_validation(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
):
    clock = {"now": 4000.0}
    monkeypatch.setattr(rl.time, "monotonic", lambda: clock["now"])
    monkeypatch.setattr(
        "workmesh.knowledge.router.KNOWLEDGE_ASK_RATE_LIMIT",
        RateLimitRule(name="knowledge_ask", limit=2, window_seconds=60),
    )

    owner_h = _auth_headers(client, "k-owner@example.com", "Owner")
    proj = client.post(
        "/api/v1/projects", headers=owner_h, json={"name": "KProj", "description": ""}
    )
    assert proj.status_code == 201
    pid = proj.json()["id"]

    # Oversized question is rejected by request validation (no expensive processing).
    too_long = client.post(
        f"/api/v1/projects/{pid}/knowledge/ask",
        headers=owner_h,
        json={"question": "x" * 2001},
    )
    assert too_long.status_code == 400
    assert too_long.json()["code"] == "VALIDATION_ERROR"

    # Empty question also rejected.
    empty = client.post(
        f"/api/v1/projects/{pid}/knowledge/ask", headers=owner_h, json={"question": ""}
    )
    assert empty.status_code == 400

    # Valid requests: first two allowed to reach service (will return safe unavailable/no-index
    # response), third is rate-limited.
    r1 = client.post(
        f"/api/v1/projects/{pid}/knowledge/ask",
        headers=owner_h,
        json={"question": "What is the status?"},
    )
    r2 = client.post(
        f"/api/v1/projects/{pid}/knowledge/ask",
        headers=owner_h,
        json={"question": "Any blockers?"},
    )
    r3 = client.post(
        f"/api/v1/projects/{pid}/knowledge/ask",
        headers=owner_h,
        json={"question": "Summary?"},
    )
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r3.status_code == 429
    assert r3.headers.get("retry-after")
    assert r3.json()["code"] == "RATE_LIMITED"


def test_knowledge_ask_requires_membership_no_leak(client: TestClient):
    owner_h = _auth_headers(client, "k2-owner@example.com", "Owner")
    outsider_h = _auth_headers(client, "k2-outsider@example.com", "Outsider")
    proj = client.post(
        "/api/v1/projects", headers=owner_h, json={"name": "Secret", "description": ""}
    )
    pid = proj.json()["id"]

    r = client.post(
        f"/api/v1/projects/{pid}/knowledge/ask",
        headers=outsider_h,
        json={"question": "secret?"},
    )
    assert r.status_code == 404
    assert r.json()["code"] == "NOT_FOUND"

    # unauthenticated
    r2 = client.post(f"/api/v1/projects/{pid}/knowledge/ask", json={"question": "secret?"})
    assert r2.status_code == 401


def test_json_body_too_large_rejected(client: TestClient):
    # send as raw content; middleware checks content-length/body size.
    res = client.post(
        "/api/v1/auth/login",
        content=b'{"email":"x@example.com","password":"' + b"a" * (70 * 1024) + b'"}',
        headers={"content-type": "application/json"},
    )
    assert res.status_code == 400
    body = res.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert "64 KB" in str(body)


def test_spoofed_forwarded_for_does_not_bypass_login_rate_limit(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "workmesh.auth.router.LOGIN_RATE_LIMIT",
        RateLimitRule(name="auth_login_spoof", limit=2, window_seconds=60),
    )
    _register(client, "spoof@example.com", "Spoof User")

    for index in range(2):
        res = client.post(
            "/api/v1/auth/login",
            json={"email": "spoof@example.com", "password": "wrongpassword"},
            headers={"x-forwarded-for": f"198.51.100.{index}"},
        )
        assert res.status_code == 401

    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "spoof@example.com", "password": "wrongpassword"},
        headers={"x-forwarded-for": "203.0.113.99"},
    )
    assert blocked.status_code == 429
    assert blocked.json()["code"] == "RATE_LIMITED"
