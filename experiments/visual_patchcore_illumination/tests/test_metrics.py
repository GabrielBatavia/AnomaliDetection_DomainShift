"""Unit tests for metric calculation and edge cases."""

import sys
from pathlib import Path
import numpy as np
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from evaluate import compute_binary_metrics


def test_metrics_both_classes():
    y_true = np.array([0, 0, 1, 1])
    scores = np.array([0.1, 0.2, 0.8, 0.9])
    m = compute_binary_metrics(y_true, scores, threshold=0.5)

    assert m["image_auroc"] == 1.0
    assert m["fpr"] == 0.0
    assert m["defect_recall"] == 1.0


def test_metrics_single_class_guard():
    # Only normal samples present: AUROC must be NaN, not fabricated
    y_true = np.array([0, 0, 0])
    scores = np.array([0.1, 0.3, 0.4])
    m = compute_binary_metrics(y_true, scores, threshold=0.5)

    assert np.isnan(m["image_auroc"])
    assert m["normal_n"] == 3
    assert m["defect_n"] == 0
    assert np.isnan(m["defect_recall"])
    assert m["fpr"] == 0.0
