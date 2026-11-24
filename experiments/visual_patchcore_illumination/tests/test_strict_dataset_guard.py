"""Unit tests for strict dataset availability enforcement."""

import sys
from pathlib import Path
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from inspect_mvtec_ad2 import MVTecAD2Auditor, OFFICIAL_EXPECTED_COUNTS
from pilot_orchestrator import run_pipeline


def test_strict_guard_raises_on_missing_dataset():
    """Verify that absent dataset raises FileNotFoundError and does not substitute fixtures."""
    non_existent = Path("D:/nonexistent_dataset_mvtec_ad2_path_xyz")
    auditor = MVTecAD2Auditor(non_existent, "sheet_metal")

    with pytest.raises(FileNotFoundError) as exc_info:
        auditor.verify_strict()

    assert "Official MVTec AD 2 directory for category 'sheet_metal' was NOT found" in str(exc_info.value)
    assert "Never substituting synthetic fixtures" in str(exc_info.value)


def test_official_expected_counts_registered():
    """Verify official expected counts are registered for sheet_metal."""
    expected = OFFICIAL_EXPECTED_COUNTS.get("sheet_metal")
    assert expected is not None
    assert expected["train_normal"] == 137
    assert expected["validation_normal"] == 19
    assert expected["test_public_normal"] == 24
    assert expected["test_public_defect"] == 90
    assert expected["test_public_total"] == 114
