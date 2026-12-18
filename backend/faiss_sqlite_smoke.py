import faiss
import numpy as np
import sqlite3
from pathlib import Path

root = Path("faiss_sqlite_smoke")
root.mkdir(exist_ok=True)
db_path = root / "metadata.db"
index_path = root / "vectors.index"

def rebuild():
    rows = db.execute("SELECT id, vector FROM docs ORDER BY id").fetchall()
    index = faiss.IndexFlatIP(3)
    if rows:
        vectors = np.array([np.frombuffer(row[1], dtype="float32") for row in rows])
        faiss.normalize_L2(vectors)
        index.add(vectors)
    faiss.write_index(index, str(index_path))

db = sqlite3.connect(db_path)
db.execute("""
CREATE TABLE IF NOT EXISTS docs (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    document TEXT NOT NULL,
    vector BLOB NOT NULL
)
""")
db.execute("DELETE FROM docs")

records = [
    ("a1", "project-a", "A document", [1, 0, 0]),
    ("b1", "project-b", "B document", [0, 1, 0]),
    ("a2", "project-a", "A related document", [0.9, 0.1, 0]),
]

for doc_id, project, text, vector in records:
    v = np.array(vector, dtype="float32")
    db.execute(
        "INSERT INTO docs VALUES (?, ?, ?, ?)",
        (doc_id, project, text, v.tobytes())
    )

db.commit()
rebuild()
db.close()

# Simulate restart: reopen metadata and persisted FAISS index
db = sqlite3.connect(db_path)
index = faiss.read_index(str(index_path))

query = np.array([[1, 0, 0]], dtype="float32")
faiss.normalize_L2(query)
scores, ids = index.search(query, index.ntotal)

results = []
for rank, row_id in enumerate(ids[0]):
    if row_id < 0:
        continue
    row = db.execute(
        "SELECT id, project_id, document FROM docs ORDER BY id"
    ).fetchall()[row_id]
    if row[1] == "project-a":
        results.append((row[0], row[2], float(scores[0][rank])))

assert len(results) == 2
assert all(r[0].startswith("a") for r in results)
print("Persistent reload + project filtering: PASSED", results)

# Delete only project-a records, then rebuild
db.execute("DELETE FROM docs WHERE project_id = ?", ("project-a",))
db.commit()
rebuild()

index = faiss.read_index(str(index_path))
assert index.ntotal == 1
remaining = db.execute("SELECT project_id FROM docs").fetchall()
assert remaining == [("project-b",)]
print("Project-scoped deletion + index rebuild: PASSED")
print("FAISS + SQLite persistence prototype: PASSED")
db.close()
