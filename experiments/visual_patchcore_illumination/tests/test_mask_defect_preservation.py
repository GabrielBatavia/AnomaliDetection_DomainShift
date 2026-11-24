"""Unit tests for small defect preservation during resizing and preprocessing."""

import sys
from pathlib import Path
import numpy as np
from PIL import Image
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


from inspect_mvtec_ad2 import resize_mask_preserving_defects


def test_thin_scratch_mask_preservation():
    """Verify that thin 1-pixel scratch is preserved using resize_mask_preserving_defects."""
    orig_size = (512, 512)
    target_size = (256, 256)

    mask = np.zeros(orig_size, dtype=np.uint8)
    # 1-pixel wide vertical scratch at odd coordinate 251
    mask[100:200, 251] = 255

    # Safe resizing that preserves defects
    safe_mask = resize_mask_preserving_defects(mask, target_size)

    assert np.any(safe_mask > 0)
    assert np.sum(safe_mask > 0) >= 50
