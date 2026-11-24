"""Master Orchestrator for Aspect-Ratio and Illumination Ablation.

Frozen Experimental Protocol:
- Compares 256x256 (4:1 anisotropic squashing) vs 1024x256 (1:1 aspect-ratio preserving)
- Compares Original PatchCore vs Spatial Illumination Augmentation
- Holds constant: Wide-ResNet-50-2, layers 2+3, memory-bank capacity K=5000,
  normal validation 95th-percentile threshold calibration, and evaluation protocol.
- Evaluates seeds 0, 1, 2.
- Evaluates Image AUROC, Pixel AUROC, AU-PRO@0.05, AU-PRO@0.30, FPR, Defect Recall,
  and paired synthetic illumination stress tests (original, bright_125, dark_075, spatial_gradient).
- Memory-efficient streaming with disk memory mapping to prevent CPU/GPU OOM.
"""

from __future__ import annotations

import argparse
import gc
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cv2
import numpy as np
import pandas as pd
from scipy.ndimage import label as label_regions
from sklearn.metrics import roc_auc_score
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import models, transforms

from inspect_mvtec_ad2 import MVTecAD2Auditor
from train_variants import build_augmented_training_set
from generate_lighting import transform_image
from audit_analysis import fast_auc


IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def get_transform(image_size: Tuple[int, int]) -> transforms.Compose:
    w, h = image_size
    return transforms.Compose([
        transforms.Resize((h, w), interpolation=transforms.InterpolationMode.BILINEAR),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])


class ResNetPatchExtractor(torch.nn.Module):
    """Memory-efficient Wide-ResNet-50-2 layer2+layer3 patch feature extractor."""

    def __init__(self, device: torch.device):
        super().__init__()
        self.device = device
        self.model = models.wide_resnet50_2(weights=models.Wide_ResNet50_2_Weights.DEFAULT).to(device)
        self.model.eval()
        for p in self.model.parameters():
            p.requires_grad = False

        self._features: Dict[str, torch.Tensor] = {}
        self.model.layer2.register_forward_hook(self._hook("layer2"))
        self.model.layer3.register_forward_hook(self._hook("layer3"))

    def _hook(self, name: str):
        def fn(module, inp, out):
            self._features[name] = out
        return fn

    @torch.no_grad()
    def extract_patches(self, x: torch.Tensor) -> Tuple[torch.Tensor, Tuple[int, int]]:
        self._features.clear()
        _ = self.model(x.to(self.device))
        l2 = self._features["layer2"]
        l3 = self._features["layer3"]
        h_ref, w_ref = l2.shape[-2:]

        l3_up = F.interpolate(l3, size=(h_ref, w_ref), mode="bilinear", align_corners=False)
        concat = torch.cat([l2, l3_up], dim=1)
        pooled = F.avg_pool2d(concat, kernel_size=3, stride=1, padding=1)

        b, d, h, w = pooled.shape
        patches = pooled.permute(0, 2, 3, 1).reshape(b, h * w, d)
        return patches, (h, w)


def precompute_regions(ground_truth_masks: List[np.ndarray]) -> List[Tuple[int, np.ndarray]]:
    """Precompute connected defect components once per resolution."""
    regions = []
    for img_idx, mask in enumerate(ground_truth_masks):
        labeled, num_features = label_regions(mask > 0)
        for r_id in range(1, num_features + 1):
            r_mask = (labeled == r_id)
            regions.append((img_idx, r_mask))
    return regions


