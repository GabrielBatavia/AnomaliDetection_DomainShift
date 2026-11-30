import os
import sys
import json
import time
import yaml
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader
from scipy.ndimage import gaussian_filter
import matplotlib.pyplot as plt

BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
sys.path.insert(0, str(BASE_DIR))

from src.dataset.dataset import CastingDataset
from src.models.patchcore import PatchCore
from src.evaluation.metrics import compute_evaluation_metrics
from src.utils.provenance import build_checkpoint_provenance, verify_checkpoint_provenance, compute_file_sha256, compute_dict_sha256

EXP001_DIR = BASE_DIR / "experiments" / "001_patchcore_baseline"
REPRO_DIR = BASE_DIR / "experiments" / "002_baseline_reproduction"
HEATMAP_DIR = BASE_DIR / "outputs" / "audit002" / "corrected_heatmaps"

REPRO_DIR.mkdir(parents=True, exist_ok=True)
HEATMAP_DIR.mkdir(parents=True, exist_ok=True)


def extract_raw_and_smoothed_maps(model: PatchCore, x: torch.Tensor):
    """Return image_scores [B], raw_patch_grids [B, 32, 32], smoothed_maps [B, 256, 256]."""
    model.eval()
    with torch.no_grad():
        x = x.to(model.device)
        patches, (H_grid, W_grid) = model.extract_patch_features(x)
        B, P, C = patches.shape
        patches_flat = patches.reshape(B * P, C)
        min_dists = []
        chunk_size = 1024
        for i in range(0, patches_flat.shape[0], chunk_size):
            chunk = patches_flat[i : i + chunk_size]
            chunk_dists = torch.cdist(chunk, model.memory_bank)
            min_chunk, _ = torch.min(chunk_dists, dim=1)
            min_dists.append(min_chunk)
        all_min_dists = torch.cat(min_dists, dim=0)
        patch_scores = all_min_dists.reshape(B, H_grid, W_grid)
        image_scores, _ = torch.max(patch_scores.reshape(B, -1), dim=1)
        heatmaps_tensor = F.interpolate(
            patch_scores.unsqueeze(1),
            size=(x.shape[-2], x.shape[-1]),
            mode="bilinear",
            align_corners=False
        ).squeeze(1)
        heatmaps_np = heatmaps_tensor.cpu().numpy()
        smoothed = np.stack([gaussian_filter(heatmaps_np[b], sigma=4.0) for b in range(B)], axis=0)
    return image_scores.cpu().numpy(), patch_scores.cpu().numpy(), smoothed


