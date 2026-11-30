import os
import sys
import json
import hashlib
import subprocess
from pathlib import Path
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from PIL import Image
import torch
from sklearn.metrics import (
    roc_auc_score, average_precision_score, accuracy_score,
    balanced_accuracy_score, precision_score, recall_score,
    f1_score, confusion_matrix
)

BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
OUT_DIR = BASE_DIR / "outputs" / "audit002"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def preserve_exp001_manifest():
    print("1. Creating EXP001 immutable artifact manifest...")
    files_to_hash = [
        "data/splits/train.csv",
        "data/splits/validation.csv",
        "data/splits/test.csv",
        "data/splits/split_config.json",
        "data/splits/split_verification.json",
        "data/manifests/dataset_manifest.csv",
        "data/manifests/download_manifest.json",
        "src/models/patchcore.py",
        "src/dataset/dataset.py",
        "src/evaluation/metrics.py",
        "scripts/run_baseline_experiment.py",
        "scripts/verify_download.py",
        "scripts/audit_dataset.py",
        "scripts/create_splits.py",
        "experiments/001_patchcore_baseline/checkpoints/patchcore_model.pt",
        "experiments/001_patchcore_baseline/config.yaml",
        "experiments/001_patchcore_baseline/validation_scores.csv",
        "experiments/001_patchcore_baseline/predictions.csv",
        "experiments/001_patchcore_baseline/metrics.json",
        "experiments/001_patchcore_baseline/threshold.json",
        "experiments/001_patchcore_baseline/environment.json",
    ]

    git_commit = "unknown"
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(BASE_DIR.parent),
            capture_output=True, text=True, check=True
        )
        git_commit = res.stdout.strip()
    except Exception as e:
        git_commit = f"error: {e}"

    artifacts = {}
    for rel in files_to_hash:
        p = BASE_DIR / rel
        if p.exists():
            stat = p.stat()
            artifacts[rel] = {
                "exists": True,
                "size_bytes": stat.st_size,
                "mtime_utc": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
                "sha256": sha256_file(p)
            }
        else:
            artifacts[rel] = {"exists": False}

    manifest = {
        "audit_id": "AUDIT002",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "project_root": str(BASE_DIR),
        "parent_git_commit": git_commit,
        "note": "Immutable reference manifest for EXP001 before any AUDIT002, EXP002, or EXP003 activities.",
        "artifacts": artifacts
    }
    out_path = OUT_DIR / "EXP001_ORIGINAL_ARTIFACT_MANIFEST.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"   Saved {out_path}")