def fast_pixel_metrics_unified(
    ground_truth_masks: List[np.ndarray],
    anomaly_maps: List[np.ndarray],
    precomputed_regions: List[Tuple[int, np.ndarray]],
    num_thresholds: int = 200,
) -> Dict[str, float]:
    """Unified single-pass calculation of Pixel AUROC, AU-PRO@0.05, and AU-PRO@0.30."""
    flat_gt = np.concatenate([m.ravel() > 0 for m in ground_truth_masks])
    flat_maps = np.concatenate([a.ravel() for a in anomaly_maps]).astype(np.float32)

    px_auc = float(roc_auc_score(flat_gt, flat_maps)) if len(np.unique(flat_gt)) >= 2 else np.nan
    normal_scores = np.sort(flat_maps[~flat_gt])
    total_normal = len(normal_scores)

    region_values = [np.sort(anomaly_maps[img_idx][r_mask]) for img_idx, r_mask in precomputed_regions]
    if not region_values or total_normal == 0:
        return {"pixel_auroc": px_auc, "aupro_05": np.nan, "aupro_30": np.nan}

    min_val, max_val = float(flat_maps.min()), float(flat_maps.max())
    thresholds = np.linspace(max_val, min_val, num_thresholds)

    fpr_list = []
    pro_list = []
    for th in thresholds:
        idx = np.searchsorted(normal_scores, th, side="left")
        fp = total_normal - idx
        fpr = fp / total_normal

        pros = []
        for r_vals in region_values:
            r_idx = np.searchsorted(r_vals, th, side="left")
            overlap = len(r_vals) - r_idx
            pros.append(overlap / len(r_vals))
        fpr_list.append(fpr)
        pro_list.append(float(np.mean(pros)))

    fpr_list.extend([0.0, 1.0])
    pro_list.extend([0.0, 1.0])
    df = pd.DataFrame({"fpr": fpr_list, "pro": pro_list}).sort_values("fpr").groupby("fpr", as_index=False)["pro"].max()

    eval_fpr_05 = np.linspace(0.0, 0.05, 200)
    interp_pro_05 = np.interp(eval_fpr_05, df["fpr"].values, df["pro"].values)
    aupro_05 = float(np.trapezoid(interp_pro_05, eval_fpr_05) / 0.05)

    eval_fpr_30 = np.linspace(0.0, 0.30, 200)
    interp_pro_30 = np.interp(eval_fpr_30, df["fpr"].values, df["pro"].values)
    aupro_30 = float(np.trapezoid(interp_pro_30, eval_fpr_30) / 0.30)

    return {"pixel_auroc": px_auc, "aupro_05": aupro_05, "aupro_30": aupro_30}


def exact_gpu_coreset(
    features: torch.Tensor | np.memmap,
    target_capacity: int = 5000,
    dimension_reduction: int = 128,
    seed: int = 0,
    device: torch.device = torch.device("cuda"),
) -> torch.Tensor:
    """Minimax Facility Location Coreset Selection on GPU (supports Tensor or np.memmap)."""
    n_samples, d_feat = features.shape
    if n_samples <= target_capacity:
        if isinstance(features, np.memmap):
            return torch.from_numpy(np.array(features)).cpu()
        return features.clone().cpu()

    torch.manual_seed(seed)
    proj_cpu = torch.randn(d_feat, dimension_reduction) / np.sqrt(dimension_reduction)
    first_idx = int(torch.randint(0, n_samples, (1,)).item())

    # Move projection to GPU
    proj_gpu = proj_cpu.to(device)
    
    # Project in chunks to conserve VRAM
    chunk_size = 50000
    projected_list = []
    for i in range(0, n_samples, chunk_size):
        if isinstance(features, np.memmap):
            chunk_np = np.array(features[i : i + chunk_size])
            chunk = torch.from_numpy(chunk_np).to(device)
        else:
            chunk = features[i : i + chunk_size].to(device)
        projected_list.append(torch.matmul(chunk, proj_gpu))
        del chunk
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    projected = torch.cat(projected_list, dim=0)
    del projected_list

    selected_indices: List[int] = [first_idx]
    min_distances = torch.norm(projected - projected[first_idx : first_idx + 1], dim=1)

    for i in range(1, target_capacity):
        next_idx = int(torch.argmax(min_distances).item())
        selected_indices.append(next_idx)
        dist_new = torch.norm(projected - projected[next_idx : next_idx + 1], dim=1)
        min_distances = torch.minimum(min_distances, dist_new)

    del projected, min_distances
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    if isinstance(features, np.memmap):
        sel_arr = np.array(selected_indices, dtype=np.int64)
        selected_feats = np.array(features[sel_arr])
        return torch.from_numpy(selected_feats).cpu()
    else:
        return features[selected_indices].cpu()


