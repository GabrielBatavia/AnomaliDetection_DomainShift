"""Unit tests for anti-data leakage enforcement."""

import sys
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from inspect_mvtec_ad2 import MVTecAD2Auditor


def test_leakage_detection():
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        cat_dir = tmp_dir / "sheet_metal"
        train_dir = cat_dir / "train" / "good"
        val_dir = cat_dir / "validation" / "good"
        test_dir = cat_dir / "test_public" / "good"

        for d in [train_dir, val_dir, test_dir]:
            d.mkdir(parents=True, exist_ok=True)

        # Create duplicate file in both train and validation
        img = Image.fromarray(np.full((32, 32, 3), 100, dtype=np.uint8))
        img.save(train_dir / "sample_001.png")
        img.save(val_dir / "sample_001.png")  # LEAK!
        img.save(test_dir / "sample_002.png")

        auditor = MVTecAD2Auditor(tmp_dir, "sheet_metal")
        report = auditor.audit()

        assert report["leakage_audit"]["has_leakage"] is True
        assert "sample_001" in report["leakage_audit"]["name_leak_train_val"]
        assert report["status"] == "INCOMPLETE_OR_LEAKY"