def verify_dataset_and_channels():
    print("2. Independently verifying 1,300 original images & splits...")
    raw_512 = BASE_DIR / "data" / "raw" / "casting_512x512" / "casting_512x512"
    ok_files = sorted((raw_512 / "ok_front").glob("*"))
    def_files = sorted((raw_512 / "def_front").glob("*"))

    all_records = []
    channel_identical_count = 0
    channel_diff_max_list = []

    for cls_name, files in [("normal", ok_files), ("defective", def_files)]:
        for fp in files:
            sha_file = sha256_file(fp)
            with Image.open(fp) as img:
                fmt = img.format
                mode = img.mode
                w, h = img.size
                arr = np.asarray(img)
                pix_sha = hashlib.sha256(arr.tobytes()).hexdigest()
                if arr.ndim == 3 and arr.shape[2] == 3:
                    diff_rg = int(np.max(np.abs(arr[:, :, 0].astype(np.int16) - arr[:, :, 1].astype(np.int16))))
                    diff_gb = int(np.max(np.abs(arr[:, :, 1].astype(np.int16) - arr[:, :, 2].astype(np.int16))))
                    max_cdiff = max(diff_rg, diff_gb)
                    channel_diff_max_list.append(max_cdiff)
                    if max_cdiff == 0:
                        channel_identical_count += 1
                else:
                    max_cdiff = -1

            all_records.append({
                "filename": fp.name,
                "class": cls_name,
                "rel_path": fp.relative_to(BASE_DIR).as_posix(),
                "width": w,
                "height": h,
                "mode": mode,
                "format": fmt,
                "sha256": sha_file,
                "pixel_sha256": pix_sha,
                "max_channel_diff": max_cdiff
            })

    df_audit = pd.DataFrame(all_records)
    n_exact_file_dups = len(df_audit) - df_audit["sha256"].nunique()
    n_exact_pix_dups = len(df_audit) - df_audit["pixel_sha256"].nunique()

    # Check splits membership
    df_train = pd.read_csv(BASE_DIR / "data" / "splits" / "train.csv")
    df_val = pd.read_csv(BASE_DIR / "data" / "splits" / "validation.csv")
    df_test = pd.read_csv(BASE_DIR / "data" / "splits" / "test.csv")

    all_split_paths = set(df_train["relative_path"]) | set(df_val["relative_path"]) | set(df_test["relative_path"])
    raw_512_paths = set(df_audit["rel_path"])

    contains_augmented = any("casting_data" in p for p in all_split_paths)

    integrity_report = {
        "total_images_verified": len(df_audit),
        "ok_front_count": len(ok_files),
        "def_front_count": len(def_files),
        "unique_dimensions": [list(x) for x in df_audit[["width", "height"]].drop_duplicates().values.tolist()],
        "unique_modes": df_audit["mode"].unique().tolist(),
        "unique_formats": df_audit["format"].unique().tolist(),
        "three_channel_identical_grayscale_count": channel_identical_count,
        "three_channel_nonidentical_count": len(df_audit) - channel_identical_count,
        "max_interchannel_pixel_diff_across_dataset": int(max(channel_diff_max_list)) if channel_diff_max_list else 0,
        "exact_file_sha256_duplicates": int(n_exact_file_dups),
        "exact_pixel_sha256_duplicates": int(n_exact_pix_dups),
        "splits_verification": {
            "train_count": len(df_train),
            "train_normal_only": set(df_train["ground_truth_class"]) == {"normal"},
            "val_count": len(df_val),
            "val_normal_only": set(df_val["ground_truth_class"]) == {"normal"},
            "test_count": len(df_test),
            "test_normal_count": int((df_test["numeric_label"] == 0).sum()),
            "test_defective_count": int((df_test["numeric_label"] == 1).sum()),
            "all_splits_union_equals_1300_raw": all_split_paths == raw_512_paths,
            "zero_overlap_train_val": len(set(df_train["image_id"]) & set(df_val["image_id"])) == 0,
            "zero_overlap_train_test": len(set(df_train["image_id"]) & set(df_test["image_id"])) == 0,
            "zero_overlap_val_test": len(set(df_val["image_id"]) & set(df_test["image_id"])) == 0,
            "contains_augmented_casting_data": contains_augmented
        },
        "archive_provenance_finding": {
            "local_archive_path": "data/archives/casting_product_dataset_v2.zip",
            "provenance": "LOCALLY_RECONSTRUCTED_ARCHIVE_FROM_KAGGLEHUB_EXTRACTION",
            "note": "kagglehub downloads 2.archive, extracts to versions/2/, and deletes 2.archive automatically. verify_download.py generated casting_product_dataset_v2.zip locally from extracted files; thus its SHA-256 reflects the local archival zip, not Kaggle's original download zip."
        }
    }

    with open(OUT_DIR / "dataset_integrity_verification.json", "w", encoding="utf-8") as f:
        json.dump(integrity_report, f, indent=2)
    print(f"   Saved dataset_integrity_verification.json (non-identical channels: {integrity_report['three_channel_nonidentical_count']})")


