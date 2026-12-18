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


def test_rag_retrieval_is_scoped_to_requested_project(client: TestClient):
    from unittest.mock import MagicMock

    owner_a, _ = _auth(client, "isolation_a@example.com", "Owner A")
    owner_b, _ = _auth(client, "isolation_b@example.com", "Owner B")

    project_a = client.post(
        "/api/v1/projects",
        headers=owner_a,
        json={"name": "Private Project A", "description": ""},
    )
    project_b = client.post(
        "/api/v1/projects",
        headers=owner_b,
        json={"name": "Private Project B", "description": ""},
    )

    assert project_a.status_code == 201
    assert project_b.status_code == 201

    project_a_id = project_a.json()["id"]
    project_b_id = project_b.json()["id"]

    mock_store = MagicMock()
    mock_store.query.return_value = {
        "ids": [["doc-a"]],
        "documents": [["Project A confidential evidence"]],
        "metadatas": [
            [
                {
                    "source_type": "project_knowledge",
                    "source_id": "doc-a",
                    "title": "Project A private record",
                }
            ]
        ],
        "distances": [[0.1]],
    }

    with patch(
        "workmesh.knowledge.service.embed_texts",
        return_value=[[0.1, 0.2, 0.3]],
    ):
        with patch(
            "workmesh.knowledge.service.get_rag_store",
            return_value=mock_store,
        ):
            with patch(
                "workmesh.knowledge.service.call_gemini_text",
                return_value="Project A evidence only [1]",
            ):
                response = client.post(
                    f"/api/v1/projects/{project_a_id}/knowledge/ask",
                    headers=owner_a,
                    json={"question": "What is the private project evidence?"},
                )

    assert response.status_code == 200

    queried_project_ids = {call.kwargs["project_id"] for call in mock_store.query.call_args_list}

    assert queried_project_ids == {project_a_id}
    assert project_b_id not in queried_project_ids
    assert "Project A evidence only" in response.json()["answer"]
    assert "Project B confidential evidence" not in response.json()["answer"]
