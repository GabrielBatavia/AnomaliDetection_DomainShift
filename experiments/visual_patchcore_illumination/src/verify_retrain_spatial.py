"""Verify retrain of Spatial PatchCore seed 0 using exact train_variants pipeline."""

from __future__ import annotations

import sys
from pathlib import Path
import tempfile
import numpy as np
import torch
from inspect_mvtec_ad2 import MVTecAD2Auditor
from train_variants import build_augmented_training_set
from run_patchcore import PatchCorePipeline
from audit_analysis import fast_auc


def main():
    dataset_root = "D:/Datasets/mvtec_ad2"
    category = "sheet_metal"
    auditor = MVTecAD2Auditor(dataset_root, category)
    splits = auditor.discover_splits()
    train_items = auditor.index_normal_split(splits["train"])
    val_items = auditor.index_normal_split(splits["validation"])
    test_items = auditor.index_test_public_split(splits["test_public"], splits.get("ground_truth"))

    train_paths = [Path(x["file_path"]) for x in train_items]
    val_tuples = [(x["image_id"], Path(x["file_path"])) for x in val_items]
    test_tuples = [(x["image_id"], Path(x["file_path"]), "original", x["label"]) for x in test_items]
    test_labels = np.array([x["label"] for x in test_items])

    ckpt_path = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/real_data_pilot/run_sheet_metal_20261114_032727/model_checkpoints/patchcore_spatial_seed0.pt")
    ckpt = torch.load(ckpt_path, map_location="cpu")
    saved_mb = ckpt["memory_bank"].cpu()
    saved_th = ckpt["threshold"]

    print("Re-running training using exact train_variants pipeline with seed=0...")
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        eff_paths = build_augmented_training_set(train_paths, "patchcore_spatial", tmp_dir, (256, 256))
        print(f"Effective paths count: {len(eff_paths)}")
        print(f"First 2 paths: {eff_paths[:2]}")
        print(f"Last 2 paths:  {eff_paths[-2:]}")

        pipe = PatchCorePipeline(max_capacity=5000, seed=0, device="cuda")
        pipe.fit_from_images(eff_paths, batch_size=16, target_capacity=5000)
        retrained_mb = pipe.memory_bank.cpu()

        diff = torch.max(torch.abs(retrained_mb - saved_mb)).item()
        print(f"Max absolute difference between retrained MB and saved MB: {diff:.8e}")

        th, _ = pipe.calibrate_threshold_from_validation(val_tuples, percentile=95.0, batch_size=16)
        preds = pipe.predict_images(test_tuples, batch_size=16)
        scores = np.array([p["score"] for p in preds])
        auc = fast_auc(test_labels, scores)

        print(f"Retrained threshold: {th:.6f} (saved: {saved_th:.6f})")
        print(f"Retrained AUROC:     {auc:.6f} (saved: 0.809259)")


if __name__ == "__main__":
    main()
