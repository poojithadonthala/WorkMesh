"""Train a reproducible scikit-learn classifier for WorkMesh update categories (T063).

Usage (from repo root, backend venv):
  cd backend
  python -m workmesh.ai.training.train_classifier

Outputs:
  - src/workmesh/ai/artifacts/update_classifier.joblib
  - src/workmesh/ai/artifacts/update_classifier_meta.json

This is a local ML classifier (distinct from Gemini). The script must run successfully
to claim the trained artifact exists.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from workmesh.ai.prompts import ALLOWED_CLASSIFICATION_LABELS

ARTIFACT_DIR = Path(__file__).resolve().parent.parent / "artifacts"
MODEL_PATH = ARTIFACT_DIR / "update_classifier.joblib"
META_PATH = ARTIFACT_DIR / "update_classifier_meta.json"
DATASET_PATH = Path(__file__).resolve().parent / "dataset.json"


def load_dataset() -> tuple[list[str], list[str]]:
    data = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    texts: list[str] = []
    labels: list[str] = []
    allowed = set(ALLOWED_CLASSIFICATION_LABELS)
    for i, row in enumerate(data):
        if "text" not in row or "label" not in row:
            raise ValueError(f"Dataset row {i} missing text/label")
        label = str(row["label"])
        if label not in allowed:
            raise ValueError(f"Dataset row {i} has disallowed label: {label}")
        texts.append(str(row["text"]).strip())
        labels.append(label)
    if not texts:
        raise ValueError("Dataset is empty")
    return texts, labels


def train() -> dict[str, Any]:
    try:
        import joblib
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import classification_report
        from sklearn.model_selection import train_test_split
        from sklearn.pipeline import Pipeline
    except Exception as e:  # pragma: no cover
        raise RuntimeError(
            "scikit-learn and joblib are required for training. "
            "Install with: pip install scikit-learn joblib"
        ) from e

    texts, labels = load_dataset()
    # For tiny datasets, use a small test split but ensure it works
    test_size = 0.2 if len(texts) >= 10 else 0.25
    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=test_size, random_state=42, stratify=labels
    )

    pipeline = Pipeline(
        steps=[
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1)),
            ("clf", LogisticRegression(max_iter=200, random_state=42)),
        ]
    )
    pipeline.fit(X_train, y_train)

    y_pred = pipeline.predict(X_test)
    report = classification_report(y_test, y_pred, output_dict=True, zero_division=0)

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, MODEL_PATH)

    meta = {
        "labels": list(ALLOWED_CLASSIFICATION_LABELS),
        "model_type": "TfidfVectorizer + LogisticRegression",
        "dataset_path": str(DATASET_PATH.name),
        "n_samples": len(texts),
        "test_size": test_size,
        "classification_report": report,
    }
    META_PATH.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    meta = train()
    print("Training complete.")
    print(f"Model saved to: {MODEL_PATH}")
    print(f"Meta saved to: {META_PATH}")
    print(json.dumps(meta.get("classification_report", {}), indent=2))
