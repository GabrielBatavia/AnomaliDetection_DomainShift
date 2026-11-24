"""Evaluation and metric computation engine.

Computes:
- Image AUROC (with safe handling of single-class groups returning NaN)
- False Positive Rate (FPR) and Defect Recall at fixed validation threshold
- Paired illumination shifts on identical normal images:
  delta score distribution (mean, median, std) and false alarm flip rates
- Model comparison tables across configurations A, B, and C.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd


def compute_pixel_metrics(
    ground_truth_masks: List[np.ndarray],
    anomaly_maps: List[np.ndarray],
    fpr_limit: float = 0.30,
    num_thresholds: int = 200,
) -> Dict[str, float]:
    """Compute Pixel-level AUROC and AU-PRO (Area Under Per-Region Overlap) up to fpr_limit."""
    from scipy.ndimage import label as label_regions
    from sklearn.metrics import roc_auc_score

    if not ground_truth_masks or not anomaly_maps:
        return {"pixel_auroc": np.nan, "au_pro": np.nan}

    flat_gt = np.concatenate([m.ravel() > 0 for m in ground_truth_masks]).astype(int)
    flat_maps = np.concatenate([a.ravel() for a in anomaly_maps]).astype(np.float32)

    # Pixel AUROC
    if len(np.unique(flat_gt)) >= 2:
        pixel_auroc = float(roc_auc_score(flat_gt, flat_maps))
    else:
        pixel_auroc = np.nan

    # Identify individual connected defect regions
    region_masks = []
    for img_idx, mask in enumerate(ground_truth_masks):
        labeled, num_features = label_regions(mask > 0)
        for r_id in range(1, num_features + 1):
            region_masks.append((img_idx, labeled == r_id))

    if not region_masks:
        return {"pixel_auroc": pixel_auroc, "au_pro": np.nan}

    # Evaluate PRO across thresholds
    min_val, max_val = float(flat_maps.min()), float(flat_maps.max())
    thresholds = np.linspace(max_val, min_val, num_thresholds)

    fpr_list = []
    mean_pro_list = []
    total_normal_pixels = int(np.sum(flat_gt == 0))
    if total_normal_pixels == 0:
        return {"pixel_auroc": pixel_auroc, "au_pro": np.nan}

    for th in thresholds:
        # False positive rate on normal pixels
        pred_bin = (flat_maps >= th)
        fp_pixels = int(np.sum(pred_bin & (flat_gt == 0)))
        fpr = fp_pixels / total_normal_pixels

        # Per-region overlap
        pro_vals = []
        for img_idx, r_mask in region_masks:
            a_map = anomaly_maps[img_idx]
            overlap = np.sum((a_map >= th) & r_mask)
            total_r = np.sum(r_mask)
            pro_vals.append(overlap / total_r if total_r > 0 else 1.0)

        mean_pro = float(np.mean(pro_vals))
        fpr_list.append(fpr)
        mean_pro_list.append(mean_pro)

    # Ensure boundaries at FPR=0 and FPR=1 exist
    fpr_list.extend([0.0, 1.0])
    mean_pro_list.extend([0.0, 1.0])

    # Sort and aggregate max PRO for duplicate FPR values
    df_curve = pd.DataFrame({"fpr": fpr_list, "pro": mean_pro_list}).sort_values("fpr")
    df_curve = df_curve.groupby("fpr", as_index=False)["pro"].max()

    # Interpolate PRO curve across uniform FPR grid up to fpr_limit
    eval_fpr = np.linspace(0.0, fpr_limit, 200)
    interp_pro = np.interp(eval_fpr, df_curve["fpr"].values, df_curve["pro"].values)

    # Integrate under curve using trapezoidal rule and normalize by fpr_limit
    aupro = float(np.trapezoid(interp_pro, eval_fpr) / fpr_limit)
    return {"pixel_auroc": pixel_auroc, "au_pro": aupro}


def compute_binary_metrics(
    y_true: np.ndarray,
    y_scores: np.ndarray,
    threshold: float,
) -> Dict[str, Any]:
    """Calculate AUROC, FPR, and Recall with strict single-class and empty denominator guards."""
    n_normal = int(np.sum(y_true == 0))
    n_defect = int(np.sum(y_true == 1))

    # Binary decisions based on strict score > threshold rule
    y_pred = (y_scores > threshold).astype(int)

    tp = int(np.sum((y_true == 1) & (y_pred == 1)))
    fp = int(np.sum((y_true == 0) & (y_pred == 1)))
    tn = int(np.sum((y_true == 0) & (y_pred == 0)))
    fn = int(np.sum((y_true == 1) & (y_pred == 0)))

    fpr = float(fp / n_normal) if n_normal > 0 else np.nan
    recall = float(tp / n_defect) if n_defect > 0 else np.nan

    # AUROC requires both classes (0 and 1) to be present
    if len(np.unique(y_true)) >= 2:
        from sklearn.metrics import roc_auc_score
        auroc = float(roc_auc_score(y_true, y_scores))
    else:
        auroc = np.nan

    return {
        "normal_n": n_normal,
        "defect_n": n_defect,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "fpr": fpr,
        "defect_recall": recall,
        "image_auroc": auroc,
    }


def evaluate_summary_metrics(
    test_scores_df: pd.DataFrame,
    threshold_map: Dict[Tuple[str, str, int], float],  # (category, model, seed) -> threshold
    gt_masks_dict: Optional[Dict[str, np.ndarray]] = None,
) -> pd.DataFrame:
    """Computes summary metrics for each (category, model, seed, condition)."""
    records = []
    groups = test_scores_df.groupby(["category", "model", "seed", "condition"])

    for (cat, model, seed, cond), group in groups:
        thresh = threshold_map.get((cat, model, int(seed)))
        if thresh is None:
            raise ValueError(f"No validation threshold found for {(cat, model, seed)}")

        y_true = group["label"].values.astype(int)
        y_scores = group["score"].values.astype(float)

        metrics = compute_binary_metrics(y_true, y_scores, thresh)

        pixel_auroc = np.nan
        au_pro_030 = np.nan
        au_pro_005 = np.nan

        if gt_masks_dict and "anomaly_map_path" in group.columns:
            loaded_masks = []
            loaded_maps = []
            for _, row in group.iterrows():
                img_id = row["image_id"]
                map_p = row.get("anomaly_map_path")
                if map_p and isinstance(map_p, str) and Path(map_p).exists() and img_id in gt_masks_dict:
                    try:
                        a_map = np.load(map_p)
                        loaded_maps.append(a_map)
                        loaded_masks.append(gt_masks_dict[img_id])
                    except Exception:
                        pass
            if loaded_masks and loaded_maps:
                p_res_30 = compute_pixel_metrics(loaded_masks, loaded_maps, fpr_limit=0.30)
                p_res_05 = compute_pixel_metrics(loaded_masks, loaded_maps, fpr_limit=0.05)
                pixel_auroc = p_res_30["pixel_auroc"]
                au_pro_030 = p_res_30["au_pro"]
                au_pro_005 = p_res_05["au_pro"]

        records.append({
            "category": cat,
            "model": model,
            "seed": int(seed),
            "condition": cond,
            "threshold": thresh,
            "normal_n": metrics["normal_n"],
            "defect_n": metrics["defect_n"],
            "tp": metrics["tp"],
            "fp": metrics["fp"],
            "tn": metrics["tn"],
            "fn": metrics["fn"],
            "fpr": metrics["fpr"],
            "defect_recall": metrics["defect_recall"],
            "image_auroc": metrics["image_auroc"],
            "pixel_auroc": pixel_auroc,
            "au_pro_030": au_pro_030,
            "au_pro_005": au_pro_005,
        })

    return pd.DataFrame(records)


def compute_paired_lighting_effects(
    test_scores_df: pd.DataFrame,
    threshold_map: Dict[Tuple[str, str, int], float],
) -> pd.DataFrame:
    """Analyze paired shifts on identical images relative to original condition."""
    records = []
    groups = test_scores_df.groupby(["category", "model", "seed"])

    for (cat, model, seed), group in groups:
        thresh = threshold_map.get((cat, model, int(seed)))
        orig_group = group[group["condition"] == "original"].set_index("image_id")
        if orig_group.empty:
            continue

        conditions = [c for c in group["condition"].unique() if c != "original"]
        for cond in conditions:
            cond_group = group[group["condition"] == cond].set_index("image_id")
            # Align by invariant image_id
            common_ids = orig_group.index.intersection(cond_group.index)
            if len(common_ids) == 0:
                continue

            orig_aligned = orig_group.loc[common_ids]
            cond_aligned = cond_group.loc[common_ids]

            # Normal samples only for false-alarm analysis
            normal_mask = (orig_aligned["label"] == 0)
            orig_normal_scores = orig_aligned.loc[normal_mask, "score"].values
            cond_normal_scores = cond_aligned.loc[normal_mask, "score"].values

            delta_normal = cond_normal_scores - orig_normal_scores
            mean_delta = float(np.mean(delta_normal)) if len(delta_normal) > 0 else np.nan
            median_delta = float(np.median(delta_normal)) if len(delta_normal) > 0 else np.nan
            std_delta = float(np.std(delta_normal)) if len(delta_normal) > 0 else np.nan

            # False-alarm flips: correctly normal under original (score <= thresh), but false positive under cond (score > thresh)
            orig_normal_accept = (orig_normal_scores <= thresh)
            cond_normal_reject = (cond_normal_scores > thresh)
            flip_to_fp = np.sum(orig_normal_accept & cond_normal_reject)
            n_normal = len(orig_normal_scores)
            flip_rate = float(flip_to_fp / n_normal) if n_normal > 0 else np.nan

            # Defect samples recall delta
            defect_mask = (orig_aligned["label"] == 1)
            orig_defect_scores = orig_aligned.loc[defect_mask, "score"].values
            cond_defect_scores = cond_aligned.loc[defect_mask, "score"].values
            n_defect = len(orig_defect_scores)

            orig_recall = float(np.sum(orig_defect_scores > thresh) / n_defect) if n_defect > 0 else np.nan
            cond_recall = float(np.sum(cond_defect_scores > thresh) / n_defect) if n_defect > 0 else np.nan
            delta_recall = cond_recall - orig_recall if not np.isnan(cond_recall) and not np.isnan(orig_recall) else np.nan

            orig_fpr = float(np.sum(orig_normal_scores > thresh) / n_normal) if n_normal > 0 else np.nan
            cond_fpr = float(np.sum(cond_normal_scores > thresh) / n_normal) if n_normal > 0 else np.nan
            delta_fpr = cond_fpr - orig_fpr if not np.isnan(cond_fpr) and not np.isnan(orig_fpr) else np.nan

            records.append({
                "category": cat,
                "model": model,
                "seed": int(seed),
                "condition": cond,
                "normal_n": n_normal,
                "defect_n": n_defect,
                "mean_delta_normal_score": mean_delta,
                "median_delta_normal_score": median_delta,
                "std_delta_normal_score": std_delta,
                "flip_to_false_positive_count": int(flip_to_fp),
                "flip_to_false_positive_rate": flip_rate,
                "original_fpr": orig_fpr,
                "condition_fpr": cond_fpr,
                "delta_fpr": delta_fpr,
                "original_recall": orig_recall,
                "condition_recall": cond_recall,
                "delta_recall": delta_recall,
            })

    return pd.DataFrame(records)


def run_evaluation(
    validation_csv: str | Path,
    test_csv: str | Path,
    output_dir: str | Path,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    val_df = pd.read_csv(validation_csv)
    test_df = pd.read_csv(test_csv)

    # Build threshold map from validation scores (95th percentile per cat/model/seed)
    thresh_map = {}
    for (cat, model, seed), grp in val_df.groupby(["category", "model", "seed"]):
        t = float(np.percentile(grp["score"].values, 95.0))
        thresh_map[(cat, model, int(seed))] = t

    summary_df = evaluate_summary_metrics(test_df, thresh_map)
    paired_df = compute_paired_lighting_effects(test_df, thresh_map)

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    summary_df.to_csv(out_path / "summary_metrics.csv", index=False)
    paired_df.to_csv(out_path / "paired_lighting_effects.csv", index=False)

    return summary_df, paired_df


def main():
    parser = argparse.ArgumentParser(description="Evaluate PatchCore illumination sensitivity")
    parser.add_argument("--val-csv", type=str, required=True, help="Path to validation_scores.csv")
    parser.add_argument("--test-csv", type=str, required=True, help="Path to test_scores.csv")
    parser.add_argument("--output-dir", type=str, required=True, help="Output directory for CSVs")
    args = parser.parse_args()

    sum_df, paired_df = run_evaluation(args.val_csv, args.test_csv, args.output_dir)
    print("Summary metrics:")
    print(sum_df.to_string())
    print("\nPaired lighting effects:")
    print(paired_df.to_string())


if __name__ == "__main__":
    main()
