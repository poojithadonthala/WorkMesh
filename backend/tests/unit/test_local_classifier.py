"""Tests for local scikit-learn classifier (T063)."""

from __future__ import annotations

import pytest

from workmesh.ai.classifier import LocalUpdateClassifier, load_local_classifier
from workmesh.ai.prompts import ALLOWED_CLASSIFICATION_LABELS


def test_load_local_classifier_artifact_exists():
    clf = load_local_classifier()
    assert isinstance(clf, LocalUpdateClassifier)
    assert set(clf.labels) == set(ALLOWED_CLASSIFICATION_LABELS)


def test_local_classifier_predict_returns_allowed_label():
    clf = load_local_classifier()
    res = clf.predict("Implemented a new API endpoint for user registration")
    assert res.label in ALLOWED_CLASSIFICATION_LABELS
    assert 0.0 <= res.confidence <= 1.0
    assert res.source == "local_sklearn"


def test_local_classifier_rejects_empty_text():
    clf = load_local_classifier()
    with pytest.raises(ValueError):
        clf.predict("   ")
