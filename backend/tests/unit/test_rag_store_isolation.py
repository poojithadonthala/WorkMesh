
from workmesh.knowledge.store import RagStore


def test_chroma_query_and_rebuild_are_project_isolated(tmp_path):
    store = RagStore(persist_dir=str(tmp_path / "chroma"))

    store.upsert(
        ids=["a-doc", "b-doc"],
        documents=["Project A confidential evidence", "Project B confidential evidence"],
        metadatas=[
            {"project_id": "project-a", "source_prefix": "task"},
            {"project_id": "project-b", "source_prefix": "task"},
        ],
        embeddings=[[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]],
    )

    result_a = store.query(
        project_id="project-a",
        query_embedding=[1.0, 0.0, 0.0],
    )
    result_b = store.query(
        project_id="project-b",
        query_embedding=[0.0, 1.0, 0.0],
    )

    assert result_a["documents"][0] == ["Project A confidential evidence"]
    assert result_b["documents"][0] == ["Project B confidential evidence"]

    store.rebuild_project("project-a")

    result_b_after = store.query(
        project_id="project-b",
        query_embedding=[0.0, 1.0, 0.0],
    )

    assert result_b_after["documents"][0] == ["Project B confidential evidence"]

    result_a_after = store.query(
        project_id="project-a",
        query_embedding=[1.0, 0.0, 0.0],
    )

    assert result_a_after["documents"][0] == []