def compute_scores_and_maps(
    patch_features: torch.Tensor,
    memory_bank: torch.Tensor,
    grid_shape: Tuple[int, int],
    target_image_size: Tuple[int, int],  # (W, H)
    b_neighbors: int = 9,
    device: torch.device = torch.device("cuda"),
) -> Tuple[torch.Tensor, torch.Tensor]:
    """Compute PatchCore nearest-neighbor anomaly scores and anomaly maps."""
    b_size, n_patches, d = patch_features.shape
    m_size = memory_bank.shape[0]

    patch_features = patch_features.to(device)
    mem = memory_bank.to(device)

    flat_patches = patch_features.reshape(b_size * n_patches, d)
    k_val = min(b_neighbors, m_size)
    chunk_size = 1024
    topk_list = []

    for c_start in range(0, flat_patches.shape[0], chunk_size):
        c_end = min(c_start + chunk_size, flat_patches.shape[0])
        chunk = flat_patches[c_start:c_end]
        x2 = torch.sum(chunk**2, dim=1, keepdim=True)
        y2 = torch.sum(mem**2, dim=1, keepdim=True).t()
        xy = torch.matmul(chunk, mem.t())
        dist_sq = torch.clamp(x2 + y2 - 2 * xy, min=0.0)
        dists = torch.sqrt(dist_sq + 1e-8)
        topk_c, _ = torch.topk(dists, k=k_val, dim=1, largest=False)
        topk_list.append(topk_c)

    topk_dists = torch.cat(topk_list, dim=0)
    patch_dists = topk_dists[:, 0].reshape(b_size, n_patches)
    max_patch_vals, max_patch_idx = torch.max(patch_dists, dim=1)

    if b_neighbors > 1 and m_size > 1:
        batch_indices = torch.arange(b_size, device=device)
        flat_max_indices = batch_indices * n_patches + max_patch_idx
        max_patch_topk = topk_dists[flat_max_indices]
        exp_dists = torch.exp(max_patch_topk)
        weight = 1.0 - (exp_dists[:, 0] / (torch.sum(exp_dists, dim=1) + 1e-8))
        image_scores = weight * max_patch_vals
    else:
        image_scores = max_patch_vals

    # Reshape and interpolate to target image size: (H, W)
    w_target, h_target = target_image_size
    h_p, w_p = grid_shape
    anomaly_grids = patch_dists.reshape(b_size, 1, h_p, w_p)
    maps = F.interpolate(anomaly_grids, size=(h_target, w_target), mode="bilinear", align_corners=False)

    # Gaussian smoothing with sigma=4
    kernel_size = 2 * int(4.0 * 2) + 1
    x = torch.arange(kernel_size, dtype=torch.float32, device=device) - kernel_size // 2
    gaussian_1d = torch.exp(-0.5 * (x / 4.0) ** 2)
    gaussian_1d = gaussian_1d / gaussian_1d.sum()
    gaussian_2d = torch.outer(gaussian_1d, gaussian_1d).unsqueeze(0).unsqueeze(0)

    pad = kernel_size // 2
    smoothed_maps = F.conv2d(maps, gaussian_2d, padding=pad).squeeze(1)

    return image_scores.cpu(), smoothed_maps.cpu()


