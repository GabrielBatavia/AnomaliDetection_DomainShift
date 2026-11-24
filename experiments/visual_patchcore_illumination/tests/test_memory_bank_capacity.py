"""Unit tests for memory bank capacity matching across variants."""

import sys
from pathlib import Path
import torch
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from run_patchcore import greedy_coreset_subsampling


def test_coreset_capacity_constraint():
    torch.manual_seed(0)
    # Baseline candidate pool: 200 patches of dimension 64
    baseline_patches = torch.randn(200, 64)
    target_k = 50

    bank_baseline = greedy_coreset_subsampling(
        baseline_patches, target_capacity=target_k, dimension_reduction=32, seed=0
    )
    assert bank_baseline.shape == (50, 64)

    # Augmented candidate pool (e.g. Global 3x): 600 patches of dimension 64
    augmented_patches = torch.randn(600, 64)
    bank_augmented = greedy_coreset_subsampling(
        augmented_patches, target_capacity=target_k, dimension_reduction=32, seed=0
    )
    # Both must store exactly the same capacity K=50!
    assert bank_augmented.shape == (50, 64)
    assert bank_baseline.shape[0] == bank_augmented.shape[0] == target_k
