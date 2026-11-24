import pandas as pd
import numpy as np
from pathlib import Path
import matplotlib.pyplot as plt

output_dir = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation")
figures_dir = output_dir / "figures"
figures_dir.mkdir(parents=True, exist_ok=True)

df_m = pd.read_csv(output_dir / "factorial_metrics_all.csv")

print("=== PAIRED ILLUMINATION STRESS TEST COMPARISON ===")
stress_table = df_m.groupby(["resolution", "variant", "condition"]).agg({
    "image_auroc": ["mean", "std"],
    "defect_recall": ["mean", "std"],
    "fpr": ["mean", "std"],
    "tp": ["mean"],
    "fp": ["mean"],
    "tn": ["mean"],
    "fn": ["mean"],
}).round(4)
print(stress_table.to_string())

# Save stress table to CSV
stress_table.to_csv(output_dir / "paired_illumination_stress_summary.csv")
print("Saved paired_illumination_stress_summary.csv")

# Generate 2x2 Factorial Plot: Aspect Ratio vs Pixel Budget
fig, axes = plt.subplots(1, 3, figsize=(16, 5))

# Filter to Original PatchCore under Original Condition
df_orig = df_m[(df_m["variant"] == "original") & (df_m["condition"] == "original")].copy()

# Cell order:
# 1. 256x256 (Low Budget, Square)
# 2. 512x128 (Low Budget, 4:1)
# 3. 512x512 (High Budget, Square)
# 4. 1024x256 (High Budget, 4:1)

configs = [
    ("256x256", "Low Budget (64k)\nSquare (1:1)"),
    ("512x128", "Low Budget (64k)\nRect (4:1)"),
    ("512x512", "High Budget (262k)\nSquare (1:1)"),
    ("1024x256", "High Budget (262k)\nRect (4:1)"),
]

colors = ["#4C72B0", "#55A868", "#C44E52", "#8172B2"]

# Panel 1: Image AUROC
img_means = [df_orig[df_orig["resolution"] == r]["image_auroc"].mean() for r, _ in configs]
img_stds = [df_orig[df_orig["resolution"] == r]["image_auroc"].std() for r, _ in configs]
labels = [l for _, l in configs]

x = np.arange(len(configs))
axes[0].bar(x, img_means, yerr=img_stds, capsize=5, color=colors, alpha=0.85)
axes[0].set_ylabel("Image AUROC")
axes[0].set_title("Factorial Image AUROC\n(Sample-Level Detection)")
axes[0].set_xticks(x)
axes[0].set_xticklabels(labels, fontsize=9)
axes[0].set_ylim(0.65, 0.95)
axes[0].grid(axis="y", linestyle="--", alpha=0.5)
for i, v in enumerate(img_means):
    axes[0].text(i, v + 0.015, f"{v:.4f}", ha="center", fontsize=9, fontweight="bold")

# Panel 2: Pixel AUROC
px_means = [df_orig[df_orig["resolution"] == r]["pixel_auroc"].mean() for r, _ in configs]
px_stds = [df_orig[df_orig["resolution"] == r]["pixel_auroc"].std() for r, _ in configs]
axes[1].bar(x, px_means, yerr=px_stds, capsize=5, color=colors, alpha=0.85)
axes[1].set_ylabel("Pixel AUROC")
axes[1].set_title("Factorial Pixel AUROC\n(Pixel-Level Localization)")
axes[1].set_xticks(x)
axes[1].set_xticklabels(labels, fontsize=9)
axes[1].set_ylim(0.65, 0.90)
axes[1].grid(axis="y", linestyle="--", alpha=0.5)
for i, v in enumerate(px_means):
    axes[1].text(i, v + 0.012, f"{v:.4f}", ha="center", fontsize=9, fontweight="bold")

# Panel 3: AU-PRO@0.05
pro_means = [df_orig[df_orig["resolution"] == r]["aupro_05"].mean() for r, _ in configs]
pro_stds = [df_orig[df_orig["resolution"] == r]["aupro_05"].std() for r, _ in configs]
axes[2].bar(x, pro_means, yerr=pro_stds, capsize=5, color=colors, alpha=0.85)
axes[2].set_ylabel("AU-PRO @ 0.05")
axes[2].set_title("Factorial AU-PRO @ 0.05\n(Per-Region Overlap Fidelity)")
axes[2].set_xticks(x)
axes[2].set_xticklabels(labels, fontsize=9)
axes[2].set_ylim(0.0, 0.35)
axes[2].grid(axis="y", linestyle="--", alpha=0.5)
for i, v in enumerate(pro_means):
    axes[2].text(i, v + 0.012, f"{v:.4f}", ha="center", fontsize=9, fontweight="bold")

plt.tight_layout()
fig.savefig(figures_dir / "disentangled_factorial_comparison.png", dpi=200)
plt.close(fig)
print("Saved disentangled_factorial_comparison.png")
