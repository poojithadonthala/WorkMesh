from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from workmesh.ai.gemini_client import AIProviderError


def _auth(client: TestClient, email: str, name: str):
    r = client.post(
        "/api/v1/auth/register",
        json={"email": email, "full_name": name, "password": "password123"},
    )
    assert r.status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, login.json()["user"]


def test_ai_endpoint_returns_503_without_leaking_provider_error(client: TestClient, monkeypatch):
    monkeypatch.setenv("AI_FEATURES_ENABLED", "true")
    # reload settings objects used by services
    from workmesh.ai.config import ai_settings

    monkeypatch.setattr(ai_settings, "ai_features_enabled", True)
    monkeypatch.setattr(ai_settings, "gemini_api_key", "test-key")

    h, user = _auth(client, "aiowner@example.com", "Owner")
    proj = client.post("/api/v1/projects", headers=h, json={"name": "P", "description": ""})
    pid = proj.json()["id"]
    task = client.post(
        f"/api/v1/projects/{pid}/tasks",
        headers=h,
        json={
            "title": "T",
            "description": "",
            "assignee_id": user["id"],
            "status": "todo",
            "priority": "medium",
        },
    )
    tid = task.json()["id"]
    upd = client.post(
        f"/api/v1/tasks/{tid}/updates",
        headers=h,
        json={
            "completed_work": "a",
            "current_work": "b",
            "status": "todo",
            "priority": "medium",
            "blocker": "none",
            "next_step": "c",
        },
    )
    uid = upd.json()["id"]

    with patch(
        "workmesh.ai.service.call_gemini_json",
        side_effect=AIProviderError("Gemini HTTP 429 RESOURCE_EXHAUSTED: secret-details"),
    ):
        res = client.post(f"/api/v1/updates/{uid}/classify", headers=h)
    assert res.status_code == 503
    body = res.json()
    assert body["code"] == "AI_UNAVAILABLE"
    assert "secret-details" not in str(body)
    assert "RESOURCE_EXHAUSTED" not in str(body)


def test_ai_endpoint_forbidden_for_non_member_no_leak(client: TestClient, monkeypatch):
    from workmesh.ai.config import ai_settings

    monkeypatch.setattr(ai_settings, "ai_features_enabled", True)
    monkeypatch.setattr(ai_settings, "gemini_api_key", "test-key")

    owner_h, owner = _auth(client, "ai2owner@example.com", "Owner")
    other_h, _ = _auth(client, "ai2other@example.com", "Other")
    proj = client.post("/api/v1/projects", headers=owner_h, json={"name": "P2", "description": ""})
    pid = proj.json()["id"]
    task = client.post(
        f"/api/v1/projects/{pid}/tasks",
        headers=owner_h,
        json={
            "title": "T",
            "description": "",
            "assignee_id": owner["id"],
            "status": "todo",
            "priority": "medium",
        },
    )
    tid = task.json()["id"]
    upd = client.post(
        f"/api/v1/tasks/{tid}/updates",
        headers=owner_h,
        json={
            "completed_work": "a",
            "current_work": "b",
            "status": "todo",
            "priority": "medium",
            "blocker": "none",
            "next_step": "c",
        },
    )
    uid = upd.json()["id"]

    # should not leak update existence to outsider
    res = client.post(f"/api/v1/updates/{uid}/classify", headers=other_h)
    assert res.status_code == 404