def extract_in_batches_mmap(
    extractor: ResNetPatchExtractor,
    paths: List[Path],
    transform,
    mmap_path: Path,
    batch_size: int = 8,
) -> Tuple[np.memmap, Tuple[int, int]]:
    """Extract patch features directly into a disk-backed memory map to eliminate CPU RAM allocation limits."""
    dummy_img = transform(Image.open(paths[0]).convert("RGB")).unsqueeze(0).to(extractor.device)
    with torch.no_grad():
        dummy_pts, grid_shape = extractor.extract_patches(dummy_img)
        d_feat = dummy_pts.shape[-1]
        n_patches_per_img = dummy_pts.shape[1]

    total_patches = len(paths) * n_patches_per_img
    mmap_arr = np.memmap(mmap_path, dtype=np.float32, mode="w+", shape=(total_patches, d_feat))

    cursor = 0
    for i in range(0, len(paths), batch_size):
        batch = paths[i : i + batch_size]
        tensors = torch.stack([transform(Image.open(p).convert("RGB")) for p in batch]).to(extractor.device)
        with torch.no_grad():
            pts, _ = extractor.extract_patches(tensors)
            b, n, d = pts.shape
            flat_pts = pts.reshape(b * n, d).cpu().numpy()
            mmap_arr[cursor : cursor + flat_pts.shape[0]] = flat_pts
            cursor += flat_pts.shape[0]
            del pts, tensors, flat_pts
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

    mmap_arr.flush()
    return mmap_arr, grid_shape


