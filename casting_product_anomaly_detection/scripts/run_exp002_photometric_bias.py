import os
import sys
import json
import yaml
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
from scipy import stats
from sklearn.metrics import (
    roc_auc_score, average_precision_score, balanced_accuracy_score,
    confusion_matrix
)
import matplotlib.pyplot as plt

BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
EXP001_DIR = BASE_DIR / "experiments" / "001_patchcore_baseline"
EXP002_DIR = BASE_DIR / "experiments" / "003_photometric_bias_analysis"
FIG_DIR = EXP002_DIR / "figures"

EXP002_DIR.mkdir(parents=True, exist_ok=True)
FIG_DIR.mkdir(parents=True, exist_ok=True)


def otsu_threshold_1d(arr_uint8: np.ndarray) -> float:
    """Compute classic Otsu threshold on 0..255 uint8 array."""
    hist, _ = np.histogram(arr_uint8.ravel(), bins=256, range=(0, 256))
    total = arr_uint8.size
    current_max, threshold = 0.0, 0
    sum_total = np.dot(np.arange(256), hist)
    sum_b, w_b = 0.0, 0.0
    for i in range(256):
        w_b += hist[i]
        if w_b == 0:
            continue
        w_f = total - w_b
        if w_f == 0:
            break
        sum_b += i * hist[i]
        m_b = sum_b / w_b
        m_f = (sum_total - sum_b) / w_f
        var_between = w_b * w_f * (m_b - m_f) ** 2
        if var_between > current_max:
            current_max = var_between
            threshold = i
    return float(threshold)


