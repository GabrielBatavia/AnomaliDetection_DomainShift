import pandas as pd
import numpy as np
from pathlib import Path
import hashlib
import torch

output_dir = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation")
ckpt_dir = output_dir / "checkpoints"
m_file = output_dir / "factorial_metrics_all.csv"
p_file = output_dir / "factorial_predictions_all.csv"

# 1. Audit Checkpoints
ckpts = sorted(ckpt_dir.glob("*.pt"))
print(f"Total Checkpoints Found: {len(ckpts)}")
ckpt_records = []
for cp in ckpts:
    sha256 = hashlib.sha256(cp.read_bytes()).hexdigest()
    d = torch.load(cp, map_location="cpu", weights_only=False)
    mb = d["memory_bank"]
    ckpt_records.append({
        "checkpoint": cp.name,
        "size_bytes": cp.stat().st_size,
        "sha256_prefix": sha256[:12],
        "mb_shape": str(list(mb.shape)),
        "mb_norm": float(torch.norm(mb).item()),
    })
df_ckpts = pd.DataFrame(ckpt_records)
print(df_ckpts.to_string())

# 2. Audit Factorial Metrics CSV
df_m = pd.read_csv(m_file)
print(f"\nFactorial Metrics Rows: {len(df_m)}")

# Check that all TP + FP + TN + FN match sample counts:
# Test set: 24 normal, 90 defect = 114 total
df_m["total_samples"] = df_m["tp"] + df_m["fp"] + df_m["tn"] + df_m["fn"]
df_m["normal_samples"] = df_m["fp"] + df_m["tn"]
df_m["defect_samples"] = df_m["tp"] + df_m["fn"]

assert (df_m["total_samples"] == 114).all(), "Total samples mismatch!"
assert (df_m["normal_samples"] == 24).all(), "Normal samples mismatch!"
assert (df_m["defect_samples"] == 90).all(), "Defect samples mismatch!"
print("Sample counts verified: exactly 24 normal, 90 defect (114 total) for every single evaluation row.")

# Check recall and fpr definitions
rec_calc = df_m["tp"] / df_m["defect_samples"]
fpr_calc = df_m["fp"] / df_m["normal_samples"]
diff_rec = np.max(np.abs(rec_calc - df_m["defect_recall"]))
diff_fpr = np.max(np.abs(fpr_calc - df_m["fpr"]))
print(f"Max difference in defect recall calculation: {diff_rec:.6e}")
print(f"Max difference in FPR calculation: {diff_fpr:.6e}")

# 3. Create Clean Verified Results Table for Supervisor
# We want a comprehensive verified summary across all configurations
verified_summary = df_m.groupby(["resolution", "variant", "condition"]).agg({
    "image_auroc": ["mean", "std"],
    "pixel_auroc": ["mean", "std"],
    "aupro_05": ["mean", "std"],
    "aupro_30": ["mean", "std"],
    "defect_recall": ["mean", "std"],
    "fpr": ["mean", "std"],
    "threshold": ["mean", "std"],
    "tp": ["mean"],
    "fp": ["mean"],
    "tn": ["mean"],
    "fn": ["mean"],
}).round(4)

# Flatten columns for CSV export
flat_cols = []
for c in verified_summary.columns:
    if c[1] == "":
        flat_cols.append(c[0])
    elif c[1] == "mean":
        flat_cols.append(f"{c[0]}_mean")
    else:
        flat_cols.append(f"{c[0]}_{c[1]}")
verified_summary.columns = flat_cols
verified_summary.reset_index(inplace=True)

csv_out = output_dir / "VERIFIED_RESULTS_TABLE.csv"
verified_summary.to_csv(csv_out, index=False)
print(f"\nSaved VERIFIED_RESULTS_TABLE.csv ({len(verified_summary)} rows)")
print(verified_summary[["resolution", "variant", "condition", "image_auroc_mean", "image_auroc_std", "pixel_auroc_mean", "aupro_05_mean", "defect_recall_mean", "fpr_mean"]].to_string())
