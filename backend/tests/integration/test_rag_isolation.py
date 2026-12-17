"""RAG isolation tests (mocked embeddings/store)."""

from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str, name: str):
    r = client.post(
        "/api/v1/auth/register", json={"email": email, "full_name": name, "password": "password123"}
    )
    assert r.status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "password123"})
    assert login.status_code == 200
    body = login.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, body["user"]


def test_rag_ask_requires_membership(client: TestClient):
    mgr_h, _ = _auth(client, "rag_mgr@example.com", "Rag Mgr")
    other_h, _ = _auth(client, "rag_other@example.com", "Rag Other")
    proj = client.post(
        "/api/v1/projects", headers=mgr_h, json={"name": "RagProj", "description": ""}
    )
    assert proj.status_code == 201
    pid = proj.json()["id"]
    r = client.post(
        f"/api/v1/projects/{pid}/knowledge/ask",
        headers=other_h,
        json={"question": "hi"},
    )
    # Non-member should be denied (404 by design to avoid leaking existence)
    assert r.status_code in (403, 404)


def test_rag_ask_returns_insufficient_when_no_index(client: TestClient):
    mgr_h, _ = _auth(client, "rag_mgr2@example.com", "Rag Mgr2")
    proj = client.post(
        "/api/v1/projects", headers=mgr_h, json={"name": "RagProj2", "description": ""}
    )
    assert proj.status_code == 201
    pid = proj.json()["id"]
    with patch("workmesh.knowledge.service.embed_texts", return_value=[[0.1, 0.2, 0.3]]):
        with patch("workmesh.knowledge.service.get_rag_store") as mock_store:
            mock_store.return_value.query.return_value = {
                "ids": [[]],
                "documents": [[]],
                "metadatas": [[]],
                "distances": [[]],
            }
            r = client.post(
                f"/api/v1/projects/{pid}/knowledge/ask",
                headers=mgr_h,
                json={"question": "What happened?"},
            )
    assert r.status_code == 200
    body = r.json()
    assert "insufficient" in body["answer"].lower() or body.get("grounded") is False
