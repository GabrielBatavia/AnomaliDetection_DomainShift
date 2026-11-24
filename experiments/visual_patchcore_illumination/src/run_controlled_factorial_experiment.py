"""Master Factorial Experiment for Aspect-Ratio vs Pixel-Budget Disentanglement.

2x2 Factorial Matrix (Original PatchCore, K=5000, seeds 0, 1, 2):
----------------------------------------------------------------------
Pixel Budget \ Aspect Ratio | Square (1:1 Squashed) | Rectangular (4:1 Preserved)
----------------------------|-----------------------|----------------------------
Low Budget (65,536 px)      | 256x256 (32x32 grid)  | 512x128 (16x64 grid)
High Budget (262,144 px)    | 512x512 (64x64 grid)  | 1024x256 (32x128 grid)
----------------------------------------------------------------------

This script runs the missing configurations (512x128 and 512x512) for Original PatchCore,
then merges them with the existing 256x256 and 1024x256 results to form the complete
2x2 factorial analysis.
"""

from __future__ import annotations

import gc
from pathlib import Path
import sys
import time
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))

import cv2
import numpy as np
import pandas as pd
import torch
from PIL import Image
from torchvision import transforms

from inspect_mvtec_ad2 import MVTecAD2Auditor
from generate_lighting import transform_image
from audit_analysis import fast_auc
from run_aspect_ratio_ablation import (
    IMAGENET_MEAN,
    IMAGENET_STD,
    get_transform,
    ResNetPatchExtractor,
    precompute_regions,
    fast_pixel_metrics_unified,
    exact_gpu_coreset,
    compute_scores_and_maps,
    extract_in_batches_mmap,
)


def run_missing_factorial_configs():
    start_time = time.time()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"=== CONTROLLED FACTORIAL RUN: 512x128 & 512x512 (DEVICE: {device}) ===", flush=True)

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
    new_resolutions = [(512, 128), (512, 512)]
    seeds = [0, 1, 2]
    conditions = ["original", "bright_125", "dark_075", "spatial_gradient"]

    all_metric_rows = []
    all_prediction_rows = []

    for w_img, h_img in new_resolutions:
        res_tag = f"{w_img}x{h_img}"
        pixel_budget = w_img * h_img
        aspect_ratio_type = "4:1_preserved" if (w_img / h_img) == 4.0 else "1:1_squashed"
        print(f"\n==========================================", flush=True)
        print(f"--- PROCESSING RESOLUTION: {res_tag} ({pixel_budget:,} px, {aspect_ratio_type}) ---", flush=True)
        print(f"==========================================", flush=True)

        transform = get_transform((w_img, h_img))

        # 1. Extract Original Candidate Patch Pool
        orig_mmap_path = temp_dir / f"orig_pool_{res_tag}.mmap"
        print(f"[{res_tag}] Extracting Original candidate pool (137 images) to memmap...", flush=True)
        orig_pool, grid_shape = extract_in_batches_mmap(extractor, train_paths, transform, orig_mmap_path, batch_size=8)
        print(f"[{res_tag}] Original candidate pool: {orig_pool.shape} patches (grid: {grid_shape})", flush=True)

        # 2. Extract Validation Patches
        print(f"[{res_tag}] Extracting Validation normal patches (19 images)...", flush=True)
        val_pts_list = []
        for i in range(0, len(val_paths), 8):
            batch = val_paths[i : i + 8]
            tensors = torch.stack([transform(Image.open(p).convert("RGB")) for p in batch]).to(device)
            with torch.no_grad():
                pts, _ = extractor.extract_patches(tensors)
                val_pts_list.append(pts.cpu())
        val_patches = torch.cat(val_pts_list, dim=0)

        # 3. Cache Test Patches per Condition on Disk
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

        # 4. Prepare Ground Truth Masks and Precompute Connected Defect Regions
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

        # 5. Run Original PatchCore across seeds
        var = "original"
        for s in seeds:
            t_fit_start = time.time()
            model_tag = f"{res_tag}_{var}_seed{s}"
            print(f"\n--- Running: {model_tag} ---", flush=True)

            # Coreset selection (K=5000)
            mb = exact_gpu_coreset(orig_pool, target_capacity=5000, seed=s, device=device)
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

                # Pixel-level metrics on original condition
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

                    if s == 0:
                        for idx, item in enumerate(test_items):
                            img_id = item["image_id"]
                            if img_id in ["bad_013_shift_3", "bad_012_regular", "good_002_shift_2", "good_002_regular"]:
                                np.save(maps_dir / f"{res_tag}_{var}_{img_id}.npy", maps_arr[idx])
                else:
                    px_auc = np.nan
                    aupro_05 = np.nan
                    aupro_30 = np.nan

                # Record prediction row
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

                # Record metric row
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

        # Free candidate pool and resolution cache
        del orig_pool, val_patches
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    # Save new metrics and append to existing ones
    df_new_m = pd.DataFrame(all_metric_rows)
    df_new_p = pd.DataFrame(all_prediction_rows)

    existing_m = output_dir / "ablation_metrics_all.csv"
    existing_p = output_dir / "ablation_predictions_all.csv"

    if existing_m.exists():
        df_old_m = pd.read_csv(existing_m)
        # Drop any previous rows of the new resolutions if rerun
        df_old_m = df_old_m[~df_old_m["resolution"].isin(["512x128", "512x512"])]
        df_combined_m = pd.concat([df_old_m, df_new_m], ignore_index=True)
    else:
        df_combined_m = df_new_m

    if existing_p.exists():
        df_old_p = pd.read_csv(existing_p)
        df_old_p = df_old_p[~df_old_p["resolution"].isin(["512x128", "512x512"])]
        df_combined_p = pd.concat([df_old_p, df_new_p], ignore_index=True)
    else:
        df_combined_p = df_new_p

    df_combined_m.to_csv(output_dir / "factorial_metrics_all.csv", index=False)
    df_combined_p.to_csv(output_dir / "factorial_predictions_all.csv", index=False)

    print(f"\n=== FACTORIAL RUN COMPLETE (TOTAL TIME: {time.time() - start_time:.1f}s) ===", flush=True)

    # Clean up temp_cache files
    for p in temp_dir.glob("*"):
        try:
            p.unlink()
        except Exception:
            pass


if __name__ == "__main__":
    run_missing_factorial_configs()
