"""Unit tests for paired condition integrity."""

import sys
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from evaluate import compute_paired_lighting_effects


def test_paired_score_alignment():
    # Synthetic test score dataframe with 2 images across 4 conditions
    rows = []
    for img_id, label in [("img0", 0), ("img1", 1)]:
        for cond, offset in [("original", 0.0), ("dark_075", 0.1), ("bright_125", 0.05), ("spatial_gradient", 0.15)]:
            rows.append({
                "category": "sheet_metal",
                "model": "patchcore_original",
                "seed": 0,
                "image_id": img_id,
                "condition": cond,
                "label": label,
                "score": 0.5 + offset if label == 0 else 1.5 + offset,
            })
    df = pd.DataFrame(rows)

    thresh_map = {("sheet_metal", "patchcore_original", 0): 0.52}
    paired_df = compute_paired_lighting_effects(df, thresh_map)

    assert not paired_df.empty
    assert len(paired_df) == 3  # dark_075, bright_125, spatial_gradient
    # Under original, img0 score was 0.50 (accepted, <= 0.52)
    # Under dark_075, img0 score is 0.60 (rejected, > 0.52) -> flip!
    dark_row = paired_df[paired_df["condition"] == "dark_075"].iloc[0]
    assert dark_row["flip_to_false_positive_count"] == 1
    assert np.isclose(dark_row["mean_delta_normal_score"], 0.1)
