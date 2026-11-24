import pandas as pd
import numpy as np
from pathlib import Path

output_dir = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation")
m_file = output_dir / "factorial_metrics_all.csv"
p_file = output_dir / "factorial_predictions_all.csv"

df_m = pd.read_csv(m_file)
df_p = pd.read_csv(p_file)

print(f"Total metrics rows: {len(df_m)}")
print(f"Total prediction rows: {len(df_p)}")

# Filter to Original condition
df_orig = df_m[df_m["condition"] == "original"]

# Define 2x2 Factorial Table for Original PatchCore
df_orig_model = df_orig[df_orig["variant"] == "original"].copy()

# Add Factorial Columns
def get_pixel_budget(res):
    w, h = map(int, res.split("x"))
    return "Low (65,536 px)" if (w * h) == 65536 else "High (262,144 px)"

def get_aspect_ratio(res):
    w, h = map(int, res.split("x"))
    return "Square (1:1 Squashed)" if w == h else "Rectangular (4:1 Preserved)"

df_orig_model["pixel_budget"] = df_orig_model["resolution"].apply(get_pixel_budget)
df_orig_model["aspect_ratio"] = df_orig_model["resolution"].apply(get_aspect_ratio)

print("\n=== 2x2 FACTORIAL MATRIX: ORIGINAL PATCHCORE (ORIGINAL TEST CONDITION) ===")
summary = df_orig_model.groupby(["pixel_budget", "aspect_ratio", "resolution"]).agg({
    "image_auroc": ["mean", "std"],
    "pixel_auroc": ["mean", "std"],
    "aupro_05": ["mean", "std"],
    "aupro_30": ["mean", "std"],
    "defect_recall": ["mean", "std"],
    "fpr": ["mean", "std"],
}).round(4)
print(summary.to_string())

# Two-way ANOVA style main effects and interaction
print("\n=== FACTORIAL MAIN EFFECTS AND INTERACTION ===")
means = df_orig_model.groupby(["pixel_budget", "aspect_ratio"])[["image_auroc", "pixel_auroc", "aupro_05"]].mean().round(4)
print("Cell Means:")
print(means)

# Marginal Means for Pixel Budget
print("\nMarginal Means: Pixel Budget")
print(df_orig_model.groupby("pixel_budget")[["image_auroc", "pixel_auroc", "aupro_05"]].mean().round(4))

# Marginal Means for Aspect Ratio
print("\nMarginal Means: Aspect Ratio")
print(df_orig_model.groupby("aspect_ratio")[["image_auroc", "pixel_auroc", "aupro_05"]].mean().round(4))

# Illumination Stress Tests breakdown for 512x128 and 512x512
print("\n=== ILLUMINATION STRESS TESTS FOR 512x128 AND 512x512 ===")
stress_new = df_m[df_m["resolution"].isin(["512x128", "512x512"])].groupby(["resolution", "condition"])[["image_auroc", "defect_recall", "fpr"]].mean().round(4)
print(stress_new)
