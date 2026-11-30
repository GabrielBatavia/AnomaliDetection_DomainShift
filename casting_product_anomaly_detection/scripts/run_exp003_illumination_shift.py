import os
import sys
import json
import time
import yaml
import hashlib
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from PIL import Image
import cv2
import torch
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from scipy import stats
from scipy.ndimage import gaussian_filter
from sklearn.metrics import (
    roc_auc_score, average_precision_score, accuracy_score,
    balanced_accuracy_score, precision_score, recall_score,
    f1_score, confusion_matrix
)
import matplotlib.pyplot as plt

BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
sys.path.insert(0, str(BASE_DIR))

from src.models.patchcore import PatchCore
from src.utils.provenance import compute_file_sha256

EXP001_DIR = BASE_DIR / "experiments" / "001_patchcore_baseline"
AUDIT002_DIR = BASE_DIR / "outputs" / "audit002"
EXP003_DIR = BASE_DIR / "experiments" / "004_illumination_shift_stress_test"
FIG_DIR = EXP003_DIR / "figures"
PANEL_DIR = EXP003_DIR / "visual_panels"
RAW_MAP_DIR = EXP003_DIR / "raw_anomaly_maps"

for d in [EXP003_DIR, FIG_DIR, PANEL_DIR, RAW_MAP_DIR]:
    d.mkdir(parents=True, exist_ok=True)


def apply_illumination_shift(img_f32: np.ndarray, family: str, param: float):
    """Apply predefined shift on [0, 1] float32 image [H, W, 3] in memory."""
    if family == "reference" or abs(param - 1.0) < 1e-9:
        raw = img_f32.copy()
    elif family == "brightness":
        raw = param * img_f32
    elif family == "gamma":
        # Convention: gamma < 1 brightens, gamma > 1 darkens
        raw = np.power(np.clip(img_f32, 0.0, 1.0), param)
    elif family == "contrast":
        mu = float(np.mean(img_f32))
        raw = mu + param * (img_f32 - mu)
    else:
        raise ValueError(f"Unsupported family: {family}")

    frac_clip_low = float(np.mean(raw < 0.0))
    frac_clip_high = float(np.mean(raw > 1.0))
    shifted = np.clip(raw, 0.0, 1.0).astype(np.float32)
    frac_at_zero = float(np.mean(shifted <= 0.0))
    frac_at_one = float(np.mean(shifted >= 1.0))
    return shifted, frac_clip_low, frac_clip_high, frac_at_zero, frac_at_one


def ssim_cv2_01(i1: np.ndarray, i2: np.ndarray) -> float:
    """Fast SSIM on [0, 1] float32 2D arrays."""
    C1 = 0.01 ** 2
    C2 = 0.03 ** 2
    mu1 = cv2.GaussianBlur(i1, (11, 11), 1.5)
    mu2 = cv2.GaussianBlur(i2, (11, 11), 1.5)
    mu1_sq, mu2_sq, mu1_mu2 = mu1 * mu1, mu2 * mu2, mu1 * mu2
    s1_sq = cv2.GaussianBlur(i1 * i1, (11, 11), 1.5) - mu1_sq
    s2_sq = cv2.GaussianBlur(i2 * i2, (11, 11), 1.5) - mu2_sq
    s12 = cv2.GaussianBlur(i1 * i2, (11, 11), 1.5) - mu1_mu2
    num = (2.0 * mu1_mu2 + C1) * (2.0 * s12 + C2)
    den = (mu1_sq + mu2_sq + C1) * (s1_sq + s2_sq + C2)
    return float(np.mean(num / den))


class ShiftedTestDataset(Dataset):
    def __init__(self, orig_imgs_f32: list, df_test: pd.DataFrame, family: str, param: float):
        self.orig_imgs_f32 = orig_imgs_f32
        self.df = df_test
        self.family = family
        self.param = param
        self.tf = transforms.Compose([
            transforms.Resize((256, 256), interpolation=transforms.InterpolationMode.BILINEAR),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])

    def __len__(self):
        return len(self.orig_imgs_f32)

    def __getitem__(self, idx):
        orig_f32 = self.orig_imgs_f32[idx]
        shifted, cl, ch, f0, f1 = apply_illumination_shift(orig_f32, self.family, self.param)

        # Quality diagnostics on 256x256 luminance for speed & exact input representation
        orig_256 = cv2.resize(orig_f32[:, :, 0], (256, 256), interpolation=cv2.INTER_LINEAR)
        sh_256 = cv2.resize(shifted[:, :, 0], (256, 256), interpolation=cv2.INTER_LINEAR)
        ssim_val = 1.0 if (self.family == "reference" or abs(self.param - 1.0) < 1e-9) else ssim_cv2_01(orig_256, sh_256)
        mae_val = float(np.mean(np.abs(orig_256 - sh_256)))

        # Exact EXP001 PIL preprocessing pipeline
        uint8_img = np.round(shifted * 255.0).astype(np.uint8)
        pil_img = Image.fromarray(uint8_img, mode="RGB")
        tensor_img = self.tf(pil_img)

        return {
            "image": tensor_img,
            "orig_mean": float(np.mean(orig_f32)),
            "orig_std": float(np.std(orig_f32)),
            "sh_mean": float(np.mean(shifted)),
            "sh_std": float(np.std(shifted)),
            "clip_low": cl,
            "clip_high": ch,
            "frac_zero": f0,
            "frac_one": f1,
            "ssim_vs_orig": ssim_val,
            "mae_vs_orig": mae_val
        }


def score_batch_fast(model: PatchCore, x: torch.Tensor):
    """Return image_scores [B] and raw_patch_grids [B, 32, 32] without slow CPU gaussian filter."""
    model.eval()
    with torch.no_grad():
        x = x.to(model.device)
        patches, (H_grid, W_grid) = model.extract_patch_features(x)
        B, P, C = patches.shape
        patches_flat = patches.reshape(B * P, C)
        min_dists = []
        chunk_size = 2048
        for i in range(0, patches_flat.shape[0], chunk_size):
            chunk = patches_flat[i : i + chunk_size]
            chunk_dists = torch.cdist(chunk, model.memory_bank)
            min_chunk, _ = torch.min(chunk_dists, dim=1)
            min_dists.append(min_chunk)
        all_min_dists = torch.cat(min_dists, dim=0)
        patch_scores = all_min_dists.reshape(B, H_grid, W_grid)
        image_scores, _ = torch.max(patch_scores.reshape(B, -1), dim=1)
    return image_scores.cpu().numpy(), patch_scores.cpu().numpy()


