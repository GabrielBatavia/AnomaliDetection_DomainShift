"""Unit tests for validation-only threshold calibration."""

import sys
from pathlib import Path
import numpy as np
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from evaluate import compute_binary_metrics


def test_threshold_calibration_and_application():
    # Simulate normal validation scores
    val_scores = np.linspace(0.1, 1.0, 100)
    # 95th percentile
    thresh = float(np.percentile(val_scores, 95.0))
    assert np.isclose(thresh, 0.955, atol=0.01)

    # Apply to test set with normal (0) and defective (1) samples
    y_test = np.array([0, 0, 0, 1, 1])
    test_scores = np.array([0.2, 0.5, 0.96, 1.2, 1.8])

    metrics = compute_binary_metrics(y_test, test_scores, thresh)
    assert metrics["normal_n"] == 3
    assert metrics["defect_n"] == 2
    assert metrics["fp"] == 1  # 0.96 > 0.955
    assert metrics["tp"] == 2  # 1.2 and 1.8 > 0.955
    assert np.isclose(metrics["fpr"], 1 / 3)
    assert np.isclose(metrics["defect_recall"], 1.0)
