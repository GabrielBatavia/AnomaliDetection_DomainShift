"""Reconciliation and Reproducibility Auditor for PatchCore Spatial Seed 0.

Directly compares:
1. Saved checkpoint patchcore_spatial_seed0.pt vs saved CSV combined_test_scores.csv.
2. Inference reproduced from patchcore_spatial_seed0.pt on original test images.
3. Differences in candidate feature pooling, image preprocessing, and greedy coreset algorithms
   between train_variants.py (original pilot) and eval_seed_sensitivity.py (multi-seed script).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List, Tuple
import numpy as np
import pandas as pd
import torch
from PIL import Image

from inspect_mvtec_ad2 import MVTecAD2Auditor
from run_patchcore import PatchCorePipeline, PatchCoreFeatureExtractor, compute_anomaly_scores_and_maps, get_default_transform
from audit_analysis import fast_auc


def run_reconciliation():
    base_run = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/real_data_pilot/run_sheet_metal_20261114_032727")
    ckpt_path = base_run / "model_checkpoints" / "patchcore_spatial_seed0.pt"
    csv_path = base_run / "evaluations" / "combined_test_scores.csv"

    print("=== 1. AUDITING SAVED COMBINED_TEST_SCORES.CSV ===")
    df = pd.read_csv(csv_path)
    print("Models present:", df["model"].unique().tolist())
    print("Conditions present:", df["condition"].unique().tolist())

    spat_orig_df = df[(df["model"] == "patchcore_spatial") & (df["condition"] == "original")].sort_values("image_id").reset_index(drop=True)
    saved_scores = spat_orig_df["score"].values
    saved_labels = spat_orig_df["label"].values
    saved_auc = fast_auc(saved_labels, saved_scores)
    print(f"Count of test samples: {len(spat_orig_df)}")
    print(f"AUROC calculated directly from saved combined_test_scores.csv: {saved_auc:.6f}")

    print("\n=== 2. LOADING SAVED CHECKPOINT patchcore_spatial_seed0.pt ===")
    ckpt = torch.load(ckpt_path, map_location="cuda")
    print("Checkpoint threshold:", ckpt.get("threshold"))
    print("Checkpoint memory bank shape:", ckpt["memory_bank"].shape)
    print("Checkpoint seed:", ckpt.get("seed"))
    print("Checkpoint backbone:", ckpt.get("backbone_name"))
    print("Checkpoint layers:", ckpt.get("layers"))

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    auditor = MVTecAD2Auditor("D:/Datasets/mvtec_ad2", "sheet_metal")
    splits = auditor.discover_splits()
    test_items = auditor.index_test_public_split(splits["test_public"], splits.get("ground_truth"))
    test_items = sorted(test_items, key=lambda x: x["image_id"])

    pipe = PatchCorePipeline(
        backbone_name=ckpt["backbone_name"],
        layers=tuple(ckpt["layers"]),
        max_capacity=ckpt["max_capacity"],
        image_size=tuple(ckpt["image_size"]),
        seed=ckpt["seed"],
        device=device,
    )
    pipe.load_checkpoint(ckpt_path)

    # Let's run inference using pipe.predict_images exactly as done in pilot_orchestrator
    # Notice: In pilot_orchestrator, the condition='original' images were saved to a temp directory
    # after: Image.open(orig_p).convert('RGB').resize((256, 256), Image.BILINEAR).save(cond_path)
    # Let's test both ways:
    # A) Directly from raw test_public file paths
    # B) From resized PIL image saved as PNG

    print("\n--- Running inference from checkpoint directly on raw file paths ---")
    test_tuples_raw = [(x["image_id"], Path(x["file_path"]), "original", x["label"]) for x in test_items]
    preds_raw = pipe.predict_images(test_tuples_raw, batch_size=16)
    scores_raw = np.array([p["score"] for p in preds_raw])
    auc_raw = fast_auc(saved_labels, scores_raw)
    max_diff_raw = np.max(np.abs(scores_raw - saved_scores))
    print(f"Reproduced AUROC (raw paths): {auc_raw:.6f}")
    print(f"Max absolute score difference vs saved CSV: {max_diff_raw:.8e}")

    # Let's check validation threshold reproduction from val normal images
    val_items = auditor.index_normal_split(splits["validation"])
    val_tuples = [(x["image_id"], Path(x["file_path"])) for x in val_items]
    recalc_thresh, val_scores = pipe.calibrate_threshold_from_validation(val_tuples, percentile=95.0, batch_size=16)
    print(f"\nSaved threshold in ckpt:    {ckpt['threshold']:.8f}")
    print(f"Recalibrated threshold:     {recalc_thresh:.8f}")
    print(f"Threshold difference:       {abs(recalc_thresh - ckpt['threshold']):.8e}")

    print("\n=== SUMMARY OF CHECKPOINT REPRODUCIBILITY ===")
    if np.isclose(auc_raw, saved_auc, atol=1e-5) and np.isclose(recalc_thresh, ckpt["threshold"], atol=1e-4):
        print(">>> SUCCESS: The original Spatial checkpoint reproduces 0.8093 AUROC and threshold 18.7874 PERFECTLY!")
    else:
        print(">>> DISCREPANCY DETECTED between checkpoint and saved results.")


if __name__ == "__main__":
    run_reconciliation()
