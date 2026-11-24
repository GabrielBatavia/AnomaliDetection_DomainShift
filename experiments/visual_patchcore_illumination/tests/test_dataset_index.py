"""Unit tests for MVTec AD 2 dataset indexing and layout auditing."""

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


def create_mock_mvtec_dataset(root_dir: Path, category: str = "sheet_metal"):
    cat_dir = root_dir / category
    train_dir = cat_dir / "train" / "good"
    val_dir = cat_dir / "validation" / "good"
    test_normal_dir = cat_dir / "test_public" / "good"
    test_defect_dir = cat_dir / "test_public" / "scratch"
    gt_dir = cat_dir / "ground_truth" / "scratch"

    for d in [train_dir, val_dir, test_normal_dir, test_defect_dir, gt_dir]:
        d.mkdir(parents=True, exist_ok=True)

    # 4 train images
    for i in range(4):
        img = Image.fromarray(np.full((64, 64, 3), 120 + i, dtype=np.uint8))
        img.save(train_dir / f"train_{i:03d}.png")

    # 2 validation images
    for i in range(2):
        img = Image.fromarray(np.full((64, 64, 3), 130 + i, dtype=np.uint8))
        img.save(val_dir / f"val_{i:03d}.png")

    # 2 test normal images
    for i in range(2):
        img = Image.fromarray(np.full((64, 64, 3), 140 + i, dtype=np.uint8))
        img.save(test_normal_dir / f"test_good_{i:03d}.png")

    # 2 test defect images with masks
    for i in range(2):
        img = Image.fromarray(np.full((64, 64, 3), 150 + i, dtype=np.uint8))
        img.save(test_defect_dir / f"test_defect_{i:03d}.png")
        mask = Image.fromarray(np.zeros((64, 64), dtype=np.uint8))
        mask.save(gt_dir / f"test_defect_{i:03d}_mask.png")


def test_mvtec_ad2_auditor():
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        create_mock_mvtec_dataset(tmp_dir, "sheet_metal")

        auditor = MVTecAD2Auditor(tmp_dir, "sheet_metal")
        report = auditor.audit()

        assert report["status"] == "VALID"
        assert report["train_normal_count"] == 4
        assert report["validation_normal_count"] == 2
        assert report["test_public_normal_count"] == 2
        assert report["test_public_defect_count"] == 2
        assert "scratch" in report["defect_types"]
        assert report["leakage_audit"]["has_leakage"] is False


def test_nonexistent_dataset():
    auditor = MVTecAD2Auditor("nonexistent_path_xyz", "sheet_metal")
    report = auditor.audit()
    assert report["status"] == "CATEGORY_DIR_NOT_FOUND"