def smoothed_map_from_grid(patch_grid: np.ndarray) -> np.ndarray:
    t = torch.from_numpy(patch_grid).unsqueeze(0).unsqueeze(0).float()
    up = F.interpolate(t, size=(256, 256), mode="bilinear", align_corners=False).squeeze().numpy()
    return gaussian_filter(up, sigma=4.0)


def exact_mcnemar_p(b: int, c: int) -> float:
    """Exact two-sided binomial McNemar test on discordant pairs (b, c)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    res = stats.binomtest(k, n, 0.5, alternative="two-sided")
    return float(res.pvalue)


def holm_bonferroni(p_values: list) -> list:
    m = len(p_values)
    if m == 0:
        return []
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adjusted = [0.0] * m
    prev_max = 0.0
    for rank, (orig_idx, p) in enumerate(indexed):
        adj = min(1.0, (m - rank) * p)
        adj = max(prev_max, adj)
        prev_max = adj
        adjusted[orig_idx] = float(adj)
    return adjusted


def compute_metrics_dict(y_true: np.ndarray, scores: np.ndarray, tau: float) -> dict:
    pred = (scores >= tau).astype(int)
    auroc = float(roc_auc_score(y_true, scores))
    ap = float(average_precision_score(y_true, scores))
    tn, fp, fn, tp = [int(x) for x in confusion_matrix(y_true, pred, labels=[0, 1]).ravel()]
    acc = float(accuracy_score(y_true, pred))
    bal_acc = float(balanced_accuracy_score(y_true, pred))
    prec = float(precision_score(y_true, pred, zero_division=0))
    rec = float(recall_score(y_true, pred, zero_division=0))
    spec = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0
    f1 = float(f1_score(y_true, pred, zero_division=0))
    fpr = float(fp / (tn + fp)) if (tn + fp) > 0 else 0.0
    fnr = float(fn / (tp + fn)) if (tp + fn) > 0 else 0.0
    return {
        "auroc": auroc, "ap": ap, "accuracy": acc, "balanced_accuracy": bal_acc,
        "precision": prec, "recall": rec, "specificity": spec, "f1": f1,
        "fpr": fpr, "fnr": fnr, "tn": tn, "fp": fp, "fn": fn, "tp": tp
    }


def run_exp003():
    print("=================================================================", flush=True)
    print("EXP003: CONTROLLED ILLUMINATION SHIFT STRESS TEST", flush=True)
    print("=================================================================", flush=True)
    t_start = time.time()

    # 1. Load & freeze reference protocol, checkpoint, threshold, and heatmap scale
    ckpt_path = EXP001_DIR / "checkpoints" / "patchcore_model.pt"
    repro_a_path = BASE_DIR / "experiments" / "002_baseline_reproduction" / "reproduction_a" / "reproA_summary.json"
    repro_b_path = BASE_DIR / "experiments" / "002_baseline_reproduction" / "reproduction_b" / "reproB_summary.json"
    scale_path = AUDIT002_DIR / "heatmap_scale_config.json"

    with open(repro_a_path, "r") as f:
        repro_a = json.load(f)
    with open(repro_b_path, "r") as f:
        repro_b = json.load(f)
    with open(scale_path, "r") as f:
        scale_cfg = json.load(f)

    # Use unrounded threshold from reproA/reproB (identical to 6 decimal places: 2.367706)
    tau_frozen = float(scale_cfg["tau_validation_95th"])
    vmin_frozen = float(scale_cfg["frozen_vmin"])
    vmax_frozen = float(scale_cfg["frozen_vmax"])

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = PatchCore(backbone_name="wide_resnet50_2", device=device)
    model.load_checkpoint(str(ckpt_path))

    # Freeze provenance & config
    checkpoint_prov = {
        "selected_checkpoint": str(ckpt_path),
        "checkpoint_sha256": compute_file_sha256(ckpt_path),
        "selection_rationale": "Verified EXP001 checkpoint independently confirmed via AUDIT002 Reproduction A (0 flips) and Reproduction B (bitwise identical memory bank, max diff 0.0).",
        "memory_bank_sha256_verified": repro_b["provenance_verification_on_reload"]["memory_bank_sha256"],
        "frozen_threshold_tau": tau_frozen,
        "frozen_heatmap_vmin": vmin_frozen,
        "frozen_heatmap_vmax": vmax_frozen,
        "device": str(device),
        "device_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU"
    }
    with open(EXP003_DIR / "checkpoint_provenance.json", "w", encoding="utf-8") as f:
        json.dump(checkpoint_prov, f, indent=2)

    unique_conditions = [
        ("reference", 1.00, "reference_1.00"),
        ("brightness", 0.60, "brightness_0.60"),
        ("brightness", 0.75, "brightness_0.75"),
        ("brightness", 0.90, "brightness_0.90"),
        ("brightness", 1.10, "brightness_1.10"),
        ("brightness", 1.25, "brightness_1.25"),
        ("brightness", 1.40, "brightness_1.40"),
        ("gamma", 0.70, "gamma_0.70"),
        ("gamma", 0.85, "gamma_0.85"),
        ("gamma", 1.15, "gamma_1.15"),
        ("gamma", 1.40, "gamma_1.40"),
        ("contrast", 0.70, "contrast_0.70"),
        ("contrast", 0.85, "contrast_0.85"),
        ("contrast", 1.15, "contrast_1.15"),
        ("contrast", 1.30, "contrast_1.30"),
    ]

    config = {
        "experiment_id": "EXP003_CONTROLLED_ILLUMINATION_SHIFT_STRESS_TEST",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "test_set_status": "Previously inspected historical EXP001 test set (n=870: 89 normal, 781 defective)",
        "frozen_threshold": tau_frozen,
        "frozen_heatmap_scale": [vmin_frozen, vmax_frozen],
        "families": {
            "brightness": {"formula": "clip(alpha * I, 0, 1)", "factors": [0.60, 0.75, 0.90, 1.00, 1.10, 1.25, 1.40]},
            "gamma": {"formula": "I ** gamma (gamma<1 brightens, gamma>1 darkens)", "factors": [0.70, 0.85, 1.00, 1.15, 1.40]},
            "contrast": {"formula": "clip(mu + beta * (I - mu), 0, 1)", "factors": [0.70, 0.85, 1.00, 1.15, 1.30]}
        },
        "bootstrap_resamples": 2000,
        "random_seed": 42
    }
    with open(EXP003_DIR / "config.yaml", "w", encoding="utf-8") as f:
        yaml.dump(config, f, sort_keys=False)
    with open(EXP003_DIR / "protocol_manifest.json", "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

    # 2. Preload all 870 original 512x512 test images into float32 [0, 1] RAM (~2.6 GB? Wait: 870*512*512*3*4 = 2.7 GB; use uint8 or float32? uint8 is only 685 MB, convert to float32 inside __getitem__!)
    df_test = pd.read_csv(BASE_DIR / "data" / "splits" / "test.csv")
    print(f"Preloading {len(df_test)} test images (512x512 RGB uint8 -> float32 in dataloader)...", flush=True)
    orig_imgs_f32 = []
    for _, row in df_test.iterrows():
        with Image.open(BASE_DIR / row["relative_path"]) as im:
            # Keep uint8 in RAM (~685 MB total) or float32? Wait: float32 for 870 * 512 * 512 * 3 = 2.67 GB. Keeping uint8 & dividing by 255.0 on the fly saves 2 GB RAM!
            orig_imgs_f32.append(np.asarray(im.convert("RGB"), dtype=np.uint8))

    class FastShiftedDataset(ShiftedTestDataset):
        def __getitem__(self, idx):
            orig_f32 = self.orig_imgs_f32[idx].astype(np.float32) / 255.0
            shifted, cl, ch, f0, f1 = apply_illumination_shift(orig_f32, self.family, self.param)
            orig_256 = cv2.resize(orig_f32[:, :, 0], (256, 256), interpolation=cv2.INTER_LINEAR)
            sh_256 = cv2.resize(shifted[:, :, 0], (256, 256), interpolation=cv2.INTER_LINEAR)
            ssim_val = 1.0 if (self.family == "reference" or abs(self.param - 1.0) < 1e-9) else ssim_cv2_01(orig_256, sh_256)
            mae_val = float(np.mean(np.abs(orig_256 - sh_256)))
            uint8_img = np.round(shifted * 255.0).astype(np.uint8)
            pil_img = Image.fromarray(uint8_img, mode="RGB")
            tensor_img = self.tf(pil_img)
            return {
                "image": tensor_img,
                "orig_mean": float(np.mean(orig_f32)),
                "orig_std": float(np.std(orig_f32)),
                "sh_mean": float(np.mean(shifted)),
                "sh_std": float(np.std(shifted)),
                "clip_low": cl,
                "clip_high": ch,
                "frac_zero": f0,
                "frac_one": f1,
                "ssim_vs_orig": ssim_val,
                "mae_vs_orig": mae_val
            }

    y_true = df_test["numeric_label"].to_numpy(dtype=int)
    image_ids = df_test["image_id"].tolist()

    # 3. Evaluate all 15 unique conditions
    t_manifest_rows = []
    pred_rows = []
    quality_rows = []
    cond_scores_dict = {}
    cond_pgrids_dict = {} # Keep only for selected representative images or reference + extremes if needed

    # Select 8 representative images for raw_anomaly_maps & visual_panels:
    # 2 random normal, 2 random defective (seed=42), plus we'll add extreme-change / flip cases after scoring!
    rng = np.random.default_rng(42)
    norm_indices = np.where(y_true == 0)[0]
    def_indices = np.where(y_true == 1)[0]
    rand_norm_idx = rng.choice(norm_indices, size=2, replace=False).tolist()
    rand_def_idx = rng.choice(def_indices, size=2, replace=False).tolist()

    for cond_idx, (fam, par, cond_id) in enumerate(unique_conditions):
        t_c0 = time.time()
        ds_c = FastShiftedDataset(orig_imgs_f32, df_test, fam, par)
        loader_c = DataLoader(ds_c, batch_size=32, shuffle=False, num_workers=0)

        scores_list, orig_m, orig_s, sh_m, sh_s, cl_l, ch_l, f0_l, f1_l, ssim_l, mae_l = ([] for _ in range(11))
        for batch in loader_c:
            sc, _ = score_batch_fast(model, batch["image"])
            scores_list.extend(sc.tolist())
            orig_m.extend(batch["orig_mean"].numpy().tolist())
            orig_s.extend(batch["orig_std"].numpy().tolist())
            sh_m.extend(batch["sh_mean"].numpy().tolist())
            sh_s.extend(batch["sh_std"].numpy().tolist())
            cl_l.extend(batch["clip_low"].numpy().tolist())
            ch_l.extend(batch["clip_high"].numpy().tolist())
            f0_l.extend(batch["frac_zero"].numpy().tolist())
            f1_l.extend(batch["frac_one"].numpy().tolist())
            ssim_l.extend(batch["ssim_vs_orig"].numpy().tolist())
            mae_l.extend(batch["mae_vs_orig"].numpy().tolist())

        dur_c = time.time() - t_c0
        scores_np = np.array(scores_list, dtype=float)
        cond_scores_dict[cond_id] = scores_np

        t_manifest_rows.append({
            "condition_id": cond_id,
            "family": fam,
            "param": par,
            "num_images": len(scores_np),
            "duration_sec": round(dur_c, 2),
            "ms_per_image": round(dur_c * 1000.0 / len(scores_np), 2)
        })

        # Quality stats per class & overall
        for cls_lbl, mask in [("all", np.ones(len(y_true), dtype=bool)), ("normal", y_true == 0), ("defective", y_true == 1)]:
            quality_rows.append({
                "condition_id": cond_id, "family": fam, "param": par, "class_subset": cls_lbl, "n": int(np.sum(mask)),
                "orig_mean_01": round(float(np.mean(np.array(orig_m)[mask])), 5),
                "sh_mean_01": round(float(np.mean(np.array(sh_m)[mask])), 5),
                "orig_std_01": round(float(np.mean(np.array(orig_s)[mask])), 5),
                "sh_std_01": round(float(np.mean(np.array(sh_s)[mask])), 5),
                "mean_clipped_low": round(float(np.mean(np.array(cl_l)[mask])), 6),
                "mean_clipped_high": round(float(np.mean(np.array(ch_l)[mask])), 6),
                "max_clipped_high": round(float(np.max(np.array(ch_l)[mask])), 6),
                "mean_frac_zero": round(float(np.mean(np.array(f0_l)[mask])), 6),
                "mean_frac_one": round(float(np.mean(np.array(f1_l)[mask])), 6),
                "mean_ssim_vs_orig": round(float(np.mean(np.array(ssim_l)[mask])), 5),
                "mean_mae_vs_orig": round(float(np.mean(np.array(mae_l)[mask])), 5)
            })

        ref_scores = cond_scores_dict["reference_1.00"]
        ref_preds = (ref_scores >= tau_frozen).astype(int)
        cur_preds = (scores_np >= tau_frozen).astype(int)

        for idx_i in range(len(scores_np)):
            d_signed = float(scores_np[idx_i] - ref_scores[idx_i])
            d_abs = abs(d_signed)
            d_rel = d_signed / ref_scores[idx_i] if ref_scores[idx_i] != 0 else 0.0
            pred_rows.append({
                "condition_id": cond_id,
                "family": fam,
                "param": par,
                "image_id": image_ids[idx_i],
                "numeric_label": int(y_true[idx_i]),
                "original_score": round(float(ref_scores[idx_i]), 6),
                "shifted_score": round(float(scores_np[idx_i]), 6),
                "signed_score_change": round(d_signed, 6),
                "abs_score_change": round(d_abs, 6),
                "rel_score_change": round(d_rel, 6),
                "fixed_threshold": round(tau_frozen, 6),
                "original_pred": int(ref_preds[idx_i]),
                "shifted_pred": int(cur_preds[idx_i]),
                "prediction_flipped": bool(ref_preds[idx_i] != cur_preds[idx_i]),
                "sh_mean_01": round(sh_m[idx_i], 5),
                "sh_std_01": round(sh_s[idx_i], 5),
                "clip_low": round(cl_l[idx_i], 6),
                "clip_high": round(ch_l[idx_i], 6),
                "ssim_vs_orig": round(ssim_l[idx_i], 5)
            })

        m_cur = compute_metrics_dict(y_true, scores_np, tau_frozen)
        print(f"[{cond_idx+1:02d}/15] {cond_id:18s} | AUROC={m_cur['auroc']:.5f} | FPR={m_cur['fpr']:.4f} | FNR={m_cur['fnr']:.4f} | BalAcc={m_cur['balanced_accuracy']:.4f} | {dur_c:.1f}s", flush=True)

    pd.DataFrame(t_manifest_rows).to_csv(EXP003_DIR / "transformation_manifest.csv", index=False)
    pd.DataFrame(quality_rows).to_csv(EXP003_DIR / "image_quality_statistics.csv", index=False)
    df_preds = pd.DataFrame(pred_rows)
    df_preds.to_csv(EXP003_DIR / "per_image_predictions.csv", index=False)

    # 4. Paired score changes summary + Condition metrics + Metric diffs + Transitions + Bootstrap CIs + Paired Statistical Tests
    # Map all 3 families including 1.00 reference row cleanly
    family_conditions = [
        ("brightness", 0.60, "brightness_0.60"), ("brightness", 0.75, "brightness_0.75"),
        ("brightness", 0.90, "brightness_0.90"), ("brightness", 1.00, "reference_1.00"),
        ("brightness", 1.10, "brightness_1.10"), ("brightness", 1.25, "brightness_1.25"),
        ("brightness", 1.40, "brightness_1.40"),
        ("gamma", 0.70, "gamma_0.70"), ("gamma", 0.85, "gamma_0.85"),
        ("gamma", 1.00, "reference_1.00"), ("gamma", 1.15, "gamma_1.15"), ("gamma", 1.40, "gamma_1.40"),
        ("contrast", 0.70, "contrast_0.70"), ("contrast", 0.85, "contrast_0.85"),
        ("contrast", 1.00, "reference_1.00"), ("contrast", 1.15, "contrast_1.15"), ("contrast", 1.30, "contrast_1.30"),
    ]

    ref_scores = cond_scores_dict["reference_1.00"]
    ref_preds = (ref_scores >= tau_frozen).astype(int)
    ref_metrics = compute_metrics_dict(y_true, ref_scores, tau_frozen)

    cond_metric_rows = []
    diff_rows = []
    trans_rows = []
    paired_change_rows = []

    for fam, par, cid in family_conditions:
        sc = cond_scores_dict[cid]
        pr = (sc >= tau_frozen).astype(int)
        m = compute_metrics_dict(y_true, sc, tau_frozen)
        flip_rate = float(np.mean(pr != ref_preds))
        cond_metric_rows.append({"family_plot": fam, "param": par, "condition_id": cid, "flip_rate_vs_ref": round(flip_rate, 5), **{k: round(v, 5) if isinstance(v, float) else v for k, v in m.items()}})

        diff_rows.append({
            "family_plot": fam, "param": par, "condition_id": cid,
            "delta_auroc": round(m["auroc"] - ref_metrics["auroc"], 5),
            "delta_ap": round(m["ap"] - ref_metrics["ap"], 5),
            "delta_fpr_pp": round((m["fpr"] - ref_metrics["fpr"]) * 100.0, 3),
            "delta_fnr_pp": round((m["fnr"] - ref_metrics["fnr"]) * 100.0, 3),
            "delta_bal_acc_pp": round((m["balanced_accuracy"] - ref_metrics["balanced_accuracy"]) * 100.0, 3),
            "delta_acc_pp": round((m["accuracy"] - ref_metrics["accuracy"]) * 100.0, 3),
            "delta_f1_pp": round((m["f1"] - ref_metrics["f1"]) * 100.0, 3),
            "flip_rate_pct": round(flip_rate * 100.0, 3)
        })

        # Transitions (Normal & Defective)
        n_mask = (y_true == 0)
        d_mask = (y_true == 1)
        n_tn_to_tn = int(np.sum((ref_preds[n_mask] == 0) & (pr[n_mask] == 0)))
        n_tn_to_fp = int(np.sum((ref_preds[n_mask] == 0) & (pr[n_mask] == 1)))
        n_fp_to_tn = int(np.sum((ref_preds[n_mask] == 1) & (pr[n_mask] == 0)))
        n_fp_to_fp = int(np.sum((ref_preds[n_mask] == 1) & (pr[n_mask] == 1)))

        d_tp_to_tp = int(np.sum((ref_preds[d_mask] == 1) & (pr[d_mask] == 1)))
        d_tp_to_fn = int(np.sum((ref_preds[d_mask] == 1) & (pr[d_mask] == 0)))
        d_fn_to_tp = int(np.sum((ref_preds[d_mask] == 0) & (pr[d_mask] == 1)))
        d_fn_to_fn = int(np.sum((ref_preds[d_mask] == 0) & (pr[d_mask] == 0)))

        trans_rows.append({
            "family_plot": fam, "param": par, "condition_id": cid,
            "normal_TN_to_TN": n_tn_to_tn, "normal_TN_to_FP_rejected_after_shift": n_tn_to_fp,
            "normal_FP_to_TN_accepted_after_shift": n_fp_to_tn, "normal_FP_to_FP": n_fp_to_fp,
            "defective_TP_to_TP": d_tp_to_tp, "defective_TP_to_FN_missed_after_shift": d_tp_to_fn,
            "defective_FN_to_TP_detected_after_shift": d_fn_to_tp, "defective_FN_to_FN": d_fn_to_fn
        })

        for cls_name, mask in [("normal", n_mask), ("defective", d_mask)]:
            deltas = sc[mask] - ref_scores[mask]
            paired_change_rows.append({
                "family_plot": fam, "param": par, "condition_id": cid, "class": cls_name, "n": int(np.sum(mask)),
                "mean_signed_delta": round(float(np.mean(deltas)), 5),
                "median_signed_delta": round(float(np.median(deltas)), 5),
                "mean_abs_delta": round(float(np.mean(np.abs(deltas))), 5),
                "std_delta": round(float(np.std(deltas, ddof=1)), 5),
                "iqr_delta": round(float(np.percentile(deltas, 75) - np.percentile(deltas, 25)), 5),
                "p05_delta": round(float(np.percentile(deltas, 5)), 5),
                "p95_delta": round(float(np.percentile(deltas, 95)), 5)
            })

    pd.DataFrame(cond_metric_rows).to_csv(EXP003_DIR / "condition_metrics.csv", index=False)
    pd.DataFrame(diff_rows).to_csv(EXP003_DIR / "metric_differences.csv", index=False)
    pd.DataFrame(trans_rows).to_csv(EXP003_DIR / "prediction_transitions.csv", index=False)
    pd.DataFrame(paired_change_rows).to_csv(EXP003_DIR / "paired_score_changes.csv", index=False)

    # 5. Paired Statistical Tests & Stratified Paired Bootstrap CIs (14 shifted conditions vs reference_1.00)
    print("Computing paired statistical tests & 2,000 stratified bootstrap CIs...", flush=True)
    stat_rows = []
    ci_rows = []
    p_wilc_n, p_wilc_d, p_mcn_n, p_mcn_d = [], [], [], []

    n_idx = np.where(y_true == 0)[0]
    d_idx = np.where(y_true == 1)[0]
    rng_boot = np.random.default_rng(42)
    n_boot = 2000
    # Pre-generate class-stratified paired bootstrap index arrays
    boot_n_indices = rng_boot.integers(0, len(n_idx), size=(n_boot, len(n_idx)))
    boot_d_indices = rng_boot.integers(0, len(d_idx), size=(n_boot, len(d_idx)))

    for fam, par, cid in unique_conditions:
        if cid == "reference_1.00":
            continue
        sc = cond_scores_dict[cid]
        pr = (sc >= tau_frozen).astype(int)

        # Paired Wilcoxon signed-rank on delta_score
        dn = sc[n_idx] - ref_scores[n_idx]
        dd = sc[d_idx] - ref_scores[d_idx]
        wn_stat, wn_p = stats.wilcoxon(dn) if np.any(dn != 0) else (0.0, 1.0)
        wd_stat, wd_p = stats.wilcoxon(dd) if np.any(dd != 0) else (0.0, 1.0)

        # Exact McNemar on discordant flips
        b_n = int(np.sum((ref_preds[n_idx] == 0) & (pr[n_idx] == 1)))
        c_n = int(np.sum((ref_preds[n_idx] == 1) & (pr[n_idx] == 0)))
        mn_p = exact_mcnemar_p(b_n, c_n)

        b_d = int(np.sum((ref_preds[d_idx] == 1) & (pr[d_idx] == 0)))
        c_d = int(np.sum((ref_preds[d_idx] == 0) & (pr[d_idx] == 1)))
        md_p = exact_mcnemar_p(b_d, c_d)

        p_wilc_n.append(float(wn_p))
        p_wilc_d.append(float(wd_p))
        p_mcn_n.append(mn_p)
        p_mcn_d.append(md_p)

        stat_rows.append({
            "condition_id": cid, "family": fam, "param": par,
            "wilcoxon_normal_stat": float(wn_stat), "wilcoxon_normal_p_raw": float(wn_p),
            "wilcoxon_defective_stat": float(wd_stat), "wilcoxon_defective_p_raw": float(wd_p),
            "mcnemar_normal_TN_to_FP": b_n, "mcnemar_normal_FP_to_TN": c_n, "mcnemar_normal_p_raw": mn_p,
            "mcnemar_defective_TP_to_FN": b_d, "mcnemar_defective_FN_to_TP": c_d, "mcnemar_defective_p_raw": md_p
        })

        # Stratified paired bootstrap CIs
        d_auroc_b, d_fpr_b, d_fnr_b, d_bal_b, d_mn_b, d_md_b = [], [], [], [], [], []
        y_b = np.concatenate([np.zeros(len(n_idx), dtype=int), np.ones(len(d_idx), dtype=int)])
        for b_i in range(n_boot):
            bi_n = n_idx[boot_n_indices[b_i]]
            bi_d = d_idx[boot_d_indices[b_i]]
            bi_all = np.concatenate([bi_n, bi_d])

            sc_ref_b = ref_scores[bi_all]
            sc_cur_b = sc[bi_all]
            pr_ref_b = (sc_ref_b >= tau_frozen).astype(int)
            pr_cur_b = (sc_cur_b >= tau_frozen).astype(int)

            d_auroc_b.append(roc_auc_score(y_b, sc_cur_b) - roc_auc_score(y_b, sc_ref_b))
            fpr_ref_b = np.mean(pr_ref_b[:len(n_idx)] == 1)
            fpr_cur_b = np.mean(pr_cur_b[:len(n_idx)] == 1)
            fnr_ref_b = np.mean(pr_ref_b[len(n_idx):] == 0)
            fnr_cur_b = np.mean(pr_cur_b[len(n_idx):] == 0)
            d_fpr_b.append(fpr_cur_b - fpr_ref_b)
            d_fnr_b.append(fnr_cur_b - fnr_ref_b)
            d_bal_b.append(0.5 * ((1 - fpr_cur_b) + (1 - fnr_cur_b)) - 0.5 * ((1 - fpr_ref_b) + (1 - fnr_ref_b)))
            d_mn_b.append(np.mean(sc[bi_n] - ref_scores[bi_n]))
            d_md_b.append(np.mean(sc[bi_d] - ref_scores[bi_d]))

        for mname, arr in [
            ("delta_auroc", d_auroc_b), ("delta_fpr", d_fpr_b), ("delta_fnr", d_fnr_b),
            ("delta_balanced_acc", d_bal_b), ("normal_mean_delta_score", d_mn_b), ("defective_mean_delta_score", d_md_b)
        ]:
            arr_np = np.array(arr)
            ci_rows.append({
                "condition_id": cid, "family": fam, "param": par, "metric": mname,
                "point_estimate": round(float(np.mean(arr_np)), 5),
                "ci95_low": round(float(np.percentile(arr_np, 2.5)), 5),
                "ci95_high": round(float(np.percentile(arr_np, 97.5)), 5)
            })

    hw_n = holm_bonferroni(p_wilc_n)
    hw_d = holm_bonferroni(p_wilc_d)
    hm_n = holm_bonferroni(p_mcn_n)
    hm_d = holm_bonferroni(p_mcn_d)
    for i in range(len(stat_rows)):
        stat_rows[i]["wilcoxon_normal_p_holm"] = hw_n[i]
        stat_rows[i]["wilcoxon_defective_p_holm"] = hw_d[i]
        stat_rows[i]["mcnemar_normal_p_holm"] = hm_n[i]
        stat_rows[i]["mcnemar_defective_p_holm"] = hm_d[i]

    pd.DataFrame(stat_rows).to_csv(EXP003_DIR / "statistical_results.csv", index=False)
    pd.DataFrame(ci_rows).to_csv(EXP003_DIR / "confidence_intervals.csv", index=False)

    # 6. Publication-quality Figures (10 figures requested in Section 28)
    print("Generating EXP003 scientific figures...", flush=True)
    df_cm = pd.DataFrame(cond_metric_rows)
    df_ci = pd.DataFrame(ci_rows)

    def plot_metric_vs_severity(metric_col: str, ylabel: str, title: str, fname: str, is_pct: bool = False):
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), sharey=True)
        for ax, fam, xl in [
            (axes[0], "brightness", "Brightness Factor (alpha)"),
            (axes[1], "gamma", "Gamma (<1 Brighter, >1 Darker)"),
            (axes[2], "contrast", "Contrast Factor (beta)")
        ]:
            sub = df_cm[df_cm["family_plot"] == fam].sort_values("param")
            ys = sub[metric_col].values * (100.0 if is_pct else 1.0)
            ax.plot(sub["param"].values, ys, marker="o", lw=2, color="steelblue")
            ref_y = sub[sub["param"] == 1.0][metric_col].iloc[0] * (100.0 if is_pct else 1.0)
            ax.axvline(1.0, color="gray", linestyle="--", lw=1, label="Original (1.00)")
            ax.axhline(ref_y, color="black", linestyle=":", lw=1, label=f"Ref={ref_y:.2f}")
            ax.set_xlabel(xl)
            ax.set_title(f"{fam.capitalize()} Family", fontweight="bold")
            ax.grid(True, linestyle="--", alpha=0.4)
            ax.legend(fontsize=8)
        axes[0].set_ylabel(ylabel)
        fig.suptitle(title, fontsize=13, fontweight="bold", y=1.02)
        plt.tight_layout()
        plt.savefig(FIG_DIR / fname, dpi=180, bbox_inches="tight")
        plt.close()

    plot_metric_vs_severity("auroc", "Image-level AUROC", "Fig 1: Image AUROC vs Transformation Severity", "fig01_auroc_vs_severity.png")
    plot_metric_vs_severity("fpr", "False Positive Rate (%)", "Fig 2: Fixed-Threshold FPR vs Transformation Severity", "fig02_fpr_vs_severity.png", is_pct=True)
    plot_metric_vs_severity("fnr", "False Negative Rate (%)", "Fig 3: Fixed-Threshold FNR vs Transformation Severity", "fig03_fnr_vs_severity.png", is_pct=True)
    plot_metric_vs_severity("balanced_accuracy", "Balanced Accuracy (%)", "Fig 4: Fixed-Threshold Balanced Accuracy vs Severity", "fig04_balanced_acc_vs_severity.png", is_pct=True)

    # Fig 5: Class-specific anomaly score distributions across key brightness/gamma/contrast conditions
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    for ax, cids, ttl in [
        (axes[0], ["brightness_0.60", "reference_1.00", "brightness_1.40"], "Brightness Extremes"),
        (axes[1], ["gamma_0.70", "reference_1.00", "gamma_1.40"], "Gamma Extremes"),
        (axes[2], ["contrast_0.70", "reference_1.00", "contrast_1.30"], "Contrast Extremes"),
    ]:
        data_n = [cond_scores_dict[c][y_true == 0] for c in cids]
        data_d = [cond_scores_dict[c][y_true == 1] for c in cids]
        pos_n = np.arange(len(cids)) * 2.5
        pos_d = pos_n + 0.85
        bp1 = ax.boxplot(data_n, positions=pos_n, widths=0.65, patch_artist=True, boxprops=dict(facecolor="forestgreen", alpha=0.6))
        bp2 = ax.boxplot(data_d, positions=pos_d, widths=0.65, patch_artist=True, boxprops=dict(facecolor="crimson", alpha=0.6))
        ax.axhline(tau_frozen, color="black", linestyle="--", lw=1.5, label=f"tau={tau_frozen:.3f}")
        ax.set_xticks(pos_n + 0.425)
        ax.set_xticklabels([c.replace("reference_", "orig_") for c in cids], fontsize=8.5)
        ax.set_title(ttl, fontweight="bold")
        ax.set_ylabel("PatchCore Anomaly Score")
        ax.legend([bp1["boxes"][0], bp2["boxes"][0]], ["Normal (89)", "Defective (781)"], fontsize=8)
        ax.grid(True, linestyle="--", alpha=0.4)
    fig.suptitle("Fig 5: Class-Specific Anomaly Score Distributions Across Perturbations", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig05_score_distributions_by_class.png", dpi=180, bbox_inches="tight")
    plt.close()

    # Fig 6: Paired anomaly-score change distributions with 95% CIs
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), sharey=True)
    df_pc = pd.DataFrame(paired_change_rows)
    for ax, fam in [(axes[0], "brightness"), (axes[1], "gamma"), (axes[2], "contrast")]:
        for cls_name, col in [("normal", "forestgreen"), ("defective", "crimson")]:
            sub = df_pc[(df_pc["family_plot"] == fam) & (df_pc["class"] == cls_name)].sort_values("param")
            ax.plot(sub["param"], sub["mean_signed_delta"], marker="o", lw=2, color=col, label=f"{cls_name.capitalize()} Mean ΔScore")
            ax.fill_between(sub["param"], sub["p05_delta"], sub["p95_delta"], color=col, alpha=0.12)
        ax.axhline(0.0, color="black", linestyle="--", lw=1)
        ax.set_title(f"{fam.capitalize()} Paired ΔScore", fontweight="bold")
        ax.set_xlabel("Parameter")
        ax.legend(fontsize=8)
        ax.grid(True, linestyle="--", alpha=0.4)
    axes[0].set_ylabel("Signed ΔScore (Shifted - Original)")
    fig.suptitle("Fig 6: Paired Anomaly Score Changes (Mean + P5–P95 Band)", fontsize=13, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig06_paired_delta_scores.png", dpi=180, bbox_inches="tight")
    plt.close()

    # Fig 7: Prediction Transition Counts
    df_tr = pd.DataFrame(trans_rows)
    df_tr_nr = df_tr[df_tr["condition_id"] != "reference_1.00"].drop_duplicates(subset=["condition_id"])
    fig, ax = plt.subplots(figsize=(13, 5))
    xs = np.arange(len(df_tr_nr))
    w = 0.25
    ax.bar(xs - w, df_tr_nr["normal_TN_to_FP_rejected_after_shift"], width=w, color="darkorange", label="Normal TN -> FP (New False Alarm)")
    ax.bar(xs, df_tr_nr["defective_TP_to_FN_missed_after_shift"], width=w, color="crimson", label="Defective TP -> FN (New Missed Defect)")
    ax.bar(xs + w, df_tr_nr["normal_FP_to_TN_accepted_after_shift"] + df_tr_nr["defective_FN_to_TP_detected_after_shift"], width=w, color="seagreen", label="Improved Flips (FP->TN or FN->TP)")
    ax.set_xticks(xs)
    ax.set_xticklabels(df_tr_nr["condition_id"], rotation=35, ha="right", fontsize=8.5)
    ax.set_ylabel("Image Count")
    ax.set_title("Fig 7: Operational Prediction Transitions Relative to Original EXP001", fontweight="bold")
    ax.legend()
    ax.grid(True, axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig07_prediction_transitions.png", dpi=180, bbox_inches="tight")
    plt.close()

    # Fig 8 & Fig 9: Shifted Mean Brightness & Clipping Proportion vs Anomaly Score Change (sample pooled shifted conditions)
    df_sh_only = df_preds[df_preds["condition_id"] != "reference_1.00"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for sub, lbl, col in [(df_sh_only[df_sh_only["numeric_label"] == 0], "Normal (89x14)", "forestgreen"), (df_sh_only[df_sh_only["numeric_label"] == 1], "Defective (781x14)", "crimson")]:
        samp = sub.sample(n=min(1200, len(sub)), random_state=42)
        axes[0].scatter(samp["sh_mean_01"], samp["signed_score_change"], s=10, alpha=0.35, color=col, label=lbl)
        axes[1].scatter(samp["clip_low"] + samp["clip_high"], samp["signed_score_change"], s=10, alpha=0.35, color=col, label=lbl)
    axes[0].axhline(0.0, color="black", linestyle="--", lw=1)
    axes[0].set_xlabel("Transformed Mean Intensity [0, 1]")
    axes[0].set_ylabel("Signed ΔScore (Shifted - Original)")
    axes[0].set_title("Fig 8: Transformed Brightness vs ΔScore", fontweight="bold")
    axes[0].legend(fontsize=8)
    axes[0].grid(True, linestyle="--", alpha=0.4)

    axes[1].axhline(0.0, color="black", linestyle="--", lw=1)
    axes[1].set_xlabel("Total Clipped Pixel Fraction (Low + High)")
    axes[1].set_ylabel("Signed ΔScore (Shifted - Original)")
    axes[1].set_title("Fig 9: Clipping Proportion vs ΔScore", fontweight="bold")
    axes[1].legend(fontsize=8)
    axes[1].grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig08_09_brightness_clipping_vs_delta.png", dpi=180, bbox_inches="tight")
    plt.close()

    # Fig 10: Representative Confusion Matrices (Original, brightness_0.60, brightness_1.40, contrast_1.30)
    rep_cms = ["reference_1.00", "brightness_0.60", "brightness_1.40", "contrast_1.30"]
    fig, axes = plt.subplots(1, 4, figsize=(16, 3.8))
    for ax, cid in zip(axes, rep_cms):
        row = df_cm[df_cm["condition_id"] == cid].iloc[0]
        cm_mat = np.array([[int(row["tn"]), int(row["fp"])], [int(row["fn"]), int(row["tp"])]])
        ax.imshow(cm_mat, cmap="Blues")
        ax.set_xticks([0, 1]); ax.set_yticks([0, 1])
        ax.set_xticklabels(["Pred N", "Pred D"]); ax.set_yticklabels(["True N", "True D"])
        for i in range(2):
            for j in range(2):
                ax.text(j, i, str(cm_mat[i, j]), ha="center", va="center", color="white" if cm_mat[i, j] > cm_mat.max() / 2 else "black", fontweight="bold")
        ax.set_title(f"{cid}\nFPR={row['fpr']*100:.1f}%, FNR={row['fnr']*100:.1f}%", fontsize=9.5, fontweight="bold")
    fig.suptitle("Fig 10: Representative Confusion Matrices Under Illumination Shift", fontsize=12, fontweight="bold", y=1.03)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "fig10_representative_confusion_matrices.png", dpi=180, bbox_inches="tight")
    plt.close()

    # 7. Representative Visual Panels & Raw Anomaly Maps (using frozen vmin=1.17, vmax=3.79)
    print("Rendering representative EXP003 visual panels & saving raw anomaly maps...", flush=True)
    # Pick random + extreme-change/flip cases across key stress conditions
    # Find: 1 normal TN->FP flip in brightness_1.40 or brightness_0.60, 1 normal robust TN, 1 defective TP->FN flip (if any) or lowest delta, 1 defective extreme delta
    b14_sc = cond_scores_dict["brightness_1.40"]
    b06_sc = cond_scores_dict["brightness_0.60"]
    c13_sc = cond_scores_dict["contrast_1.30"]

    rep_cases = []
    # Random cases (2 normal, 2 defective)
    for idx_i in rand_norm_idx:
        rep_cases.append(("rand_normal", idx_i, "brightness_1.40"))
    for idx_i in rand_def_idx:
        rep_cases.append(("rand_defective", idx_i, "brightness_0.60"))

    # Extreme / flip cases
    # Normal flip in brightness_0.60
    n_flips_06 = [i for i in n_idx if ref_preds[i] == 0 and (b06_sc[i] >= tau_frozen)]
    if n_flips_06:
        rep_cases.append(("flip_normal_TN_to_FP_b06", int(n_flips_06[0]), "brightness_0.60"))
    # Normal flip in brightness_1.40
    n_flips_14 = [i for i in n_idx if ref_preds[i] == 0 and (b14_sc[i] >= tau_frozen)]
    if n_flips_14:
        rep_cases.append(("flip_normal_TN_to_FP_b14", int(n_flips_14[0]), "brightness_1.40"))
    # Defective flip TP->FN across any condition (pick largest drop)
    d_drops = [(cid, int(i), float(cond_scores_dict[cid][i] - ref_scores[i])) for fam, par, cid in unique_conditions if cid != "reference_1.00" for i in d_idx if ref_preds[i] == 1 and cond_scores_dict[cid][i] < tau_frozen]
    if d_drops:
        d_drops.sort(key=lambda x: x[2])
        rep_cases.append(("flip_defective_TP_to_FN", d_drops[0][1], d_drops[0][0]))
    # Most robust normal in contrast_0.70 / gamma_0.70
    g07_sc = cond_scores_dict["gamma_0.70"]
    rob_n = int(n_idx[np.argmin(np.abs(g07_sc[n_idx] - ref_scores[n_idx]))])
    rep_cases.append(("robust_normal_gamma070", rob_n, "gamma_0.70"))

    cond_lookup = {cid: (fam, par) for fam, par, cid in unique_conditions}
    tf_pil = transforms.Compose([
        transforms.Resize((256, 256), interpolation=transforms.InterpolationMode.BILINEAR),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    panel_manifest = []
    for tag, idx_i, cid in rep_cases:
        fam, par = cond_lookup[cid]
        img_id = image_ids[idx_i]
        gt_lbl = "Defective" if y_true[idx_i] == 1 else "Normal"
        orig_f32 = orig_imgs_f32[idx_i].astype(np.float32) / 255.0
        sh_f32, _, _, _, _ = apply_illumination_shift(orig_f32, fam, par)

        t_orig = tf_pil(Image.fromarray(orig_imgs_f32[idx_i])).unsqueeze(0)
        t_sh = tf_pil(Image.fromarray(np.round(sh_f32 * 255.0).astype(np.uint8))).unsqueeze(0)

        sc_o, pg_o = score_batch_fast(model, t_orig)
        sc_s, pg_s = score_batch_fast(model, t_sh)
        smap_o = smoothed_map_from_grid(pg_o[0])
        smap_s = smoothed_map_from_grid(pg_s[0])

        # Descriptive map consistency (Pearson correlation & SSIM between raw smoothed maps)
        map_corr = float(np.corrcoef(smap_o.ravel(), smap_s.ravel())[0, 1])

        np.savez_compressed(
            RAW_MAP_DIR / f"{tag}_{img_id}_{cid}.npz",
            raw_patch_orig=pg_o[0], raw_patch_shifted=pg_s[0],
            smoothed_orig=smap_o, smoothed_shifted=smap_s
        )

        fig, axes = plt.subplots(1, 4, figsize=(18, 4.3))
        axes[0].imshow(orig_f32)
        axes[0].set_title(f"1. Original ({gt_lbl})\n{df_test.iloc[idx_i]['original_filename']}", fontsize=8.5)
        axes[0].axis("off")

        axes[1].imshow(sh_f32)
        axes[1].set_title(f"2. Shifted ({cid})\nMean={sh_f32.mean():.3f} vs {orig_f32.mean():.3f}", fontsize=8.5)
        axes[1].axis("off")

        pr_o = "Defective" if sc_o[0] >= tau_frozen else "Normal"
        im1 = axes[2].imshow(smap_o, cmap="jet", vmin=vmin_frozen, vmax=vmax_frozen)
        axes[2].set_title(f"3. Orig Map (Fixed [{vmin_frozen},{vmax_frozen}])\nScore={sc_o[0]:.4f} (tau={tau_frozen:.4f}) -> {pr_o}", fontsize=8.5)
        axes[2].axis("off")
        fig.colorbar(im1, ax=axes[2], fraction=0.046, pad=0.04)

        pr_s = "Defective" if sc_s[0] >= tau_frozen else "Normal"
        im2 = axes[3].imshow(smap_s, cmap="jet", vmin=vmin_frozen, vmax=vmax_frozen)
        axes[3].set_title(f"4. Shifted Map | MapCorr={map_corr:.3f}\nScore={sc_s[0]:.4f} -> {pr_s}", fontsize=8.5, color=("green" if pr_s == gt_lbl else "red"), fontweight="bold")
        axes[3].axis("off")
        fig.colorbar(im2, ax=axes[3], fraction=0.046, pad=0.04)

        plt.tight_layout()
        pfile = f"{tag}_{img_id}_{cid}.png"
        plt.savefig(PANEL_DIR / pfile, dpi=160, bbox_inches="tight")
        plt.close()

        panel_manifest.append({
            "tag": tag, "image_id": img_id, "gt": gt_lbl, "condition": cid,
            "orig_score": round(float(sc_o[0]), 4), "shifted_score": round(float(sc_s[0]), 4),
            "orig_pred": pr_o, "shifted_pred": pr_s, "map_pearson_corr": round(map_corr, 4),
            "panel_file": pfile
        })

    pd.DataFrame(panel_manifest).to_csv(PANEL_DIR / "visual_panel_manifest.csv", index=False)

    total_sec = time.time() - t_start
    exp_log = [
        "# EXPERIMENT EXECUTION LOG: EXP003_CONTROLLED_ILLUMINATION_SHIFT_STRESS_TEST",
        f"**Date (UTC):** {datetime.now(timezone.utc).isoformat()}",
        f"**Duration:** {total_sec:.2f} s ({total_sec/60:.2f} min)",
        f"**Frozen Checkpoint:** `experiments/001_patchcore_baseline/checkpoints/patchcore_model.pt`",
        f"**Frozen Threshold:** `tau = {tau_frozen:.6f}`",
        f"**Frozen Heatmap Scale:** `[{vmin_frozen}, {vmax_frozen}]`",
        f"**Evaluated Conditions:** 15 unique conditions (13,050 paired image inferences across n=870 test images)"
    ]
    with open(EXP003_DIR / "experiment_log.md", "w", encoding="utf-8") as f:
        f.write("\n".join(exp_log))

    print(f"=== EXP003 COMPLETE IN {total_sec:.2f} SECONDS ===", flush=True)


if __name__ == "__main__":
    run_exp003()