def bootstrap_mean_ci(values: np.ndarray, n_boot: int = 2000, seed: int = 42):
    rng = np.random.default_rng(seed)
    n = len(values)
    idx = rng.integers(0, n, size=(n_boot, n))
    means = np.mean(values[idx], axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def bootstrap_corr_ci(x: np.ndarray, y: np.ndarray, method: str = "pearson", n_boot: int = 1000, seed: int = 42):
    rng = np.random.default_rng(seed)
    n = len(x)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        if np.std(x[idx]) == 0 or np.std(y[idx]) == 0:
            continue
        if method == "pearson":
            r, _ = stats.pearsonr(x[idx], y[idx])
        else:
            r, _ = stats.spearmanr(x[idx], y[idx])
        vals.append(r)
    if not vals:
        return np.nan, np.nan
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def holm_bonferroni(p_values: list) -> list:
    m = len(p_values)
    indexed = sorted(enumerate(p_values), key=lambda x: x[1])
    adjusted = [0.0] * m
    prev_max = 0.0
    for rank, (orig_idx, p) in enumerate(indexed):
        adj = min(1.0, (m - rank) * p)
        adj = max(prev_max, adj)
        prev_max = adj
        adjusted[orig_idx] = float(adj)
    return adjusted


def run_exp002():
    print("=== EXP002: PHOTOMETRIC BIAS INVESTIGATION ===", flush=True)

    df_train = pd.read_csv(BASE_DIR / "data" / "splits" / "train.csv")
    df_val = pd.read_csv(BASE_DIR / "data" / "splits" / "validation.csv")
    df_test = pd.read_csv(BASE_DIR / "data" / "splits" / "test.csv")
    df_all = pd.concat([df_train, df_val, df_test], ignore_index=True)

    # 1. Calibrate simple training-normal-only Otsu foreground threshold (NO test data used)
    train_otsu_vals = []
    for _, row in df_train.iterrows():
        with Image.open(BASE_DIR / row["relative_path"]) as im:
            gray = np.asarray(im.convert("L"), dtype=np.uint8)
            train_otsu_vals.append(otsu_threshold_1d(gray))
    fg_thresh = float(np.median(train_otsu_vals))
    print(f"Training-normal-only median Otsu foreground threshold: {fg_thresh:.1f} / 255", flush=True)

    config = {
        "experiment_id": "EXP002_PHOTOMETRIC_BIAS_INVESTIGATION",
        "dataset_collection": "casting_512x512",
        "grayscale_conversion": "PIL Image.convert('L') on verified identical 3-channel RGB JPEGs (range [0, 255])",
        "foreground_threshold_train_normal_otsu_median": fg_thresh,
        "dark_pixel_cutoffs": [30, 50],
        "bright_pixel_cutoffs": [200, 225],
        "bootstrap_resamples": 2000,
        "random_seed": 42
    }
    with open(EXP002_DIR / "config.yaml", "w", encoding="utf-8") as f:
        yaml.dump(config, f, sort_keys=False)

    # 2. Extract photometric features for all 1,300 images
    feat_rows = []
    for _, row in df_all.iterrows():
        p = BASE_DIR / row["relative_path"]
        with Image.open(p) as im:
            gray = np.asarray(im.convert("L"), dtype=np.uint8)
        g_f = gray.astype(np.float64)

        mean_i = float(np.mean(g_f))
        med_i = float(np.median(g_f))
        std_i = float(np.std(g_f))
        min_i = float(np.min(g_f))
        max_i = float(np.max(g_f))
        p1, p5, p25, p50, p75, p95, p99 = [float(x) for x in np.percentile(g_f, [1, 5, 25, 50, 75, 95, 99])]
        dyn_range = max_i - min_i
        iqr = p75 - p25
        p99_p1 = p99 - p1
        mich = (max_i - min_i) / (max_i + min_i + 1e-8)

        dark_30 = float(np.mean(gray < 30))
        dark_50 = float(np.mean(gray < 50))
        bright_200 = float(np.mean(gray > 200))
        bright_225 = float(np.mean(gray > 225))
        clip_0 = float(np.mean(gray == 0))
        clip_255 = float(np.mean(gray == 255))

        hist, _ = np.histogram(gray.ravel(), bins=256, range=(0, 256))
        probs = hist / hist.sum()
        probs_nz = probs[probs > 0]
        entropy = float(-np.sum(probs_nz * np.log2(probs_nz)))

        fg_mask = gray >= fg_thresh
        fg_area = float(np.mean(fg_mask))
        fg_mean = float(np.mean(g_f[fg_mask])) if np.any(fg_mask) else mean_i
        fg_std = float(np.std(g_f[fg_mask])) if np.any(fg_mask) else std_i

        feat_rows.append({
            "image_id": row["image_id"],
            "original_filename": row["original_filename"],
            "split": row["split"],
            "ground_truth_class": row["ground_truth_class"],
            "numeric_label": int(row["numeric_label"]),
            "mean_intensity": round(mean_i, 5),
            "median_intensity": round(med_i, 5),
            "std_intensity": round(std_i, 5),
            "min_intensity": min_i,
            "max_intensity": max_i,
            "p1": round(p1, 4),
            "p5": round(p5, 4),
            "p25": round(p25, 4),
            "p50": round(p50, 4),
            "p75": round(p75, 4),
            "p95": round(p95, 4),
            "p99": round(p99, 4),
            "dynamic_range": dyn_range,
            "iqr_intensity": round(iqr, 4),
            "p99_p1_range": round(p99_p1, 4),
            "michelson_contrast": round(mich, 5),
            "dark_pixel_prop_lt30": round(dark_30, 5),
            "dark_pixel_prop_lt50": round(dark_50, 5),
            "bright_pixel_prop_gt200": round(bright_200, 5),
            "bright_pixel_prop_gt225": round(bright_225, 5),
            "clipped_0_prop": round(clip_0, 6),
            "clipped_255_prop": round(clip_255, 6),
            "histogram_entropy": round(entropy, 5),
            "fg_area_prop": round(fg_area, 5),
            "fg_mean_intensity": round(fg_mean, 5),
            "fg_std_intensity": round(fg_std, 5)
        })

    df_feat = pd.DataFrame(feat_rows)
    df_feat.to_csv(EXP002_DIR / "photometric_features.csv", index=False)
    print(f"Saved photometric_features.csv ({len(df_feat)} rows).", flush=True)

    # 3. Descriptive statistics across subsets
    subsets = {
        "All_Normal (n=519)": df_feat[df_feat["numeric_label"] == 0],
        "All_Defective (n=781)": df_feat[df_feat["numeric_label"] == 1],
        "Train_Normal (n=350)": df_feat[df_feat["split"] == "train"],
        "Val_Normal (n=80)": df_feat[df_feat["split"] == "validation"],
        "Test_Normal (n=89)": df_feat[(df_feat["split"] == "test") & (df_feat["numeric_label"] == 0)],
        "Test_Defective (n=781)": df_feat[(df_feat["split"] == "test") & (df_feat["numeric_label"] == 1)],
    }
    key_features = [
        "mean_intensity", "median_intensity", "std_intensity",
        "dynamic_range", "dark_pixel_prop_lt50", "bright_pixel_prop_gt200",
        "histogram_entropy", "fg_mean_intensity", "fg_std_intensity"
    ]
    cls_stats_rows = []
    for sub_name, sub_df in subsets.items():
        for feat in key_features:
            vals = sub_df[feat].to_numpy(dtype=float)
            ci_l, ci_h = bootstrap_mean_ci(vals)
            cls_stats_rows.append({
                "subset": sub_name,
                "feature": feat,
                "count": len(vals),
                "mean": round(float(np.mean(vals)), 4),
                "median": round(float(np.median(vals)), 4),
                "std": round(float(np.std(vals, ddof=1)), 4),
                "iqr": round(float(np.percentile(vals, 75) - np.percentile(vals, 25)), 4),
                "min": round(float(np.min(vals)), 4),
                "max": round(float(np.max(vals)), 4),
                "mean_ci95_low": round(ci_l, 4),
                "mean_ci95_high": round(ci_h, 4)
            })
    df_cls_stats = pd.DataFrame(cls_stats_rows)
    df_cls_stats.to_csv(EXP002_DIR / "class_statistics.csv", index=False)

    # 4. Hypothesis & Effect Size Tests (All Normal vs All Defective, and Test Normal vs Test Defective)
    test_rows = []
    raw_p_welch = []
    raw_p_mwu = []
    for comp_name, g0, g1 in [
        ("Full_Collection (Normal=519 vs Defective=781)", subsets["All_Normal (n=519)"], subsets["All_Defective (n=781)"]),
        ("Test_Set (Normal=89 vs Defective=781)", subsets["Test_Normal (n=89)"], subsets["Test_Defective (n=781)"]),
    ]:
        for feat in key_features:
            x0 = g0[feat].to_numpy(dtype=float)
            x1 = g1[feat].to_numpy(dtype=float)
            t_stat, p_w = stats.ttest_ind(x0, x1, equal_var=False)
            u_stat, p_u = stats.mannwhitneyu(x0, x1, alternative="two-sided")
            # Cohen's d (pooled SD)
            n0, n1 = len(x0), len(x1)
            s_pool = np.sqrt(((n0 - 1) * np.var(x0, ddof=1) + (n1 - 1) * np.var(x1, ddof=1)) / (n0 + n1 - 2))
            cohen_d = (np.mean(x0) - np.mean(x1)) / (s_pool + 1e-12)
            # Rank-biserial correlation: r = 1 - 2U / (n0 * n1)
            rank_bis = 1.0 - (2.0 * u_stat) / (n0 * n1)
            raw_p_welch.append(float(p_w))
            raw_p_mwu.append(float(p_u))
            test_rows.append({
                "comparison": comp_name,
                "feature": feat,
                "normal_mean": round(float(np.mean(x0)), 4),
                "defective_mean": round(float(np.mean(x1)), 4),
                "mean_diff_norm_minus_def": round(float(np.mean(x0) - np.mean(x1)), 4),
                "cohens_d": round(float(cohen_d), 4),
                "rank_biserial_r": round(float(rank_bis), 4),
                "welch_t": round(float(t_stat), 4),
                "welch_p_raw": float(p_w),
                "mwu_u": float(u_stat),
                "mwu_p_raw": float(p_u)
            })
    adj_w = holm_bonferroni(raw_p_welch)
    adj_u = holm_bonferroni(raw_p_mwu)
    for idx_r in range(len(test_rows)):
        test_rows[idx_r]["welch_p_holm"] = adj_w[idx_r]
        test_rows[idx_r]["mwu_p_holm"] = adj_u[idx_r]
    pd.DataFrame(test_rows).to_csv(EXP002_DIR / "statistical_tests.csv", index=False)

    # 5. Photometric-Only Diagnostic Baselines (Section 17)
    tr_df = df_feat[df_feat["split"] == "train"]
    va_df = df_feat[df_feat["split"] == "validation"]
    te_df = df_feat[df_feat["split"] == "test"].copy()
    y_te = te_df["numeric_label"].to_numpy(dtype=int)

    # Diagnostic A: Darker-image score (-mean_intensity) [Exploratory]
    score_a_val = -va_df["mean_intensity"].to_numpy(dtype=float)
    score_a_test = -te_df["mean_intensity"].to_numpy(dtype=float)
    tau_a = float(np.percentile(score_a_val, 95.0))

    # Diagnostic B: Normal-reference brightness deviation
    mu_b = float(tr_df["mean_intensity"].mean())
    sd_b = max(float(tr_df["mean_intensity"].std(ddof=1)), 1e-6)
    score_b_val = np.abs(va_df["mean_intensity"].to_numpy(dtype=float) - mu_b) / sd_b
    score_b_test = np.abs(te_df["mean_intensity"].to_numpy(dtype=float) - mu_b) / sd_b
    tau_b = float(np.percentile(score_b_val, 95.0))

    # Diagnostic C: Normal-reference contrast deviation
    mu_c = float(tr_df["std_intensity"].mean())
    sd_c = max(float(tr_df["std_intensity"].std(ddof=1)), 1e-6)
    score_c_val = np.abs(va_df["std_intensity"].to_numpy(dtype=float) - mu_c) / sd_c
    score_c_test = np.abs(te_df["std_intensity"].to_numpy(dtype=float) - mu_c) / sd_c
    tau_c = float(np.percentile(score_c_val, 95.0))

    # Diagnostic D: Combined [mean_intensity, std_intensity] regularized Mahalanobis distance (train normal only)
    X_tr = tr_df[["mean_intensity", "std_intensity"]].to_numpy(dtype=float)
    X_va = va_df[["mean_intensity", "std_intensity"]].to_numpy(dtype=float)
    X_te = te_df[["mean_intensity", "std_intensity"]].to_numpy(dtype=float)
    mu_d = np.mean(X_tr, axis=0)
    cov_d = np.cov(X_tr, rowvar=False) + 1e-6 * np.eye(2)
    cov_inv = np.linalg.inv(cov_d)

    def mahalanobis_batch(X):
        diff = X - mu_d
        return np.sqrt(np.sum((diff @ cov_inv) * diff, axis=1))

    score_d_val = mahalanobis_batch(X_va)
    score_d_test = mahalanobis_batch(X_te)
    tau_d = float(np.percentile(score_d_val, 95.0))

    # Also load EXP001 PatchCore baseline for direct table comparison
    df_exp001_preds = pd.read_csv(EXP001_DIR / "predictions.csv")
    with open(EXP001_DIR / "threshold.json", "r") as f:
        tau_pc = float(json.load(f)["threshold_value"])

    diag_metrics = []
    diag_preds_df = pd.DataFrame({
        "image_id": te_df["image_id"].values,
        "numeric_label": y_te
    })

    for name, sc, tau, note in [
        ("Diagnostic_A_DarkerImage_Exploratory", score_a_test, tau_a, "Exploratory directional score (-mean_intensity); direction chosen after observing darker defective mean"),
        ("Diagnostic_B_NormalRef_Brightness_Z", score_b_test, tau_b, "Two-sided z-deviation from 350 normal train brightness; threshold = val P95"),
        ("Diagnostic_C_NormalRef_Contrast_Z", score_c_test, tau_c, "Two-sided z-deviation from 350 normal train contrast; threshold = val P95"),
        ("Diagnostic_D_Combined_Mahalanobis", score_d_test, tau_d, "Regularized Mahalanobis distance on [brightness, contrast] fitted on 350 normal train; threshold = val P95"),
    ]:
        pred = (sc >= tau).astype(int)
        diag_preds_df[f"{name}_score"] = np.round(sc, 5)
        diag_preds_df[f"{name}_pred"] = pred
        auroc = float(roc_auc_score(y_te, sc))
        ap = float(average_precision_score(y_te, sc))
        bal_acc = float(balanced_accuracy_score(y_te, pred))
        tn, fp, fn, tp = [int(x) for x in confusion_matrix(y_te, pred, labels=[0, 1]).ravel()]
        fpr = float(fp / (tn + fp))
        fnr = float(fn / (tp + fn))
        diag_metrics.append({
            "model": name,
            "auroc": round(auroc, 5),
            "average_precision": round(ap, 5),
            "threshold_val_p95": round(tau, 5),
            "fpr": round(fpr, 5),
            "fnr": round(fnr, 5),
            "balanced_accuracy": round(bal_acc, 5),
            "tn": tn, "fp": fp, "fn": fn, "tp": tp,
            "notes": note
        })

    # Add verified EXP001 PatchCore row
    pc_scores = df_exp001_preds.set_index("image_id").loc[te_df["image_id"], "anomaly_score"].to_numpy(dtype=float)
    pc_pred = df_exp001_preds.set_index("image_id").loc[te_df["image_id"], "predicted_label"].to_numpy(dtype=int)
    tn, fp, fn, tp = [int(x) for x in confusion_matrix(y_te, pc_pred, labels=[0, 1]).ravel()]
    diag_metrics.append({
        "model": "PatchCore_EXP001_Baseline",
        "auroc": round(float(roc_auc_score(y_te, pc_scores)), 5),
        "average_precision": round(float(average_precision_score(y_te, pc_scores)), 5),
        "threshold_val_p95": round(tau_pc, 5),
        "fpr": round(float(fp / (tn + fp)), 5),
        "fnr": round(float(fn / (tp + fn)), 5),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_te, pc_pred)), 5),
        "tn": tn, "fp": fp, "fn": fn, "tp": tp,
        "notes": "Verified EXP001 simplified PatchCore baseline"
    })
    pd.DataFrame(diag_metrics).to_csv(EXP002_DIR / "diagnostic_baseline_metrics.csv", index=False)
    diag_preds_df.to_csv(EXP002_DIR / "diagnostic_predictions.csv", index=False)

    # 6. Relationship Between Photometric Features and PatchCore Scores (Section 18)
    df_merged = pd.merge(
        te_df,
        df_exp001_preds[["image_id", "anomaly_score", "predicted_label", "is_correct"]],
        on="image_id",
        how="inner"
    )
    assert len(df_merged) == 870, f"Expected 870 merged test images, got {len(df_merged)}"

    corr_features = [
        "mean_intensity", "std_intensity", "dynamic_range",
        "dark_pixel_prop_lt50", "bright_pixel_prop_gt200",
        "histogram_entropy", "fg_mean_intensity"
    ]
    corr_rows = []
    for grp_name, grp_df in [
        ("All_Test (n=870)", df_merged),
        ("Normal_Test_Only (n=89)", df_merged[df_merged["numeric_label"] == 0]),
        ("Defective_Test_Only (n=781)", df_merged[df_merged["numeric_label"] == 1]),
    ]:
        y_sc = grp_df["anomaly_score"].to_numpy(dtype=float)
        for cf in corr_features:
            x_f = grp_df[cf].to_numpy(dtype=float)
            pr, pp = stats.pearsonr(x_f, y_sc)
            sr, sp = stats.spearmanr(x_f, y_sc)
            p_ci_l, p_ci_h = bootstrap_corr_ci(x_f, y_sc, "pearson", n_boot=1000)
            s_ci_l, s_ci_h = bootstrap_corr_ci(x_f, y_sc, "spearman", n_boot=1000)
            corr_rows.append({
                "group": grp_name,
                "feature": cf,
                "n": len(grp_df),
                "pearson_r": round(float(pr), 4),
                "pearson_p": float(pp),
                "pearson_ci95_low": round(p_ci_l, 4),
                "pearson_ci95_high": round(p_ci_h, 4),
                "spearman_rho": round(float(sr), 4),
                "spearman_p": float(sp),
                "spearman_ci95_low": round(s_ci_l, 4),
                "spearman_ci95_high": round(s_ci_h, 4)
            })
    pd.DataFrame(corr_rows).to_csv(EXP002_DIR / "correlation_results.csv", index=False)

    # Outcome group comparisons (TN vs FP, TP vs FN)
    df_merged["outcome"] = np.where(
        (df_merged["numeric_label"] == 1) & (df_merged["predicted_label"] == 1), "TP",
        np.where((df_merged["numeric_label"] == 0) & (df_merged["predicted_label"] == 0), "TN",
        np.where((df_merged["numeric_label"] == 0) & (df_merged["predicted_label"] == 1), "FP", "FN"))
    )
    out_rows = []
    for out_lbl in ["TN", "FP", "TP", "FN"]:
        sub = df_merged[df_merged["outcome"] == out_lbl]
        for cf in ["anomaly_score", "mean_intensity", "std_intensity", "fg_mean_intensity", "bright_pixel_prop_gt200", "dark_pixel_prop_lt50"]:
            v = sub[cf].to_numpy(dtype=float)
            out_rows.append({
                "outcome": out_lbl,
                "n": len(sub),
                "feature": cf,
                "mean": round(float(np.mean(v)), 4),
                "median": round(float(np.median(v)), 4),
                "std": round(float(np.std(v, ddof=1)), 4) if len(v) > 1 else 0.0,
                "min": round(float(np.min(v)), 4),
                "max": round(float(np.max(v)), 4)
            })
    pd.DataFrame(out_rows).to_csv(EXP002_DIR / "outcome_group_photometrics.csv", index=False)

    # 7. Figures
    norm_all = df_feat[df_feat["numeric_label"] == 0]
    def_all = df_feat[df_feat["numeric_label"] == 1]

    # Fig 1: Brightness & Contrast Histograms
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    axes[0].hist(norm_all["mean_intensity"], bins=30, alpha=0.6, color="forestgreen", density=True, label=f"Normal (n={len(norm_all)}, mean={norm_all['mean_intensity'].mean():.2f})")
    axes[0].hist(def_all["mean_intensity"], bins=30, alpha=0.6, color="crimson", density=True, label=f"Defective (n={len(def_all)}, mean={def_all['mean_intensity'].mean():.2f})")
    axes[0].set_title("Per-Image Mean Brightness Distribution (casting_512x512)", fontweight="bold")
    axes[0].set_xlabel("Mean Pixel Intensity (0-255)")
    axes[0].set_ylabel("Density")
    axes[0].legend()
    axes[0].grid(True, linestyle="--", alpha=0.4)

    axes[1].hist(norm_all["std_intensity"], bins=30, alpha=0.6, color="forestgreen", density=True, label=f"Normal (mean={norm_all['std_intensity'].mean():.2f})")
    axes[1].hist(def_all["std_intensity"], bins=30, alpha=0.6, color="crimson", density=True, label=f"Defective (mean={def_all['std_intensity'].mean():.2f})")
    axes[1].set_title("Per-Image RMS Contrast (Intensity SD) Distribution", fontweight="bold")
    axes[1].set_xlabel("Standard Deviation of Pixel Intensity")
    axes[1].set_ylabel("Density")
    axes[1].legend()
    axes[1].grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "brightness_contrast_histograms.png", dpi=180, bbox_inches="tight")
    plt.close()

    # Fig 2: Boxplots and ECDFs
    fig, axes = plt.subplots(2, 2, figsize=(12, 9))
    axes[0, 0].boxplot([norm_all["mean_intensity"], def_all["mean_intensity"]], tick_labels=["Normal (519)", "Defective (781)"])
    axes[0, 0].set_title("Mean Brightness by Class")
    axes[0, 0].set_ylabel("Mean Intensity (0-255)")
    axes[0, 0].grid(True, linestyle="--", alpha=0.4)

    axes[0, 1].boxplot([norm_all["std_intensity"], def_all["std_intensity"]], tick_labels=["Normal (519)", "Defective (781)"])
    axes[0, 1].set_title("Per-Image Contrast (SD) by Class")
    axes[0, 1].set_ylabel("Intensity SD")
    axes[0, 1].grid(True, linestyle="--", alpha=0.4)

    for arr, lbl, col in [(norm_all["mean_intensity"].values, "Normal", "forestgreen"), (def_all["mean_intensity"].values, "Defective", "crimson")]:
        xs = np.sort(arr)
        ys = np.arange(1, len(xs) + 1) / len(xs)
        axes[1, 0].plot(xs, ys, label=lbl, color=col, lw=2)
    axes[1, 0].set_title("ECDF: Mean Brightness")
    axes[1, 0].set_xlabel("Mean Intensity")
    axes[1, 0].set_ylabel("Cumulative Probability")
    axes[1, 0].legend()
    axes[1, 0].grid(True, linestyle="--", alpha=0.4)

    for arr, lbl, col in [(norm_all["std_intensity"].values, "Normal", "forestgreen"), (def_all["std_intensity"].values, "Defective", "crimson")]:
        xs = np.sort(arr)
        ys = np.arange(1, len(xs) + 1) / len(xs)
        axes[1, 1].plot(xs, ys, label=lbl, color=col, lw=2)
    axes[1, 1].set_title("ECDF: Per-Image Contrast (SD)")
    axes[1, 1].set_xlabel("Intensity SD")
    axes[1, 1].set_ylabel("Cumulative Probability")
    axes[1, 1].legend()
    axes[1, 1].grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "class_boxplots_ecdf.png", dpi=180, bbox_inches="tight")
    plt.close()

    # Fig 3: Brightness vs Contrast Scatter
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.scatter(norm_all["mean_intensity"], norm_all["std_intensity"], alpha=0.55, s=22, color="forestgreen", label="Normal (n=519)")
    ax.scatter(def_all["mean_intensity"], def_all["std_intensity"], alpha=0.45, s=22, color="crimson", label="Defective (n=781)")
    ax.set_title("Mean Brightness vs Contrast Across casting_512x512", fontweight="bold")
    ax.set_xlabel("Mean Pixel Intensity (0-255)")
    ax.set_ylabel("Per-Image Contrast (Intensity SD)")
    ax.legend()
    ax.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "brightness_vs_contrast_scatter.png", dpi=180, bbox_inches="tight")
    plt.close()

    # Fig 4: Brightness & Contrast vs PatchCore Score (separate normal vs defective)
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    n_test = df_merged[df_merged["numeric_label"] == 0]
    d_test = df_merged[df_merged["numeric_label"] == 1]

    for ax, col_x, xlabel in [
        (axes[0], "mean_intensity", "Mean Pixel Intensity (0-255)"),
        (axes[1], "std_intensity", "Per-Image Contrast (Intensity SD)")
    ]:
        ax.scatter(n_test[col_x], n_test["anomaly_score"], alpha=0.7, s=28, color="forestgreen", label="Normal Test (n=89)")
        ax.scatter(d_test[col_x], d_test["anomaly_score"], alpha=0.45, s=22, color="crimson", label="Defective Test (n=781)")
        # Fit separate OLS trend lines
        for sub, col_line, lbl in [(n_test, "darkgreen", "Normal Trend"), (d_test, "darkred", "Defective Trend")]:
            m, b = np.polyfit(sub[col_x], sub["anomaly_score"], 1)
            xs = np.linspace(sub[col_x].min(), sub[col_x].max(), 50)
            ax.plot(xs, m * xs + b, color=col_line, lw=2, linestyle="-", label=lbl)
        ax.axhline(tau_pc, color="black", linestyle="--", lw=1.5, label=f"Threshold tau={tau_pc:.3f}")
        ax.set_xlabel(xlabel)
        ax.set_ylabel("PatchCore Anomaly Score")
        ax.set_title(f"{xlabel} vs PatchCore Score", fontweight="bold")
        ax.legend(fontsize=8)
        ax.grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "photometric_vs_patchcore_score_scatter.png", dpi=180, bbox_inches="tight")
    plt.close()

    # Fig 5: Outcome group comparison (TN vs FP, TP vs FN)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    groups = ["TN", "FP", "TP", "FN"]
    data_b = [df_merged[df_merged["outcome"] == g]["mean_intensity"].values for g in groups]
    data_c = [df_merged[df_merged["outcome"] == g]["std_intensity"].values for g in groups]
    lbls = [f"{g}\n(n={len(df_merged[df_merged['outcome']==g])})" for g in groups]
    axes[0].boxplot(data_b, tick_labels=lbls)
    axes[0].set_title("Mean Brightness by Outcome Group", fontweight="bold")
    axes[0].set_ylabel("Mean Pixel Intensity")
    axes[0].grid(True, linestyle="--", alpha=0.4)

    axes[1].boxplot(data_c, tick_labels=lbls)
    axes[1].set_title("Per-Image Contrast by Outcome Group", fontweight="bold")
    axes[1].set_ylabel("Intensity SD")
    axes[1].grid(True, linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig(FIG_DIR / "outcome_group_comparisons.png", dpi=180, bbox_inches="tight")
    plt.close()

    print("=== EXP002 COMPLETE ===", flush=True)


if __name__ == "__main__":
    run_exp002()
