"""Unit tests for Pixel AUROC and AU-PRO (Area Under Per-Region Overlap)."""

import sys
from pathlib import Path
import numpy as np
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from evaluate import compute_pixel_metrics


def test_aupro_perfect_detector():
    """Verify that a perfect anomaly map detector yields high AU-PRO and Pixel AUROC."""
    # Synthetic 64x64 mask with one defect region
    gt_mask = np.zeros((64, 64), dtype=np.uint8)
    gt_mask[20:30, 20:30] = 255  # 10x10 square defect

    # Perfect anomaly map matching GT
    anomaly_map = np.zeros((64, 64), dtype=np.float32)
    anomaly_map[20:30, 20:30] = 10.0

    metrics = compute_pixel_metrics([gt_mask], [anomaly_map], fpr_limit=0.30)

    assert metrics["pixel_auroc"] == 1.0
    assert not np.isnan(metrics["au_pro"])
    assert metrics["au_pro"] >= 0.95


def test_aupro_no_defect_returns_nan():
    """Verify that when no defect regions exist, AU-PRO safely returns NaN."""
    gt_mask = np.zeros((64, 64), dtype=np.uint8)
    anomaly_map = np.random.rand(64, 64).astype(np.float32)

    metrics = compute_pixel_metrics([gt_mask], [anomaly_map])
    assert np.isnan(metrics["au_pro"])
