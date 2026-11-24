"""Multi-seed coreset sensitivity audit for PatchCore.

Tests whether the Spatial model's advantage over Baseline is consistent across multiple coreset seeds (0, 1, 2).
Uses safe batch size 16 forward passes to keep GPU VRAM below 1.5 GB.
GPU-accelerated coreset selection ensures fast deterministic execution.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from PIL import Image

from inspect_mvtec_ad2 import MVTecAD2Auditor
from run_patchcore import PatchCoreFeatureExtractor, get_default_transform, compute_anomaly_scores_and_maps
from generate_lighting import transform_image
from audit_analysis import fast_auc


def extract_in_batches(extractor: PatchCoreFeatureExtractor, images: List[Image.Image], transform, batch_size: int = 16):
    all_patches = []
    grid_shape = None
    for i in range(0, len(images), batch_size):
        chunk = images[i : i + batch_size]
        tensors = torch.stack([transform(img) for img in chunk]).to(extractor.device)
        with torch.no_grad():
            patches, g_shape = extractor.extract_patch_features(tensors)
            grid_shape = g_shape
            all_patches.append(patches.cpu())
    return torch.cat(all_patches, dim=0), grid_shape


def gpu_greedy_coreset(
    features: torch.Tensor,
    target_capacity: int,
    dimension_reduction: int = 128,
    seed: int = 0,
    device: torch.device = torch.device("cuda"),
) -> torch.Tensor:
    """Minimax Facility Location Coreset Selection accelerated on GPU."""
    n_samples, d_feat = features.shape
    if n_samples <= target_capacity:
        return features.clone().cpu()

    # Generate random projection on CPU with seed for deterministic reproducibility across platforms
    torch.manual_seed(seed)
    if dimension_reduction > 0 and dimension_reduction < d_feat:
        proj = (torch.randn(d_feat, dimension_reduction) / np.sqrt(dimension_reduction)).to(device)
        feat_dev = features.to(device)
        projected = torch.matmul(feat_dev, proj)
    else:
        projected = features.to(device)

    first_idx = int(torch.randint(0, n_samples, (1,)).item())
    selected_indices: List[int] = [first_idx]

    min_distances = torch.norm(projected - projected[first_idx : first_idx + 1], dim=1)

    for i in range(1, target_capacity):
        next_idx = int(torch.argmax(min_distances).item())
        selected_indices.append(next_idx)
        dist_new = torch.norm(projected - projected[next_idx : next_idx + 1], dim=1)
        min_distances = torch.minimum(min_distances, dist_new)

    return features[selected_indices].cpu()


def run_seed_audit():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}", flush=True)

    dataset_root = "D:/Datasets/mvtec_ad2"
    category = "sheet_metal"
    image_size = (256, 256)
    target_capacity = 5000
    seeds = [0, 1, 2]

    auditor = MVTecAD2Auditor(dataset_root, category)
    splits = auditor.discover_splits()
    train_items = auditor.index_normal_split(splits["train"])
    val_items = auditor.index_normal_split(splits["validation"])
    test_items = auditor.index_test_public_split(splits["test_public"], splits.get("ground_truth"))

    transform = get_default_transform(image_size)
    extractor = PatchCoreFeatureExtractor(backbone_name="wide_resnet50_2", layers=("layer2", "layer3"), device=device)

    # 1. Validation and test features (batch size 16)
    print("Extracting validation and test features (batch size 16)...", flush=True)
    val_images = [Image.open(x["file_path"]).convert("RGB") for x in val_items]
    val_patches, grid_shape = extract_in_batches(extractor, val_images, transform, batch_size=16)

    test_images = [Image.open(x["file_path"]).convert("RGB") for x in test_items]
    test_labels = np.array([x["label"] for x in test_items])
    test_patches, _ = extract_in_batches(extractor, test_images, transform, batch_size=16)

    # 2. Train features
    print("Extracting normal train features (batch size 16)...", flush=True)
    train_images_orig = [Image.open(x["file_path"]).convert("RGB") for x in train_items]
    train_patches_orig, _ = extract_in_batches(extractor, train_images_orig, transform, batch_size=16)
    flat_train_orig = train_patches_orig.reshape(-1, train_patches_orig.shape[-1])

    print("Extracting spatial augmented train features (batch size 16)...", flush=True)
    train_images_spat = []
    for img in train_images_orig:
        train_images_spat.append(img)
        train_images_spat.append(transform_image(img, "spatial_gradient"))
    train_patches_spat, _ = extract_in_batches(extractor, train_images_spat, transform, batch_size=16)
    flat_train_spat = train_patches_spat.reshape(-1, train_patches_spat.shape[-1])

    print(f"Candidate pools: Original={flat_train_orig.shape[0]} patches, Spatial={flat_train_spat.shape[0]} patches.", flush=True)

    records = []
    for s in seeds:
        print(f"--- Running Coreset Seed {s} (GPU accelerated) ---", flush=True)

        # Baseline coreset
        mb_orig = gpu_greedy_coreset(flat_train_orig, target_capacity=target_capacity, seed=s, device=device)
        # Spatial coreset
        mb_spat = gpu_greedy_coreset(flat_train_spat, target_capacity=target_capacity, seed=s, device=device)

        # Val threshold
        val_scores_orig, _ = compute_anomaly_scores_and_maps(val_patches, mb_orig, grid_shape, image_size, device=device)
        th_orig = float(np.percentile(val_scores_orig.numpy(), 95.0))

        val_scores_spat, _ = compute_anomaly_scores_and_maps(val_patches, mb_spat, grid_shape, image_size, device=device)
        th_spat = float(np.percentile(val_scores_spat.numpy(), 95.0))

        # Test scores
        test_scores_orig, _ = compute_anomaly_scores_and_maps(test_patches, mb_orig, grid_shape, image_size, device=device)
        test_scores_spat, _ = compute_anomaly_scores_and_maps(test_patches, mb_spat, grid_shape, image_size, device=device)

        s_o = test_scores_orig.numpy()
        s_s = test_scores_spat.numpy()

        auc_o = fast_auc(test_labels, s_o)
        auc_s = fast_auc(test_labels, s_s)

        norm_mask = (test_labels == 0)
        def_mask = (test_labels == 1)

        rec_o = float(np.mean(s_o[def_mask] > th_orig))
        rec_s = float(np.mean(s_s[def_mask] > th_spat))

        fpr_o = float(np.mean(s_o[norm_mask] > th_orig))
        fpr_s = float(np.mean(s_s[norm_mask] > th_spat))

        rec = {
            "seed": s,
            "orig_threshold": th_orig,
            "spat_threshold": th_spat,
            "orig_auroc": auc_o,
            "spat_auroc": auc_s,
            "delta_auroc": auc_s - auc_o,
            "orig_recall": rec_o,
            "spat_recall": rec_s,
            "delta_recall": rec_s - rec_o,
            "orig_fpr": fpr_o,
            "spat_fpr": fpr_s,
        }
        records.append(rec)
        print(f"Seed {s}: Orig AUROC={auc_o:.4f}, Spat AUROC={auc_s:.4f}, Delta={auc_s - auc_o:+.4f} | Orig Rec={rec_o*100:.1f}%, Spat Rec={rec_s*100:.1f}%", flush=True)

    df_seeds = pd.DataFrame(records)
    out_dir = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/real_data_pilot/run_sheet_metal_20261114_032727/scientific_audit")
    df_seeds.to_csv(out_dir / "coreset_seed_sensitivity.csv", index=False)
    print("\nCoreset seed audit complete. Summary table:", flush=True)
    print(df_seeds.to_string(), flush=True)


if __name__ == "__main__":
    run_seed_audit()
