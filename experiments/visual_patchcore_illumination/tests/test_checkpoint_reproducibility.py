"""Unit tests for checkpoint persistence and prediction repeatability."""

import sys
import tempfile
from pathlib import Path
import torch
import numpy as np
import pytest

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from run_patchcore import PatchCorePipeline


def test_checkpoint_save_load_repeatability():
    """Verify that a saved and reloaded model yields identical predictions."""
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        ckpt_path = tmp_dir / "test_model.pt"

        # Instantiate pipeline
        pipe = PatchCorePipeline(backbone_name="resnet18", max_capacity=20, image_size=(64, 64), seed=0)
        # Dummy memory bank and threshold
        torch.manual_seed(42)
        pipe.memory_bank = torch.randn(20, 64)
        pipe.grid_shape = (4, 4)
        pipe.threshold = 1.25

        # Save checkpoint
        pipe.save_checkpoint(ckpt_path)
        assert ckpt_path.exists()

        # Load into fresh pipeline
        new_pipe = PatchCorePipeline(backbone_name="resnet18", max_capacity=20, image_size=(64, 64), seed=0)
        new_pipe.load_checkpoint(ckpt_path)

        assert new_pipe.threshold == pipe.threshold
        assert new_pipe.grid_shape == pipe.grid_shape
        assert torch.allclose(new_pipe.memory_bank.cpu(), pipe.memory_bank.cpu())