def run_repro_a_and_heatmaps(device):
    print("=== REPRODUCTION A: EXP001 CHECKPOINT INFERENCE VERIFICATION ===")
    repro_a_dir = REPRO_DIR / "reproduction_a"
    repro_a_dir.mkdir(parents=True, exist_ok=True)

    splits_dir = BASE_DIR / "data" / "splits"
    ds_val = CastingDataset(str(splits_dir / "validation.csv"), base_dir=str(BASE_DIR), image_size=256)
    ds_test = CastingDataset(str(splits_dir / "test.csv"), base_dir=str(BASE_DIR), image_size=256)
    loader_val = DataLoader(ds_val, batch_size=16, shuffle=False, num_workers=0)
    loader_test = DataLoader(ds_test, batch_size=16, shuffle=False, num_workers=0)

    model = PatchCore(backbone_name="wide_resnet50_2", device=device)
    model.load_checkpoint(str(EXP001_DIR / "checkpoints" / "patchcore_model.pt"))

    # Validation pass (also collecting raw & smoothed maps to freeze shared heatmap scale)
    val_scores, val_ids = [], []
    val_smoothed_maps = []
    val_patch_grids = []
    for batch in loader_val:
        sc, pgrid, smap = extract_raw_and_smoothed_maps(model, batch["image"])
        val_scores.extend(sc.tolist())
        val_ids.extend(batch["image_id"])
        val_patch_grids.append(pgrid)
        val_smoothed_maps.append(smap)

    val_scores_np = np.array(val_scores, dtype=float)
    val_smoothed_all = np.concatenate(val_smoothed_maps, axis=0) # [80, 256, 256]
    val_pgrid_all = np.concatenate(val_patch_grids, axis=0)      # [80, 32, 32]
    tau_a = float(np.percentile(val_scores_np, 95.0))

    # Freeze shared heatmap color scale strictly from normal validation maps BEFORE touching test maps
    val_map_min = float(np.min(val_smoothed_all))
    val_map_p01 = float(np.percentile(val_smoothed_all, 1.0))
    val_map_p50 = float(np.percentile(val_smoothed_all, 50.0))
    val_map_p95 = float(np.percentile(val_smoothed_all, 95.0))
    val_map_p99 = float(np.percentile(val_smoothed_all, 99.0))
    val_map_max = float(np.max(val_smoothed_all))

    # Predefined reference scale: vmin = P1 of normal validation smoothed maps, vmax = 1.6 * tau_a (covers normal -> strong anomaly cleanly)
    frozen_vmin = round(val_map_p01, 2)
    frozen_vmax = round(1.6 * tau_a, 2)
    scale_config = {
        "scale_derivation": "Frozen strictly from 80 normal validation smoothed maps BEFORE test evaluation",
        "validation_smoothed_map_stats": {
            "min": val_map_min,
            "p01": val_map_p01,
            "median": val_map_p50,
            "p95": val_map_p95,
            "p99": val_map_p99,
            "max": val_map_max,
        },
        "validation_raw_patch_stats": {
            "min": float(np.min(val_pgrid_all)),
            "median": float(np.median(val_pgrid_all)),
            "p99": float(np.percentile(val_pgrid_all, 99.0)),
            "max": float(np.max(val_pgrid_all)),
        },
        "frozen_vmin": frozen_vmin,
        "frozen_vmax": frozen_vmax,
        "vmax_rule": "round(1.6 * tau_validation_95th, 2)",
        "tau_validation_95th": tau_a,
        "colormap": "jet"
    }
    with open(BASE_DIR / "outputs" / "audit002" / "heatmap_scale_config.json", "w", encoding="utf-8") as f:
        json.dump(scale_config, f, indent=2)

    # Test pass
    test_scores, test_labels, test_ids, test_relpaths, test_filenames = [], [], [], [], []
    test_pgrids, test_smaps = [], []
    for batch in loader_test:
        sc, pgrid, smap = extract_raw_and_smoothed_maps(model, batch["image"])
        test_scores.extend(sc.tolist())
        test_labels.extend(batch["label"].numpy().tolist())
        test_ids.extend(batch["image_id"])
        test_relpaths.extend(batch["relative_path"])
        test_filenames.extend(batch["original_filename"])
        test_pgrids.append(pgrid)
        test_smaps.append(smap)

    test_scores_np = np.array(test_scores, dtype=float)
    test_labels_np = np.array(test_labels, dtype=int)
    test_pgrid_all = np.concatenate(test_pgrids, axis=0)
    test_smap_all = np.concatenate(test_smaps, axis=0)

    metrics_a = compute_evaluation_metrics(test_labels_np, test_scores_np, tau_a)
    metrics_a.pop("curves")

    # Compare against EXP001
    df_val_001 = pd.read_csv(EXP001_DIR / "validation_scores.csv")
    df_test_001 = pd.read_csv(EXP001_DIR / "predictions.csv")
    with open(EXP001_DIR / "threshold.json", "r") as f:
        thresh_001 = json.load(f)

    val_diff = np.abs(val_scores_np - df_val_001["anomaly_score"].to_numpy(dtype=float))
    test_diff = np.abs(test_scores_np - df_test_001["anomaly_score"].to_numpy(dtype=float))
    preds_a = (test_scores_np >= tau_a).astype(int)
    pred_flips = int(np.sum(preds_a != df_test_001["predicted_label"].to_numpy(dtype=int)))

    df_comp = pd.DataFrame({
        "image_id": test_ids,
        "numeric_label": test_labels_np,
        "exp001_score": df_test_001["anomaly_score"],
        "reproA_score": np.round(test_scores_np, 6),
        "abs_score_diff": np.round(test_diff, 8),
        "exp001_pred": df_test_001["predicted_label"],
        "reproA_pred": preds_a
    })
    df_comp.to_csv(repro_a_dir / "reproA_score_comparison.csv", index=False)

    repro_a_summary = {
        "reproduction_type": "Checkpoint Inference Verification (EXP001 checkpoint)",
        "val_max_abs_diff_vs_5dp_csv": float(np.max(val_diff)),
        "val_mean_abs_diff_vs_5dp_csv": float(np.mean(val_diff)),
        "test_max_abs_diff_vs_5dp_csv": float(np.max(test_diff)),
        "test_mean_abs_diff_vs_5dp_csv": float(np.mean(test_diff)),
        "exp001_threshold": float(thresh_001["threshold_value"]),
        "reproA_threshold": round(tau_a, 6),
        "threshold_abs_diff": round(abs(tau_a - float(thresh_001["threshold_value"])), 8),
        "prediction_flips_vs_exp001": pred_flips,
        "metrics": metrics_a
    }
    with open(repro_a_dir / "reproA_summary.json", "w", encoding="utf-8") as f:
        json.dump(repro_a_summary, f, indent=2)
    print("   Reproduction A max test diff:", repro_a_summary["test_max_abs_diff_vs_5dp_csv"], "| Pred flips:", pred_flips)

    # Render corrected fixed-scale heatmaps (Section 12)
    print("=== RENDERING CORRECTED SHARED-SCALE HEATMAPS ===")
    df_comp["outcome"] = np.where(
        (df_comp["numeric_label"] == 1) & (df_comp["reproA_pred"] == 1), "TP",
        np.where((df_comp["numeric_label"] == 0) & (df_comp["reproA_pred"] == 0), "TN",
        np.where((df_comp["numeric_label"] == 0) & (df_comp["reproA_pred"] == 1), "FP", "FN"))
    )
    df_comp["idx"] = np.arange(len(df_comp))
    df_comp["dist_to_tau"] = np.abs(df_comp["reproA_score"] - tau_a)

    sel_rows = []
    # Representative TPs (4)
    tps = df_comp[df_comp["outcome"] == "TP"]
    sel_rows.append(("TP_rep", tps.sort_values("reproA_score", ascending=False).head(2)))
    sel_rows.append(("TP_rep", tps.sample(n=2, random_state=42)))
    # Representative TNs (4)
    tns = df_comp[df_comp["outcome"] == "TN"]
    sel_rows.append(("TN_rep", tns.sort_values("reproA_score", ascending=True).head(2)))
    sel_rows.append(("TN_rep", tns.sample(n=2, random_state=42)))
    # ALL 10 FPs
    fps = df_comp[df_comp["outcome"] == "FP"].sort_values("reproA_score", ascending=False)
    sel_rows.append(("FP_all", fps))
    # ALL 6 FNs
    fns = df_comp[df_comp["outcome"] == "FN"].sort_values("reproA_score", ascending=True)
    sel_rows.append(("FN_all", fns))
    # 4 Near-threshold samples (2 normal, 2 defective closest to tau)
    near_n = df_comp[df_comp["numeric_label"] == 0].sort_values("dist_to_tau").head(2)
    near_d = df_comp[df_comp["numeric_label"] == 1].sort_values("dist_to_tau").head(2)
    sel_rows.append(("Near_Thresh", near_n))
    sel_rows.append(("Near_Thresh", near_d))

    cmap = plt.get_cmap("jet")
    rendered_manifest = []
    for tag, sub in sel_rows:
        sub_dir = HEATMAP_DIR / tag
        sub_dir.mkdir(parents=True, exist_ok=True)
        for _, r in sub.iterrows():
            i = int(r["idx"])
            img_id = r["image_id"]
            pgrid = test_pgrid_all[i]
            smap = test_smap_all[i]
            sc = float(r["reproA_score"])
            gt = "Defective" if r["numeric_label"] == 1 else "Normal"
            pr = "Defective" if r["reproA_pred"] == 1 else "Normal"
            outcome = r["outcome"]

            orig_pil = Image.open(BASE_DIR / test_relpaths[i]).convert("RGB")
            res_pil = orig_pil.resize((256, 256), Image.Resampling.BILINEAR)
            res_np = np.asarray(res_pil, dtype=np.float32) / 255.0

            # Shared fixed clipping & color normalization for overlay
            smap_norm = np.clip((smap - frozen_vmin) / (frozen_vmax - frozen_vmin), 0.0, 1.0)
            smap_col = cmap(smap_norm)[:, :, :3]
            overlay = np.clip(0.55 * res_np + 0.45 * smap_col, 0.0, 1.0)

            n_clipped_high = int(np.sum(smap > frozen_vmax))
            n_clipped_low = int(np.sum(smap < frozen_vmin))

            fig, axes = plt.subplots(1, 5, figsize=(21, 4.2))
            axes[0].imshow(orig_pil)
            axes[0].set_title(f"1. Original (512x512)\n{test_filenames[i]}", fontsize=8.5)
            axes[0].axis("off")

            axes[1].imshow(res_pil)
            axes[1].set_title(f"2. Model Input (256x256)\nGT: {gt}", fontsize=8.5)
            axes[1].axis("off")

            im_raw = axes[2].imshow(pgrid, cmap="jet", vmin=frozen_vmin, vmax=frozen_vmax)
            axes[2].set_title(f"3. Raw Patch Grid (32x32)\nMax={pgrid.max():.3f}, Min={pgrid.min():.3f}", fontsize=8.5)
            axes[2].axis("off")
            fig.colorbar(im_raw, ax=axes[2], fraction=0.046, pad=0.04)

            im_sm = axes[3].imshow(smap, cmap="jet", vmin=frozen_vmin, vmax=frozen_vmax)
            axes[3].set_title(f"4. Smoothed Map (Fixed Scale)\nScore={sc:.4f} (tau={tau_a:.4f})\nClipped>{frozen_vmax}: {n_clipped_high}px", fontsize=8.5)
            axes[3].axis("off")
            fig.colorbar(im_sm, ax=axes[3], fraction=0.046, pad=0.04)

            axes[4].imshow(overlay)
            col_st = "green" if gt == pr else "red"
            axes[4].set_title(f"5. Fixed-Scale Overlay\nOutcome: {outcome} (Pred: {pr})", fontsize=8.5, color=col_st, fontweight="bold")
            axes[4].axis("off")

            plt.tight_layout()
            fname = f"{outcome}_{img_id}.png"
            plt.savefig(sub_dir / fname, dpi=160, bbox_inches="tight")
            plt.close()

            rendered_manifest.append({
                "group": tag,
                "outcome": outcome,
                "image_id": img_id,
                "filename": test_filenames[i],
                "score": round(sc, 5),
                "raw_patch_min": round(float(pgrid.min()), 4),
                "raw_patch_max": round(float(pgrid.max()), 4),
                "smoothed_max": round(float(smap.max()), 4),
                "clipped_high_pixels": n_clipped_high,
                "clipped_low_pixels": n_clipped_low,
                "panel_path": f"outputs/audit002/corrected_heatmaps/{tag}/{fname}"
            })

    pd.DataFrame(rendered_manifest).to_csv(HEATMAP_DIR / "corrected_heatmap_manifest.csv", index=False)
    print(f"   Rendered {len(rendered_manifest)} corrected shared-scale panels.")
    return repro_a_summary, scale_config


