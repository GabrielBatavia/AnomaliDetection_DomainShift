"""Rigorous Matched Multi-Seed Reconciliation for PatchCore Baseline vs Spatial.

Uses the exact train_variants.py pipeline:
- Exact candidate pool: 137 normal images followed by 137 pre-rendered spatial gradient PNGs
- Exact feature extraction and layer alignment (Wide-ResNet-50-2, layers 2+3)
- Deterministic random projection matrix and initial facility center from CPU RNG
- GPU-accelerated exact distance minimization
- Exact calibration on 19 normal validation images (95th percentile)
- Exact inference on 114 test public images under original condition
- Evaluates seeds 0, 1, and 2 under 100% matched experimental conditions.
"""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
from typing import List, Tuple
import numpy as np
import pandas as pd
import torch
from PIL import Image

from inspect_mvtec_ad2 import MVTecAD2Auditor
from train_variants import build_augmented_training_set
from run_patchcore import PatchCorePipeline, get_default_transform, compute_anomaly_scores_and_maps
from audit_analysis import fast_auc


def exact_fast_coreset(
    features: torch.Tensor,
    target_capacity: int,
    dimension_reduction: int = 128,
    seed: int = 0,
    device: torch.device = torch.device("cuda"),
) -> torch.Tensor:
    """Minimax Facility Location Coreset Selection matching CPU math on GPU."""
    n_samples, d_feat = features.shape
    if n_samples <= target_capacity:
        return features.clone().cpu()

    torch.manual_seed(seed)
    # Generate random projection on CPU with seed for platform reproducibility
    proj_cpu = torch.randn(d_feat, dimension_reduction) / np.sqrt(dimension_reduction)
    first_idx = int(torch.randint(0, n_samples, (1,)).item())

    # Move to GPU
    proj_gpu = proj_cpu.to(device)
    feat_gpu = features.to(device)
    projected = torch.matmul(feat_gpu, proj_gpu)

    selected_indices: List[int] = [first_idx]
    min_distances = torch.norm(projected - projected[first_idx : first_idx + 1], dim=1)

    for _ in range(1, target_capacity):
        next_idx = int(torch.argmax(min_distances).item())
        selected_indices.append(next_idx)
        dist_new = torch.norm(projected - projected[next_idx : next_idx + 1], dim=1)
        min_distances = torch.minimum(min_distances, dist_new)

    return features[selected_indices].cpu()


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

    seeds = [0, 1, 2]
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    print("=== EXTRACTING CANDIDATE FEATURE POOLS (BATCH SIZE 16) ===", flush=True)
    pipe = PatchCorePipeline(max_capacity=5000, seed=0, device=device)
    extractor = pipe.feature_extractor
    transform = pipe.transform

    # 1. Baseline candidate pool (137 normal images)
    print("Extracting Baseline candidate features (137 images)...", flush=True)
    base_patches = []
    grid_shape = None
    for i in range(0, len(train_paths), 16):
        batch = train_paths[i : i + 16]
        tensors = torch.stack([transform(Image.open(p).convert("RGB")) for p in batch]).to(device)
        with torch.no_grad():
            pts, g_shape = extractor.extract_patch_features(tensors)
            grid_shape = g_shape
            b, n, d = pts.shape
            base_patches.append(pts.reshape(b * n, d).cpu())
    flat_base_pool = torch.cat(base_patches, dim=0)
    print(f"Baseline candidate pool shape: {flat_base_pool.shape}", flush=True)

    # 2. Spatial candidate pool (274 images: 137 normal + 137 spatial PNGs from build_augmented_training_set)
    print("Extracting Spatial candidate features using train_variants pipeline...", flush=True)
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        spat_paths = build_augmented_training_set(train_paths, "patchcore_spatial", tmp_dir, (256, 256))
        spat_patches = []
        for i in range(0, len(spat_paths), 16):
            batch = spat_paths[i : i + 16]
            tensors = torch.stack([transform(Image.open(p).convert("RGB")) for p in batch]).to(device)
            with torch.no_grad():
                pts, _ = extractor.extract_patch_features(tensors)
                b, n, d = pts.shape
                spat_patches.append(pts.reshape(b * n, d).cpu())
        flat_spat_pool = torch.cat(spat_patches, dim=0)
    print(f"Spatial candidate pool shape: {flat_spat_pool.shape}", flush=True)

    # 3. Validation and Test features (pre-extracted for speed)
    print("Pre-extracting Validation and Test patch features...", flush=True)
    val_images = [Image.open(p).convert("RGB") for _, p in val_tuples]
    val_pts_list = []
    for i in range(0, len(val_images), 16):
        batch = val_images[i : i + 16]
        tensors = torch.stack([transform(img) for img in batch]).to(device)
        with torch.no_grad():
            pts, _ = extractor.extract_patch_features(tensors)
            val_pts_list.append(pts.cpu())
    val_patches = torch.cat(val_pts_list, dim=0)

    test_images = [Image.open(p).convert("RGB") for _, p, _, _ in test_tuples]
    test_pts_list = []
    for i in range(0, len(test_images), 16):
        batch = test_images[i : i + 16]
        tensors = torch.stack([transform(img) for img in batch]).to(device)
        with torch.no_grad():
            pts, _ = extractor.extract_patch_features(tensors)
            test_pts_list.append(pts.cpu())
    test_patches = torch.cat(test_pts_list, dim=0)

    results = []
    for s in seeds:
        print(f"\n--- EVALUATING MATCHED SEED {s} ---", flush=True)
        # Baseline
        mb_base = exact_fast_coreset(flat_base_pool, target_capacity=5000, seed=s, device=device)
        val_sc_base, _ = compute_anomaly_scores_and_maps(val_patches, mb_base, grid_shape, (256, 256), device=device)
        th_base = float(np.percentile(val_sc_base.numpy(), 95.0))
        test_sc_base, _ = compute_anomaly_scores_and_maps(test_patches, mb_base, grid_shape, (256, 256), device=device)
        s_b = test_sc_base.numpy()
        auc_b = fast_auc(test_labels, s_b)
        rec_b = float(np.mean(s_b[test_labels == 1] > th_base))
        fpr_b = float(np.mean(s_b[test_labels == 0] > th_base))

        # Spatial
        mb_spat = exact_fast_coreset(flat_spat_pool, target_capacity=5000, seed=s, device=device)
        val_sc_spat, _ = compute_anomaly_scores_and_maps(val_patches, mb_spat, grid_shape, (256, 256), device=device)
        th_spat = float(np.percentile(val_sc_spat.numpy(), 95.0))
        test_sc_spat, _ = compute_anomaly_scores_and_maps(test_patches, mb_spat, grid_shape, (256, 256), device=device)
        s_s = test_sc_spat.numpy()
        auc_s = fast_auc(test_labels, s_s)
        rec_s = float(np.mean(s_s[test_labels == 1] > th_spat))
        fpr_s = float(np.mean(s_s[test_labels == 0] > th_spat))

        delta_auc = auc_s - auc_b
        delta_rec = rec_s - rec_b

        res = {
            "seed": s,
            "orig_threshold": th_base,
            "spat_threshold": th_spat,
            "orig_auroc": auc_b,
            "spat_auroc": auc_s,
            "delta_auroc": delta_auc,
            "orig_recall": rec_b,
            "spat_recall": rec_s,
            "delta_recall": delta_rec,
            "orig_fpr": fpr_b,
            "spat_fpr": fpr_s,
        }
        results.append(res)
        print(f"Seed {s}: Baseline AUROC={auc_b:.6f}, Spatial AUROC={auc_s:.6f}, Delta={delta_auc:+.6f}", flush=True)
        print(f"Seed {s}: Baseline Rec={rec_b*100:.2f}%, Spatial Rec={rec_s*100:.2f}%, Delta={delta_rec*100:+.2f}%", flush=True)

    df_res = pd.DataFrame(results)
    out_dir = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/real_data_pilot/run_sheet_metal_20261114_032727/scientific_audit")
    csv_out = out_dir / "matched_multiseed_reconciliation.csv"
    df_res.to_csv(csv_out, index=False)
    print("\n=== MATCHED MULTI-SEED RECONCILIATION COMPLETE ===", flush=True)
    print(df_res.to_string(), flush=True)


if __name__ == "__main__":
    main()