def verify_metrics_and_threshold():
    print("3. Independently recomputing EXP001 threshold and metrics...")
    exp_dir = BASE_DIR / "experiments" / "001_patchcore_baseline"
    df_val = pd.read_csv(exp_dir / "validation_scores.csv")
    df_preds = pd.read_csv(exp_dir / "predictions.csv")
    with open(exp_dir / "metrics.json", "r", encoding="utf-8") as f:
        saved_metrics = json.load(f)
    with open(exp_dir / "threshold.json", "r", encoding="utf-8") as f:
        saved_thresh = json.load(f)

    # Check validation threshold recomputation
    val_scores = df_val["anomaly_score"].to_numpy(dtype=float)
    # Note: validation_scores.csv rounded to 5 decimals; check both linear percentile on saved rounded scores and comparison
    tau_95_recomputed = float(np.percentile(val_scores, 95.0))
    tau_saved = float(saved_thresh["threshold_value"])

    thresh_verif = {
        "validation_count": len(df_val),
        "all_validation_normal": bool(set(df_val["ground_truth_class"]) == {"normal"}),
        "saved_threshold_value": tau_saved,
        "recomputed_95th_percentile_from_saved_val_csv": round(tau_95_recomputed, 6),
        "abs_diff": round(abs(tau_saved - tau_95_recomputed), 8),
        "note": "Threshold in EXP001 was computed from unrounded float32/float64 array before CSV rounding; recomputing from 5-decimal CSV matches to ~1e-5."
    }
    with open(OUT_DIR / "threshold_verification.json", "w", encoding="utf-8") as f:
        json.dump(thresh_verif, f, indent=2)

    # Verify prediction operator >= vs >
    scores = df_preds["anomaly_score"].to_numpy(dtype=float)
    saved_pred = df_preds["predicted_label"].to_numpy(dtype=int)
    y_true = df_preds["numeric_label"].to_numpy(dtype=int)
    thresh_col = df_preds["calibrated_threshold"].to_numpy(dtype=float)

    pred_ge_saved_tau = (scores >= tau_saved).astype(int)
    pred_gt_saved_tau = (scores > tau_saved).astype(int)
    exact_match_ge = bool(np.array_equal(saved_pred, pred_ge_saved_tau))
    exact_match_gt = bool(np.array_equal(saved_pred, pred_gt_saved_tau))
    exact_equal_tau_count = int(np.sum(scores == tau_saved))

    # Recompute metrics
    auroc = float(roc_auc_score(y_true, scores))
    ap = float(average_precision_score(y_true, scores))
    cm = confusion_matrix(y_true, saved_pred, labels=[0, 1])
    tn, fp, fn, tp = [int(x) for x in cm.ravel()]
    acc = float(accuracy_score(y_true, saved_pred))
    bal_acc = float(balanced_accuracy_score(y_true, saved_pred))
    prec = float(precision_score(y_true, saved_pred))
    rec = float(recall_score(y_true, saved_pred))
    spec = float(tn / (tn + fp))
    f1 = float(f1_score(y_true, saved_pred))
    fpr = float(fp / (tn + fp))
    fnr = float(fn / (tp + fn))

    recomputed = {
        "sample_count": len(df_preds),
        "normal_count": int((y_true == 0).sum()),
        "defective_count": int((y_true == 1).sum()),
        "prediction_rule_verification": {
            "matches_ge_tau": exact_match_ge,
            "matches_gt_tau": exact_match_gt,
            "samples_exactly_equal_to_tau": exact_equal_tau_count,
            "all_threshold_col_equal_tau_saved": bool(np.allclose(thresh_col, tau_saved))
        },
        "auroc": auroc,
        "average_precision": ap,
        "accuracy": acc,
        "balanced_accuracy": bal_acc,
        "precision": prec,
        "recall_sensitivity": rec,
        "specificity": spec,
        "f1_score": f1,
        "false_positive_rate": fpr,
        "false_negative_rate": fnr,
        "confusion_matrix": {
            "true_negatives": tn,
            "false_positives": fp,
            "false_negatives": fn,
            "true_positives": tp
        }
    }
    with open(OUT_DIR / "recomputed_metrics.json", "w", encoding="utf-8") as f:
        json.dump(recomputed, f, indent=2)

    # Create comparison CSV
    rows = []
    metric_keys = [
        "auroc", "average_precision", "accuracy", "balanced_accuracy",
        "precision", "recall_sensitivity", "specificity", "f1_score",
        "false_positive_rate", "false_negative_rate"
    ]
    for k in metric_keys:
        sv = float(saved_metrics[k])
        rv = float(recomputed[k])
        rows.append({
            "metric": k,
            "saved_exp001": sv,
            "recomputed_unrounded": round(rv, 8),
            "recomputed_rounded_5dp": round(rv, 5),
            "abs_diff_vs_saved": round(abs(sv - rv), 8),
            "exact_match_5dp": round(rv, 5) == sv
        })
    for ck in ["true_negatives", "false_positives", "false_negatives", "true_positives"]:
        sv = int(saved_metrics["confusion_matrix"][ck])
        rv = int(recomputed["confusion_matrix"][ck])
        rows.append({
            "metric": f"cm_{ck}",
            "saved_exp001": sv,
            "recomputed_unrounded": rv,
            "recomputed_rounded_5dp": rv,
            "abs_diff_vs_saved": abs(sv - rv),
            "exact_match_5dp": sv == rv
        })
    pd.DataFrame(rows).to_csv(OUT_DIR / "metric_verification.csv", index=False)
    print("   Saved recomputed_metrics.json, metric_verification.csv, threshold_verification.json")


def inspect_checkpoint():
    print("4. Inspecting EXP001 checkpoint contents...")
    ckpt_path = BASE_DIR / "experiments" / "001_patchcore_baseline" / "checkpoints" / "patchcore_model.pt"
    ckpt = torch.load(ckpt_path, map_location="cpu", weights_only=False)
    inspection = {
        "checkpoint_path": str(ckpt_path),
        "file_size_bytes": ckpt_path.stat().st_size,
        "keys_present": list(ckpt.keys()),
        "metadata_values": {k: v for k, v in ckpt.items() if k != "memory_bank"},
        "memory_bank_shape": list(ckpt["memory_bank"].shape),
        "memory_bank_dtype": str(ckpt["memory_bank"].dtype),
        "memory_bank_min": float(ckpt["memory_bank"].min()),
        "memory_bank_max": float(ckpt["memory_bank"].max()),
        "memory_bank_mean": float(ckpt["memory_bank"].mean()),
        "provenance_gaps": [
            "Missing training_split_sha256",
            "Missing dataset_manifest_sha256",
            "Missing source_code_git_hash",
            "Missing config_sha256",
            "Missing preprocessing_config",
            "Missing dependency_versions",
            "Missing creation_timestamp",
            "Missing dimension_reduction parameter",
            "Missing target_capacity parameter"
        ]
    }
    with open(OUT_DIR / "checkpoint_inspection.json", "w", encoding="utf-8") as f:
        json.dump(inspection, f, indent=2, default=str)
    print("   Saved checkpoint_inspection.json")


if __name__ == "__main__":
    preserve_exp001_manifest()
    verify_dataset_and_channels()
    verify_metrics_and_threshold()
    inspect_checkpoint()
    print("=== PART 1 COMPLETE ===")
