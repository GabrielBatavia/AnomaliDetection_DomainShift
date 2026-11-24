import pandas as pd
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt

output_dir = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation")
metrics_csv = output_dir / "ablation_metrics_all.csv"
preds_csv = output_dir / "ablation_predictions_all.csv"

df_metrics = pd.read_csv(metrics_csv)
df_preds = pd.read_csv(preds_csv)

print("=== OVERALL METRICS BY (RESOLUTION, VARIANT, CONDITION) ===")
summary = df_metrics.groupby(["resolution", "variant", "condition"]).agg({
    "image_auroc": ["mean", "std"],
    "defect_recall": ["mean", "std"],
    "fpr": ["mean", "std"],
    "pixel_auroc": ["mean", "std"],
    "aupro_05": ["mean", "std"],
    "aupro_30": ["mean", "std"],
}).round(4)
print(summary.to_string())

# Separate original condition table
print("\n=== ORIGINAL CONDITION COMPARISON ===")
df_orig = df_metrics[df_metrics["condition"] == "original"]
orig_summary = df_orig.groupby(["resolution", "variant"]).agg({
    "image_auroc": ["mean", "std"],
    "defect_recall": ["mean", "std"],
    "fpr": ["mean", "std"],
    "pixel_auroc": ["mean", "std"],
    "aupro_05": ["mean", "std"],
    "aupro_30": ["mean", "std"],
}).round(4)
print(orig_summary.to_string())

# Seed-by-seed breakdown
print("\n=== SEED-BY-SEED BREAKDOWN (ORIGINAL CONDITION) ===")
cols = ["resolution", "variant", "seed", "threshold", "image_auroc", "defect_recall", "fpr", "pixel_auroc", "aupro_05", "aupro_30"]
print(df_orig[cols].sort_values(["resolution", "variant", "seed"]).to_string(index=False))

# Stress test comparison
print("\n=== STRESS TEST SUMMARY ===")
stress_summary = df_metrics.groupby(["resolution", "variant", "condition"])[["image_auroc", "defect_recall", "fpr"]].mean().round(4)
print(stress_summary.to_string())
