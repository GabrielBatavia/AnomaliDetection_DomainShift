import os
import sys
import time
import json
import yaml
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
import torch
from torch.utils.data import DataLoader
import matplotlib.pyplot as plt
import matplotlib.cm as cm

# Ensure src in sys.path
BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
sys.path.insert(0, str(BASE_DIR))

from src.dataset.dataset import CastingDataset
from src.models.patchcore import PatchCore
from src.evaluation.metrics import compute_evaluation_metrics

EXP_DIR = BASE_DIR / "experiments" / "001_patchcore_baseline"
EXP_FIGURES = EXP_DIR / "figures"
EXP_CKPT = EXP_DIR / "checkpoints"
OUT_VIS_DIR = BASE_DIR / "outputs" / "visualizations" / "baseline"
OUT_REPORTS_DIR = BASE_DIR / "outputs" / "reports"

EXP_DIR.mkdir(parents=True, exist_ok=True)
EXP_FIGURES.mkdir(parents=True, exist_ok=True)
EXP_CKPT.mkdir(parents=True, exist_ok=True)
OUT_VIS_DIR.mkdir(parents=True, exist_ok=True)
OUT_REPORTS_DIR.mkdir(parents=True, exist_ok=True)

def run_experiment():
    print("=================================================================")
    print("STARTING EXPERIMENT: EXP001_PATCHCORE_ORIGINAL_BASELINE")
    print("=================================================================")
    total_exp_start = time.time()

    # 1. Configuration
    config = {
        "experiment_id": "EXP001_PATCHCORE_ORIGINAL_BASELINE",
        "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": {
            "name": "PatchCore",
            "backbone": "wide_resnet50_2",
            "weights": "Wide_ResNet50_2_Weights.IMAGENET1K_V1",
            "layers": ["layer2", "layer3"],
            "input_resolution": [256, 256],
            "coreset_target_capacity": 5000,
            "dimension_reduction": 128,
            "random_seed": 42
        },
        "dataset": {
            "name": "Casting Product Image Data for Quality Inspection",
            "collection": "casting_512x512",
            "train_normal_count": 350,
            "val_normal_count": 80,
            "test_normal_count": 89,
            "test_defective_count": 781,
            "total_test_count": 870
        },
        "protocol": {
            "training": "Strictly Normal-Only (0 defective images used)",
            "threshold_policy": "95th percentile of normal validation anomaly scores",
            "test_label_snooping": "Strictly prohibited"
        }
    }

    config_path = EXP_DIR / "config.yaml"
    with open(config_path, "w", encoding="utf-8") as f:
        yaml.dump(config, f, sort_keys=False)
    print(f"Configuration written to {config_path}")

    # 2. Environment snapshot
    env_info = {
        "python_version": sys.version,
        "torch_version": torch.__version__,
        "cuda_available": torch.cuda.is_available(),
        "device_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
        "device_capability": torch.cuda.get_device_capability(0) if torch.cuda.is_available() else None,
        "total_vram_gb": round(torch.cuda.get_device_properties(0).total_memory / (1024**3), 2) if torch.cuda.is_available() else 0.0
    }
    with open(EXP_DIR / "environment.json", "w", encoding="utf-8") as f:
        json.dump(env_info, f, indent=2)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Running on device: {device} ({env_info['device_name']})")

    # 3. Datasets and Loaders
    splits_dir = BASE_DIR / "data" / "splits"
    ds_train = CastingDataset(str(splits_dir / "train.csv"), base_dir=str(BASE_DIR), image_size=256)
    ds_val = CastingDataset(str(splits_dir / "validation.csv"), base_dir=str(BASE_DIR), image_size=256)
    ds_test = CastingDataset(str(splits_dir / "test.csv"), base_dir=str(BASE_DIR), image_size=256)

    loader_train = DataLoader(ds_train, batch_size=16, shuffle=False, num_workers=0)
    loader_val = DataLoader(ds_val, batch_size=16, shuffle=False, num_workers=0)
    loader_test = DataLoader(ds_test, batch_size=16, shuffle=False, num_workers=0)

    # 4. Model Construction and Training
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
    
    t_train_start = time.time()
    model = PatchCore(
        backbone_name=config["model"]["backbone"],
        layers=tuple(config["model"]["layers"]),
        input_size=config["model"]["input_resolution"][0],
        target_capacity=config["model"]["coreset_target_capacity"],
        dimension_reduction=config["model"]["dimension_reduction"],
        device=device,
        random_seed=config["model"]["random_seed"]
    )

    ckpt_path = EXP_CKPT / "patchcore_model.pt"
    if ckpt_path.exists():
        print(f"Loading existing fitted checkpoint from {ckpt_path}...")
        model.load_checkpoint(str(ckpt_path))
        t_train = 0.0
        peak_vram_train = torch.cuda.max_memory_allocated() / (1024**2) if torch.cuda.is_available() else 0.0
    else:
        model.fit_memory_bank(loader_train)
        t_train = time.time() - t_train_start
        peak_vram_train = torch.cuda.max_memory_allocated() / (1024**2) if torch.cuda.is_available() else 0.0
        print(f"Memory bank training completed in {t_train:.2f} s. Peak VRAM: {peak_vram_train:.1f} MB.")
        model.save_checkpoint(str(ckpt_path))

    # 5. Validation Scoring & Threshold Calibration
    print("\n--- Generating Anomaly Scores on Normal Validation Set ---")
    val_records = []
    val_scores = []
    t_val_start = time.time()

    with torch.no_grad():
        for batch in loader_val:
            t0 = time.time()
            scores, _ = model.predict(batch["image"])
            infer_ms = (time.time() - t0) * 1000.0 / len(scores)

            scores_np = scores.cpu().numpy()
            for b_idx in range(len(scores_np)):
                sc = float(scores_np[b_idx])
                val_scores.append(sc)
                val_records.append({
                    "image_id": batch["image_id"][b_idx],
                    "original_filename": batch["original_filename"][b_idx],
                    "ground_truth_class": batch["ground_truth_class"][b_idx],
                    "anomaly_score": round(sc, 5),
                    "inference_time_ms": round(infer_ms, 2)
                })

    df_val_scores = pd.DataFrame(val_records)
    df_val_scores.to_csv(EXP_DIR / "validation_scores.csv", index=False)

    val_scores = np.array(val_scores)
    # Threshold Calibration: 95th Percentile
    tau_95 = float(np.percentile(val_scores, 95.0))
    print(f"Calibrated 95th-Percentile Threshold: tau = {tau_95:.5f}")
    print(f"Validation Normal Score Stats -> Min: {val_scores.min():.5f}, Mean: {val_scores.mean():.5f}, Max: {val_scores.max():.5f}, Std: {val_scores.std():.5f}")

    threshold_info = {
        "calibration_policy": "95th_percentile_normal_validation",
        "threshold_value": round(tau_95, 5),
        "validation_samples_count": len(val_scores),
        "validation_score_min": round(float(val_scores.min()), 5),
        "validation_score_mean": round(float(val_scores.mean()), 5),
        "validation_score_median": round(float(np.median(val_scores)), 5),
        "validation_score_max": round(float(val_scores.max()), 5),
        "validation_score_std": round(float(val_scores.std()), 5)
    }
    with open(EXP_DIR / "threshold.json", "w", encoding="utf-8") as f:
        json.dump(threshold_info, f, indent=2)

    # 6. Test Set Evaluation
    print("\n--- Evaluating Test Set (89 Normal + 781 Defective = 870 Images) ---")
    test_records = []
    test_scores = []
    test_labels = []
    test_heatmaps = []

    t_test_start = time.time()
    with torch.no_grad():
        for batch in loader_test:
            t0 = time.time()
            scores, heatmaps = model.predict(batch["image"])
            infer_ms = (time.time() - t0) * 1000.0 / len(scores)

            scores_np = scores.cpu().numpy()
            heatmaps_np = heatmaps.cpu().numpy()

            for b_idx in range(len(scores_np)):
                sc = float(scores_np[b_idx])
                lbl = int(batch["label"][b_idx])
                pred_bin = 1 if sc >= tau_95 else 0

                test_scores.append(sc)
                test_labels.append(lbl)
                test_heatmaps.append(heatmaps_np[b_idx])

                test_records.append({
                    "image_id": batch["image_id"][b_idx],
                    "original_filename": batch["original_filename"][b_idx],
                    "relative_path": batch["relative_path"][b_idx],
                    "ground_truth_class": batch["ground_truth_class"][b_idx],
                    "numeric_label": lbl,
                    "anomaly_score": round(sc, 5),
                    "calibrated_threshold": round(tau_95, 5),
                    "predicted_label": pred_bin,
                    "is_correct": bool(pred_bin == lbl),
                    "inference_time_ms": round(infer_ms, 2)
                })

    df_test_preds = pd.DataFrame(test_records)
    preds_csv_path = EXP_DIR / "predictions.csv"
    df_test_preds.to_csv(preds_csv_path, index=False)
    print(f"Saved test predictions ({len(df_test_preds)} rows) to {preds_csv_path}")

    # 7. Compute Metrics
    test_scores = np.array(test_scores)
    test_labels = np.array(test_labels)

    metrics = compute_evaluation_metrics(test_labels, test_scores, threshold=tau_95)
    curves_data = metrics.pop("curves") # separate for cleaner metrics.json

    metrics_path = EXP_DIR / "metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)

    print("\n================ METRICS SUMMARY ================")
    print(json.dumps(metrics, indent=2))
    print("=================================================")

    # 8. Plot Curves & Distributions
    # 8.1 ROC Curve
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.plot(curves_data["roc_fpr"], curves_data["roc_tpr"], color="darkorange", lw=2, label=f"PatchCore (AUROC = {metrics['auroc']*100:.2f}%)")
    ax.plot([0, 1], [0, 1], color="navy", lw=1.5, linestyle="--", label="Chance")
    ax.set_xlim([0.0, 1.0])
    ax.set_ylim([0.0, 1.05])
    ax.set_xlabel("False Positive Rate (1 - Specificity)")
    ax.set_ylabel("True Positive Rate (Recall / Sensitivity)")
    ax.set_title("Receiver Operating Characteristic (ROC) Curve")
    ax.legend(loc="lower right")
    ax.grid(True, linestyle="--", alpha=0.5)
    roc_fig_path = EXP_FIGURES / "roc_curve.png"
    plt.savefig(roc_fig_path, dpi=200, bbox_inches="tight")
    plt.close()

    # 8.2 Precision-Recall Curve
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.plot(curves_data["pr_recall"], curves_data["pr_precision"], color="crimson", lw=2, label=f"PatchCore (AP = {metrics['average_precision']*100:.2f}%)")
    ax.set_xlim([0.0, 1.0])
    ax.set_ylim([0.0, 1.05])
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("Precision-Recall (PR) Curve")
    ax.legend(loc="lower left")
    ax.grid(True, linestyle="--", alpha=0.5)
    pr_fig_path = EXP_FIGURES / "precision_recall_curve.png"
    plt.savefig(pr_fig_path, dpi=200, bbox_inches="tight")
    plt.close()

    # 8.3 Anomaly Score Distribution by Class
    scores_normal = df_test_preds[df_test_preds["numeric_label"] == 0]["anomaly_score"]
    scores_defective = df_test_preds[df_test_preds["numeric_label"] == 1]["anomaly_score"]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(scores_normal, bins=30, alpha=0.6, color="forestgreen", density=True, label=f"Normal Test (n={len(scores_normal)})")
    ax.hist(scores_defective, bins=40, alpha=0.6, color="crimson", density=True, label=f"Defective Test (n={len(scores_defective)})")
    ax.axvline(tau_95, color="black", linestyle="--", lw=2, label=f"Threshold tau = {tau_95:.3f}")
    ax.set_xlabel("PatchCore Anomaly Score (L2 Distance)")
    ax.set_ylabel("Probability Density")
    ax.set_title("Anomaly Score Distribution by Class (Test Set)")
    ax.legend()
    ax.grid(True, linestyle="--", alpha=0.5)
    dist_fig_path = EXP_FIGURES / "anomaly_score_distribution.png"
    plt.savefig(dist_fig_path, dpi=200, bbox_inches="tight")
    plt.close()

    # 8.4 Confusion Matrix
    conf_matrix = np.array([
        [metrics["confusion_matrix"]["true_negatives"], metrics["confusion_matrix"]["false_positives"]],
        [metrics["confusion_matrix"]["false_negatives"], metrics["confusion_matrix"]["true_positives"]]
    ])
    fig, ax = plt.subplots(figsize=(5, 4))
    im = ax.imshow(conf_matrix, cmap="Blues")
    ax.set_xticks([0, 1])
    ax.set_yticks([0, 1])
    ax.set_xticklabels(["Predicted Normal", "Predicted Defect"])
    ax.set_yticklabels(["Actual Normal", "Actual Defect"])
    for i in range(2):
        for j in range(2):
            ax.text(j, i, f"{conf_matrix[i, j]}", ha="center", va="center", color="white" if conf_matrix[i, j] > conf_matrix.max()/2 else "black", fontsize=12, fontweight="bold")
    ax.set_title(f"Confusion Matrix @ tau={tau_95:.3f}\nAccuracy: {metrics['accuracy']*100:.2f}% | F1: {metrics['f1_score']*100:.2f}%")
    plt.tight_layout()
    cm_fig_path = EXP_FIGURES / "confusion_matrix.png"
    plt.savefig(cm_fig_path, dpi=200, bbox_inches="tight")
    plt.close()

    # 9. Visual Inspection Panels (Section 18)
    print("\n--- Generating Representative Visual Test Panels ---")
    # Identify representative samples:
    # TP (True Positive): Defective correctly predicted defective
    df_tp = df_test_preds[(df_test_preds["numeric_label"] == 1) & (df_test_preds["predicted_label"] == 1)]
    # TN (True Negative): Normal correctly predicted normal
    df_tn = df_test_preds[(df_test_preds["numeric_label"] == 0) & (df_test_preds["predicted_label"] == 0)]
    # FP (False Positive): Normal wrongly predicted defective
    df_fp = df_test_preds[(df_test_preds["numeric_label"] == 0) & (df_test_preds["predicted_label"] == 1)]
    # FN (False Negative): Defective wrongly predicted normal
    df_fn = df_test_preds[(df_test_preds["numeric_label"] == 1) & (df_test_preds["predicted_label"] == 0)]

    selected_panels = []
    # 4 TPs: top 2 highest score, 2 median score
    if len(df_tp) >= 4:
        selected_panels.extend(df_tp.sort_values(by="anomaly_score", ascending=False).iloc[:2].to_dict("records"))
        selected_panels.extend(df_tp.sample(n=2, random_state=42).to_dict("records"))
    elif len(df_tp) > 0:
        selected_panels.extend(df_tp.to_dict("records"))

    # 4 TNs
    if len(df_tn) >= 4:
        selected_panels.extend(df_tn.sort_values(by="anomaly_score", ascending=True).iloc[:2].to_dict("records"))
        selected_panels.extend(df_tn.sample(n=2, random_state=42).to_dict("records"))
    elif len(df_tn) > 0:
        selected_panels.extend(df_tn.to_dict("records"))

    # FPs if any
    if len(df_fp) > 0:
        selected_panels.extend(df_fp.iloc[:min(3, len(df_fp))].to_dict("records"))

    # FNs if any
    if len(df_fn) > 0:
        selected_panels.extend(df_fn.iloc[:min(3, len(df_fn))].to_dict("records"))

    print(f"Rendering {len(selected_panels)} detailed visual inspection panels...")
    for idx, sample in enumerate(selected_panels):
        img_id = sample["image_id"]
        rel_path = sample["relative_path"]
        sc = sample["anomaly_score"]
        pred_bin = sample["predicted_label"]
        gt_lbl = sample["numeric_label"]
        gt_class = sample["ground_truth_class"]
        pred_class = "Defective" if pred_bin == 1 else "Normal"
        outcome = "TP" if (gt_lbl == 1 and pred_bin == 1) else ("TN" if (gt_lbl == 0 and pred_bin == 0) else ("FP" if (gt_lbl == 0 and pred_bin == 1) else "FN"))

        orig_img_path = BASE_DIR / rel_path
        orig_pil = Image.open(orig_img_path).convert("RGB")
        resized_pil = orig_pil.resize((256, 256), Image.Resampling.BILINEAR)

        # Retrieve heatmap for this sample
        sample_idx = df_test_preds[df_test_preds["image_id"] == img_id].index[0]
        hmap = test_heatmaps[sample_idx]

        # Normalize heatmap to [0, 1]
        hmap_norm = (hmap - hmap.min()) / (hmap.max() - hmap.min() + 1e-8)
        cmap = plt.get_cmap("jet")
        hmap_colored = cmap(hmap_norm)[:, :, :3] # [H, W, 3]

        # Overlay on 256x256 image
        resized_np = np.asarray(resized_pil, dtype=np.float32) / 255.0
        overlay = 0.55 * resized_np + 0.45 * hmap_colored
        overlay = np.clip(overlay, 0, 1)

        fig, axes = plt.subplots(1, 4, figsize=(16, 4))
        axes[0].imshow(orig_pil)
        axes[0].set_title(f"1. Original Image (512x512)\n{sample['original_filename']}", fontsize=9)
        axes[0].axis("off")

        axes[1].imshow(resized_pil)
        axes[1].set_title(f"2. Model Input (256x256)\nGT: {gt_class.upper()} (Class {gt_lbl})", fontsize=9)
        axes[1].axis("off")

        im_hm = axes[2].imshow(hmap, cmap="jet")
        axes[2].set_title(f"3. Anomaly Heatmap 2D\nScore: {sc:.4f} (tau={tau_95:.4f})", fontsize=9)
        axes[2].axis("off")
        fig.colorbar(im_hm, ax=axes[2], fraction=0.046, pad=0.04)

        axes[3].imshow(overlay)
        status_color = "green" if sample["is_correct"] else "red"
        axes[3].set_title(f"4. Heatmap Overlay\nOutcome: {outcome} ({pred_class})", fontsize=9, color=status_color, fontweight="bold")
        axes[3].axis("off")

        plt.tight_layout()
        panel_filename = f"panel_{idx+1:02d}_{outcome}_{img_id}.png"
        panel_save_path = OUT_VIS_DIR / panel_filename
        plt.savefig(panel_save_path, dpi=200, bbox_inches="tight")
        # Also save in experiment figures
        plt.savefig(EXP_FIGURES / panel_filename, dpi=200, bbox_inches="tight")
        plt.close()

    # 10. Generate Experiment Log and Visual Report
    total_time = time.time() - total_exp_start
    exp_log = [
        "# EXPERIMENT EXECUTION LOG: EXP001_PATCHCORE_ORIGINAL_BASELINE",
        f"**Date (UTC):** {time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime())}",
        f"**Experiment Directory:** `{EXP_DIR}`",
        f"**Total Run Time:** {total_time:.2f} seconds ({total_time/60:.2f} minutes)",
        "\n---",
        "## 1. Hardware & Runtime Environment",
        f"- **Device:** {env_info['device_name']} ({env_info['total_vram_gb']} GB VRAM)",
        f"- **PyTorch:** {env_info['torch_version']} (CUDA: {env_info['cuda_available']})",
        f"- **Peak VRAM Training:** {peak_vram_train:.1f} MB",
        "\n---",
        "## 2. Configuration & Protocol",
        f"- **Model:** PatchCore (WideResNet50-2, layers: layer2 + layer3)",
        f"- **Input Resolution:** 256 × 256",
        f"- **Target Coreset Anchors:** 5,000 vectors (Dimension: 1,536)",
        f"- **Coreset Projection:** Johnson-Lindenstrauss (128 dimensions)",
        f"- **Random Seed:** 42",
        f"- **Memory Bank Source:** `train.csv` (350 normal images only)",
        f"- **Threshold Calibration:** 95th Percentile of `validation.csv` (80 normal images)",
        f"- **Calibrated Threshold:** `tau = {tau_95:.5f}`",
        "\n---",
        "## 3. Quantitative Results (Image-Level Evaluation)",
        f"- **Image AUROC:** **{metrics['auroc']*100:.2f}%**",
        f"- **Average Precision (AP):** **{metrics['average_precision']*100:.2f}%**",
        f"- **Accuracy:** **{metrics['accuracy']*100:.2f}%**",
        f"- **Balanced Accuracy:** **{metrics['balanced_accuracy']*100:.2f}%**",
        f"- **Precision:** **{metrics['precision']*100:.2f}%**",
        f"- **Recall / Sensitivity:** **{metrics['recall_sensitivity']*100:.2f}%**",
        f"- **Specificity:** **{metrics['specificity']*100:.2f}%**",
        f"- **F1-Score:** **{metrics['f1_score']*100:.2f}%**",
        f"- **False Positive Rate (FPR):** **{metrics['false_positive_rate']*100:.2f}%**",
        f"- **False Negative Rate (FNR):** **{metrics['false_negative_rate']*100:.2f}%**",
        "\n### Confusion Matrix (Test Set: 89 Normal, 781 Defective)",
        f"- True Negatives (TN): `{metrics['confusion_matrix']['true_negatives']}`",
        f"- False Positives (FP): `{metrics['confusion_matrix']['false_positives']}`",
        f"- False Negatives (FN): `{metrics['confusion_matrix']['false_negatives']}`",
        f"- True Positives (TP): `{metrics['confusion_matrix']['true_positives']}`",
        "\n---",
        "## 4. Key Artifacts Generated",
        f"- Checkpoint: `{ckpt_path}`",
        f"- Predictions CSV: `{preds_csv_path}`",
        f"- Metrics JSON: `{metrics_path}`",
        f"- ROC Curve: `{roc_fig_path}`",
        f"- PR Curve: `{pr_fig_path}`",
        f"- Score Distribution: `{dist_fig_path}`",
        f"- Confusion Matrix Plot: `{cm_fig_path}`",
        f"- Visual Inspection Panels: `{OUT_VIS_DIR}`"
    ]
    with open(EXP_DIR / "experiment_log.md", "w", encoding="utf-8") as f:
        f.write("\n".join(exp_log))

    print(f"\nExperiment log written to {EXP_DIR / 'experiment_log.md'}")
    print(f"EXP001_PATCHCORE_ORIGINAL_BASELINE completed successfully in {total_time:.2f} seconds!")

if __name__ == "__main__":
    run_experiment()
