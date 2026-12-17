"""Local scikit-learn classifier for WorkMesh update categories (T063).

This is distinct from Gemini-based classification (AI router/service).
Model artifact is generated via training/train_classifier.py and loaded from disk.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from workmesh.ai.prompts import ALLOWED_CLASSIFICATION_LABELS

_DEFAULT_ARTIFACT = Path(__file__).resolve().parent / "artifacts" / "update_classifier.joblib"
_DEFAULT_META = Path(__file__).resolve().parent / "artifacts" / "update_classifier_meta.json"


@dataclass(frozen=True)
class LocalClassificationResult:
    label: str
    confidence: float
    model_path: str
    source: str = "local_sklearn"


class LocalUpdateClassifier:
    """Wrapper around a trained scikit-learn Pipeline (TF-IDF + LogisticRegression)."""

    def __init__(self, model: Any, labels: list[str]) -> None:
        self._model = model
        self._labels = labels

    @property
    def labels(self) -> list[str]:
        return list(self._labels)

    def predict(self, text: str) -> LocalClassificationResult:
        if not text or not text.strip():
            raise ValueError("text is required")
        text = text.strip()
        probs = None
        label = None
        if hasattr(self._model, "predict_proba"):
            try:
                proba = self._model.predict_proba([text])[0]
                classes = list(self._model.classes_)
                # Map to our canonical labels when possible
                idx = int(proba.argmax())
                label = str(classes[idx])
                probs = float(proba[idx])
            except Exception:
                label = str(self._model.predict([text])[0])
                probs = 0.0
        else:
            label = str(self._model.predict([text])[0])
            probs = 0.0

        # Enforce allowed labels
        if label not in ALLOWED_CLASSIFICATION_LABELS:
            # Fallback: try to find closest by direct match already done; reject unsafe output
            raise ValueError(f"Model produced disallowed label: {label}")

        conf = max(0.0, min(1.0, float(probs)))
        return LocalClassificationResult(
            label=label,
            confidence=conf,
            model_path=str(_DEFAULT_ARTIFACT),
            source="local_sklearn",
        )


def _load_meta(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def load_local_classifier(
    artifact_path: Path | None = None, meta_path: Path | None = None
) -> LocalUpdateClassifier:
    art = artifact_path or _DEFAULT_ARTIFACT
    meta = meta_path or _DEFAULT_META
    if not art.exists():
        raise FileNotFoundError(
            f"Local classifier artifact not found at {art}. "
            "Run: python -m workmesh.ai.training.train_classifier"
        )
    try:
        import joblib
    except Exception as e:  # pragma: no cover
        raise RuntimeError("joblib is required to load the local classifier.") from e
    model = joblib.load(art)
    meta_obj = _load_meta(meta)
    labels = meta_obj.get("labels") or list(ALLOWED_CLASSIFICATION_LABELS)
    return LocalUpdateClassifier(model=model, labels=list(labels))