def run_repro_b(device):
    print("\n=== REPRODUCTION B: FRESH MEMORY BANK CONSTRUCTION ===")
    repro_b_dir = REPRO_DIR / "reproduction_b"
    repro_b_ckpt_dir = repro_b_dir / "checkpoints"
    repro_b_dir.mkdir(parents=True, exist_ok=True)
    repro_b_ckpt_dir.mkdir(parents=True, exist_ok=True)

    splits_dir = BASE_DIR / "data" / "splits"
    train_csv = splits_dir / "train.csv"
    val_csv = splits_dir / "validation.csv"
    test_csv = splits_dir / "test.csv"
    manifest_csv = BASE_DIR / "data" / "manifests" / "dataset_manifest.csv"

    ds_train = CastingDataset(str(train_csv), base_dir=str(BASE_DIR), image_size=256)
    ds_val = CastingDataset(str(val_csv), base_dir=str(BASE_DIR), image_size=256)
    ds_test = CastingDataset(str(test_csv), base_dir=str(BASE_DIR), image_size=256)

    loader_train = DataLoader(ds_train, batch_size=16, shuffle=False, num_workers=0)
    loader_val = DataLoader(ds_val, batch_size=16, shuffle=False, num_workers=0)
    loader_test = DataLoader(ds_test, batch_size=16, shuffle=False, num_workers=0)

    model_cfg = {
        "name": "PatchCore",
        "backbone": "wide_resnet50_2",
        "weights": "Wide_ResNet50_2_Weights.IMAGENET1K_V1",
        "layers": ["layer2", "layer3"],
        "input_resolution": [256, 256],
        "coreset_target_capacity": 5000,
        "dimension_reduction": 128,
        "random_seed": 42
    }

    t0 = time.time()
    model = PatchCore(
        backbone_name=model_cfg["backbone"],
        layers=tuple(model_cfg["layers"]),
        input_size=256,
        coreset_ratio=0.1,
        target_capacity=5000,
        dimension_reduction=128,
        device=device,
        random_seed=42
    )
    model.fit_memory_bank(loader_train)
    fit_sec = time.time() - t0

    # Build provenance & save hardened checkpoint
    prov = build_checkpoint_provenance(
        base_dir=BASE_DIR,
        train_split_path=train_csv,
        manifest_path=manifest_csv,
        model_config=model_cfg,
        memory_bank=model.memory_bank,
        raw_patch_count=350 * 32 * 32
    )
    ckpt_b_path = repro_b_ckpt_dir / "patchcore_reproB_provenance.pt"
    ckpt_payload = {
        "backbone_name": model.backbone_name,
        "layers": model.layers,
        "input_size": model.input_size,
        "coreset_ratio": model.coreset_ratio,
        "target_capacity": model.target_capacity,
        "dimension_reduction": model.dimension_reduction,
        "random_seed": model.random_seed,
        "feature_dim": model.feature_dim,
        "patch_spatial_shape": model.patch_spatial_shape,
        "memory_bank": model.memory_bank.cpu(),
        "provenance": prov
    }
    torch.save(ckpt_payload, ckpt_b_path)

    # Verify provenance guard on load
    loaded_ckpt = torch.load(ckpt_b_path, map_location="cpu", weights_only=False)
    verif_res = verify_checkpoint_provenance(
        checkpoint=loaded_ckpt,
        expected_train_split_sha256=compute_file_sha256(train_csv),
        expected_config_sha256=compute_dict_sha256(model_cfg),
        expected_backbone="wide_resnet50_2",
        expected_input_res=[256, 256],
        expected_layers=["layer2", "layer3"]
    )

    # Compare fresh memory bank vs EXP001 memory bank
    exp001_ckpt = torch.load(EXP001_DIR / "checkpoints" / "patchcore_model.pt", map_location="cpu", weights_only=False)
    mb_001 = exp001_ckpt["memory_bank"]
    mb_b = model.memory_bank.cpu()
    mb_exact_equal = bool(torch.equal(mb_001, mb_b))
    mb_max_abs_diff = float(torch.max(torch.abs(mb_001 - mb_b)).item())

    # Score validation & calibrate threshold
    val_scores = []
    val_ids = []
    for batch in loader_val:
        sc, _, _ = extract_raw_and_smoothed_maps(model, batch["image"])
        val_scores.extend(sc.tolist())
        val_ids.extend(batch["image_id"])
    val_scores_np = np.array(val_scores, dtype=float)
    tau_b = float(np.percentile(val_scores_np, 95.0))

    # Score test set
    test_scores, test_labels, test_ids = [], [], []
    for batch in loader_test:
        sc, _, _ = extract_raw_and_smoothed_maps(model, batch["image"])
        test_scores.extend(sc.tolist())
        test_labels.extend(batch["label"].numpy().tolist())
        test_ids.extend(batch["image_id"])
    test_scores_np = np.array(test_scores, dtype=float)
    test_labels_np = np.array(test_labels, dtype=int)
    preds_b = (test_scores_np >= tau_b).astype(int)

    metrics_b = compute_evaluation_metrics(test_labels_np, test_scores_np, tau_b)
    metrics_b.pop("curves")

    df_test_001 = pd.read_csv(EXP001_DIR / "predictions.csv")
    score_diff_b = np.abs(test_scores_np - df_test_001["anomaly_score"].to_numpy(dtype=float))
    pred_flips_b = int(np.sum(preds_b != df_test_001["predicted_label"].to_numpy(dtype=int)))

    pd.DataFrame({
        "image_id": test_ids,
        "numeric_label": test_labels_np,
        "exp001_score": df_test_001["anomaly_score"],
        "reproB_score": np.round(test_scores_np, 6),
        "abs_diff": np.round(score_diff_b, 8),
        "exp001_pred": df_test_001["predicted_label"],
        "reproB_pred": preds_b
    }).to_csv(repro_b_dir / "reproB_predictions_comparison.csv", index=False)

    repro_b_summary = {
        "reproduction_type": "Fresh Memory Bank Construction from 350 Normal Train Images",
        "fit_duration_sec": round(fit_sec, 2),
        "provenance_verification_on_reload": verif_res,
        "memory_bank_exact_bitwise_match_with_exp001": mb_exact_equal,
        "memory_bank_max_abs_diff_vs_exp001": mb_max_abs_diff,
        "threshold_reproB": round(tau_b, 6),
        "test_score_max_abs_diff_vs_exp001": float(np.max(score_diff_b)),
        "test_score_mean_abs_diff_vs_exp001": float(np.mean(score_diff_b)),
        "prediction_flips_vs_exp001": pred_flips_b,
        "metrics": metrics_b
    }
    with open(repro_b_dir / "reproB_summary.json", "w", encoding="utf-8") as f:
        json.dump(repro_b_summary, f, indent=2)
    print("   Reproduction B bitwise memory bank match:", mb_exact_equal, "| Max MB diff:", mb_max_abs_diff, "| Pred flips:", pred_flips_b)
    return repro_b_summary


if __name__ == "__main__":
    dev = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    run_repro_a_and_heatmaps(dev)
    run_repro_b(dev)
    print("=== PART 3 COMPLETE ===")
