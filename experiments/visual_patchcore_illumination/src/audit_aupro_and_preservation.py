"""Audit nontrivial test cases for AU-PRO@0.05 and small-defect preservation across resolutions."""

from __future__ import annotations

import sys
from pathlib import Path
import cv2
import numpy as np

from inspect_mvtec_ad2 import MVTecAD2Auditor
from evaluate import compute_pixel_metrics


def run_audit():
    print("=== 1. AUDIT NONTRIVIAL TEST CASES FOR AU-PRO@0.05 ===")
    np.random.seed(42)

    # Nontrivial multi-region, multi-image scenario:
    # Image 0: Defect-free normal image (128x128)
    # Image 1: Defect image with 3 distinct regions:
    #   - Region A: large (20x20) at top-left
    #   - Region B: medium (10x10) at center
    #   - Region C: tiny (3x3) at bottom-right
    gt0 = np.zeros((128, 128), dtype=np.uint8)
    gt1 = np.zeros((128, 128), dtype=np.uint8)
    gt1[10:30, 10:30] = 255     # Region A: 400 px
    gt1[60:70, 60:70] = 255     # Region B: 100 px
    gt1[100:103, 100:103] = 255 # Region C: 9 px

    # Map 0 (normal): low background noise [0.0, 2.0] with 1 local false alarm peak (score 5.0) of size 10 px
    map0 = np.random.uniform(0.0, 2.0, (128, 128)).astype(np.float32)
    map0[40:45, 40:42] = 5.0

    # Map 1: Region A strongly detected (score 9.0), Region B moderately detected (score 4.0), Region C weakly detected (score 1.5)
    map1 = np.random.uniform(0.0, 2.0, (128, 128)).astype(np.float32)
    map1[10:30, 10:30] = 9.0
    map1[60:70, 60:70] = 4.0
    map1[100:103, 100:103] = 1.5

    gt_list = [gt0, gt1]
    map_list = [map0, map1]

    res_05 = compute_pixel_metrics(gt_list, map_list, fpr_limit=0.05, num_thresholds=500)
    res_30 = compute_pixel_metrics(gt_list, map_list, fpr_limit=0.30, num_thresholds=500)

    print(f"Nontrivial Pixel AUROC: {res_05['pixel_auroc']:.6f}")
    print(f"Nontrivial AU-PRO @ 0.05: {res_05['au_pro']:.6f}")
    print(f"Nontrivial AU-PRO @ 0.30: {res_30['au_pro']:.6f}")

    print("\n=== 2. AUDIT SMALL DEFECT PRESERVATION: 256x256 vs 1024x256 ===")
    dataset_root = "D:/Datasets/mvtec_ad2"
    category = "sheet_metal"
    auditor = MVTecAD2Auditor(dataset_root, category)
    splits = auditor.discover_splits()
    test_items = auditor.index_test_public_split(splits["test_public"], splits.get("ground_truth"))
    defect_items = [x for x in test_items if x["label"] == 1]

    counts_256 = []
    counts_1024 = []
    zero_loss_256 = 0
    zero_loss_1024 = 0

    for item in defect_items:
        mask_orig = cv2.imread(item["mask_path"], cv2.IMREAD_GRAYSCALE)
        # Area-preserving resize
        m256 = cv2.resize(mask_orig, (256, 256), interpolation=cv2.INTER_AREA) > 0
        m1024 = cv2.resize(mask_orig, (1024, 256), interpolation=cv2.INTER_AREA) > 0

        n_256 = int(np.sum(m256))
        n_1024 = int(np.sum(m1024))

        counts_256.append(n_256)
        counts_1024.append(n_1024)
        if n_256 == 0:
            zero_loss_256 += 1
        if n_1024 == 0:
            zero_loss_1024 += 1

    print(f"Total defect masks: {len(defect_items)}")
    print(f"256x256:  Min defect px = {min(counts_256)}, Median px = {np.median(counts_256):.1f}, Zero-loss masks = {zero_loss_256}")
    print(f"1024x256: Min defect px = {min(counts_1024)}, Median px = {np.median(counts_1024):.1f}, Zero-loss masks = {zero_loss_1024}")
    ratio = float(np.median(counts_1024) / np.median(counts_256))
    print(f"Preservation ratio (1024x256 / 256x256 median px): {ratio:.2f}x")


if __name__ == "__main__":
    run_audit()