def run_ablation():
    start_time = time.time()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"=== ASPECT-RATIO AND ILLUMINATION ABLATION (DEVICE: {device}) ===", flush=True)

    dataset_root = "D:/Datasets/mvtec_ad2"
    category = "sheet_metal"
    auditor = MVTecAD2Auditor(dataset_root, category)
    splits = auditor.discover_splits()
    train_items = auditor.index_normal_split(splits["train"])
    val_items = auditor.index_normal_split(splits["validation"])
    test_items = auditor.index_test_public_split(splits["test_public"], splits.get("ground_truth"))

    train_paths = [Path(x["file_path"]) for x in train_items]
    val_paths = [Path(x["file_path"]) for x in val_items]
    test_paths = [Path(x["file_path"]) for x in test_items]
    test_labels = np.array([x["label"] for x in test_items])

    output_dir = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation")
    output_dir.mkdir(parents=True, exist_ok=True)
    ckpt_dir = output_dir / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    maps_dir = output_dir / "anomaly_maps"
    maps_dir.mkdir(parents=True, exist_ok=True)
    temp_dir = output_dir / "temp_cache"
    temp_dir.mkdir(parents=True, exist_ok=True)

    extractor = ResNetPatchExtractor(device=device)
    resolutions = [(256, 256), (1024, 256)]
    variants = ["original", "spatial"]
    seeds = [0, 1, 2]
    conditions = ["original", "bright_125", "dark_075", "spatial_gradient"]

    all_metric_rows = []
    all_prediction_rows = []

    for w_img, h_img in resolutions:
        res_tag = f"{w_img}x{h_img}"
        print(f"\n==========================================", flush=True)
        print(f"--- PROCESSING RESOLUTION: {res_tag} ---", flush=True)
        print(f"==========================================", flush=True)

        transform = get_transform((w_img, h_img))

        # 1. Prepare Augmented Training Paths
        print(f"[{res_tag}] Building candidate training sets...", flush=True)
        spat_train_paths = build_augmented_training_set(train_paths, "patchcore_spatial", temp_dir, image_size=(w_img, h_img))
        
        # 2. Extract Candidate Patch Pools into Disk Memmaps
        orig_mmap_path = temp_dir / f"orig_pool_{res_tag}.mmap"
        spat_mmap_path = temp_dir / f"spat_pool_{res_tag}.mmap"

        print(f"[{res_tag}] Extracting Original candidate pool (137 images) to memmap...", flush=True)
        orig_pool, grid_shape = extract_in_batches_mmap(extractor, train_paths, transform, orig_mmap_path, batch_size=8)
        print(f"[{res_tag}] Original candidate pool: {orig_pool.shape} patches (grid: {grid_shape})", flush=True)

        print(f"[{res_tag}] Extracting Spatial candidate pool (274 images) to memmap...", flush=True)
        spat_pool, _ = extract_in_batches_mmap(extractor, spat_train_paths, transform, spat_mmap_path, batch_size=8)
        print(f"[{res_tag}] Spatial candidate pool: {spat_pool.shape} patches", flush=True)

        # 3. Extract Validation Patches
        print(f"[{res_tag}] Extracting Validation normal patches (19 images)...", flush=True)
        val_pts_list = []
        for i in range(0, len(val_paths), 8):
            batch = val_paths[i : i + 8]
            tensors = torch.stack([transform(Image.open(p).convert("RGB")) for p in batch]).to(device)
            with torch.no_grad():
                pts, _ = extractor.extract_patches(tensors)
                val_pts_list.append(pts.cpu())
        val_patches = torch.cat(val_pts_list, dim=0)

        # 4. Prepare and Cache Test Patches per Condition on Disk
        print(f"[{res_tag}] Extracting and caching Test patches for 4 conditions (114 images each)...", flush=True)
        test_cache_files = {}
        for cond in conditions:
            cond_file = temp_dir / f"test_{res_tag}_{cond}.pt"
            if not cond_file.exists():
                cond_pts_list = []
                for i in range(0, len(test_items), 8):
                    batch_items = test_items[i : i + 8]
                    tensors = []
                    for item in batch_items:
                        img = Image.open(item["file_path"]).convert("RGB").resize((w_img, h_img), Image.BILINEAR)
                        if cond != "original":
                            img = transform_image(img, cond)
                        tensors.append(transforms.Compose([
                            transforms.ToTensor(),
                            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
                        ])(img))
                    batch_tensor = torch.stack(tensors).to(device)
                    with torch.no_grad():
                        pts, _ = extractor.extract_patches(batch_tensor)
                        cond_pts_list.append(pts.cpu())
                cond_tensor = torch.cat(cond_pts_list, dim=0)
                torch.save(cond_tensor, cond_file)
                del cond_tensor, cond_pts_list
            test_cache_files[cond] = cond_file

        # 5. Prepare Ground Truth Masks and Precompute Connected Defect Regions
        gt_masks = []
        for item in test_items:
            if item["label"] == 1:
                m = cv2.imread(item["mask_path"], cv2.IMREAD_GRAYSCALE)
                m_res = cv2.resize(m, (w_img, h_img), interpolation=cv2.INTER_AREA) > 0
                gt_masks.append(m_res.astype(np.uint8) * 255)
            else:
                gt_masks.append(np.zeros((h_img, w_img), dtype=np.uint8))
        precomputed_regions = precompute_regions(gt_masks)
        print(f"[{res_tag}] Precomputed {len(precomputed_regions)} connected defect regions for AU-PRO.", flush=True)

        # 6. Run Ablation for (variant, seed)
        for var in variants:
            pool = orig_pool if var == "original" else spat_pool
            for s in seeds:
                t_fit_start = time.time()
                model_tag = f"{res_tag}_{var}_seed{s}"
                print(f"\n--- Running: {model_tag} ---", flush=True)

                # Coreset selection (K=5000)
                mb = exact_gpu_coreset(pool, target_capacity=5000, seed=s, device=device)
                fit_duration = time.time() - t_fit_start

                # Save checkpoint
                ckpt_file = ckpt_dir / f"{model_tag}.pt"
                torch.save({
                    "memory_bank": mb,
                    "resolution": (w_img, h_img),
                    "variant": var,
                    "seed": s,
                    "grid_shape": grid_shape,
                    "capacity": 5000,
                }, ckpt_file)

                # Calibrate threshold on normal validation images (95th percentile)
                val_scores, _ = compute_scores_and_maps(val_patches, mb, grid_shape, (w_img, h_img), device=device)
                threshold = float(np.percentile(val_scores.numpy(), 95.0))

                # Evaluate across test conditions
                for cond in conditions:
                    t_pts = torch.load(test_cache_files[cond], map_location="cpu", weights_only=True)
                    test_scores, test_maps = compute_scores_and_maps(t_pts, mb, grid_shape, (w_img, h_img), device=device)
                    s_arr = test_scores.numpy()
                    maps_arr = test_maps.numpy()
                    del t_pts, test_scores, test_maps

                    # Image-level metrics
                    img_auc = fast_auc(test_labels, s_arr)
                    tp = int(np.sum((test_labels == 1) & (s_arr > threshold)))
                    fp = int(np.sum((test_labels == 0) & (s_arr > threshold)))
                    tn = int(np.sum((test_labels == 0) & (s_arr <= threshold)))
                    fn = int(np.sum((test_labels == 1) & (s_arr <= threshold)))
                    recall = float(tp / (tp + fn))
                    fpr = float(fp / (fp + tn))

                    # Pixel-level metrics (on unmodified original condition)
                    if cond == "original":
                        px_metrics = fast_pixel_metrics_unified(
                            gt_masks,
                            [maps_arr[i] for i in range(len(gt_masks))],
                            precomputed_regions=precomputed_regions,
                            num_thresholds=200,
                        )
                        px_auc = px_metrics["pixel_auroc"]
                        aupro_05 = px_metrics["aupro_05"]
                        aupro_30 = px_metrics["aupro_30"]

                        # Save anomaly maps for case studies
                        if s == 0:
                            for idx, item in enumerate(test_items):
                                img_id = item["image_id"]
                                if img_id in ["bad_013_shift_3", "bad_012_regular", "good_002_shift_2", "good_002_regular"]:
                                    np.save(maps_dir / f"{res_tag}_{var}_{img_id}.npy", maps_arr[idx])
                    else:
                        px_auc = np.nan
                        aupro_05 = np.nan
                        aupro_30 = np.nan

                    # Record prediction rows
                    for idx, item in enumerate(test_items):
                        all_prediction_rows.append({
                            "resolution": res_tag,
                            "variant": var,
                            "seed": s,
                            "condition": cond,
                            "image_id": item["image_id"],
                            "label": int(item["label"]),
                            "score": float(s_arr[idx]),
                            "prediction": int(s_arr[idx] > threshold),
                            "threshold": threshold,
                        })

                    # Record summary metric row
                    all_metric_rows.append({
                        "resolution": res_tag,
                        "variant": var,
                        "seed": s,
                        "condition": cond,
                        "threshold": threshold,
                        "image_auroc": img_auc,
                        "defect_recall": recall,
                        "fpr": fpr,
                        "pixel_auroc": px_auc,
                        "aupro_05": aupro_05,
                        "aupro_30": aupro_30,
                        "tp": tp,
                        "fp": fp,
                        "tn": tn,
                        "fn": fn,
                        "fit_seconds": fit_duration,
                    })

                    if cond == "original":
                        print(f"[{model_tag}] AUROC: {img_auc:.4f} | Recall: {recall*100:.1f}% | FPR: {fpr*100:.1f}% | Pixel AUC: {px_auc:.4f} | AUPRO@0.05: {aupro_05:.4f}", flush=True)

        # Free candidate pools and resolution cache
        del orig_pool, spat_pool, val_patches
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    # Save summary tables
    df_metrics = pd.DataFrame(all_metric_rows)
    df_metrics.to_csv(output_dir / "ablation_metrics_all.csv", index=False)

    df_preds = pd.DataFrame(all_prediction_rows)
    df_preds.to_csv(output_dir / "ablation_predictions_all.csv", index=False)

    total_time = time.time() - start_time
    print(f"\n=== ABLATION COMPLETE (TOTAL TIME: {total_time:.1f}s) ===", flush=True)

    # Print summary table for original condition
    df_orig = df_metrics[df_metrics["condition"] == "original"]
    summary = df_orig.groupby(["resolution", "variant"]).agg({
        "image_auroc": ["mean", "std"],
        "defect_recall": ["mean", "std"],
        "fpr": ["mean", "std"],
        "pixel_auroc": ["mean", "std"],
        "aupro_05": ["mean", "std"],
        "aupro_30": ["mean", "std"],
    }).round(4)
    print("\n--- SUMMARY FOR ORIGINAL TEST CONDITION ---", flush=True)
    print(summary.to_string(), flush=True)

    # Clean up temp_cache files
    for p in temp_dir.glob("*"):
        try:
            p.unlink()
        except Exception:
            pass


if __name__ == "__main__":
    run_ablation()
