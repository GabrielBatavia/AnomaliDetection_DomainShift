import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pathlib import Path
from PIL import Image

output_dir = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation")
maps_dir = output_dir / "anomaly_maps"
figures_dir = output_dir / "figures"
figures_dir.mkdir(parents=True, exist_ok=True)

dataset_root = Path("D:/Datasets/mvtec_ad2/sheet_metal")

# 1. Bar Chart Comparison of Key Metrics
df_metrics = pd.read_csv(output_dir / "ablation_metrics_all.csv")
df_orig = df_metrics[df_metrics["condition"] == "original"]
summary = df_orig.groupby(["resolution", "variant"]).agg({
    "image_auroc": ["mean", "std"],
    "pixel_auroc": ["mean", "std"],
    "aupro_05": ["mean", "std"],
    "aupro_30": ["mean", "std"],
    "defect_recall": ["mean", "std"],
    "fpr": ["mean", "std"],
})

fig, axes = plt.subplots(1, 3, figsize=(16, 5))

configs = ["256x256\nOriginal", "256x256\nSpatial", "1024x256\nOriginal", "1024x256\nSpatial"]
colors = ["#4C72B0", "#55A868", "#C44E52", "#8172B2"]

# Subplot 1: Image & Pixel AUROC
auc_img = [
    summary.loc[("256x256", "original"), ("image_auroc", "mean")],
    summary.loc[("256x256", "spatial"), ("image_auroc", "mean")],
    summary.loc[("1024x256", "original"), ("image_auroc", "mean")],
    summary.loc[("1024x256", "spatial"), ("image_auroc", "mean")],
]
auc_img_err = [
    summary.loc[("256x256", "original"), ("image_auroc", "std")],
    summary.loc[("256x256", "spatial"), ("image_auroc", "std")],
    summary.loc[("1024x256", "original"), ("image_auroc", "std")],
    summary.loc[("1024x256", "spatial"), ("image_auroc", "std")],
]

auc_px = [
    summary.loc[("256x256", "original"), ("pixel_auroc", "mean")],
    summary.loc[("256x256", "spatial"), ("pixel_auroc", "mean")],
    summary.loc[("1024x256", "original"), ("pixel_auroc", "mean")],
    summary.loc[("1024x256", "spatial"), ("pixel_auroc", "mean")],
]
auc_px_err = [
    summary.loc[("256x256", "original"), ("pixel_auroc", "std")],
    summary.loc[("256x256", "spatial"), ("pixel_auroc", "std")],
    summary.loc[("1024x256", "original"), ("pixel_auroc", "std")],
    summary.loc[("1024x256", "spatial"), ("pixel_auroc", "std")],
]

x = np.arange(len(configs))
width = 0.35
axes[0].bar(x - width/2, auc_img, width, yerr=auc_img_err, capsize=4, label="Image AUROC", color="#4C72B0", alpha=0.85)
axes[0].bar(x + width/2, auc_px, width, yerr=auc_px_err, capsize=4, label="Pixel AUROC", color="#55A868", alpha=0.85)
axes[0].set_ylabel("AUROC Score")
axes[0].set_title("Image & Pixel AUROC Comparison")
axes[0].set_xticks(x)
axes[0].set_xticklabels(configs)
axes[0].set_ylim(0.65, 0.95)
axes[0].grid(axis="y", linestyle="--", alpha=0.5)
axes[0].legend(loc="lower right")

# Subplot 2: AU-PRO Comparison
pro_05 = [
    summary.loc[("256x256", "original"), ("aupro_05", "mean")],
    summary.loc[("256x256", "spatial"), ("aupro_05", "mean")],
    summary.loc[("1024x256", "original"), ("aupro_05", "mean")],
    summary.loc[("1024x256", "spatial"), ("aupro_05", "mean")],
]
pro_05_err = [
    summary.loc[("256x256", "original"), ("aupro_05", "std")],
    summary.loc[("256x256", "spatial"), ("aupro_05", "std")],
    summary.loc[("1024x256", "original"), ("aupro_05", "std")],
    summary.loc[("1024x256", "spatial"), ("aupro_05", "std")],
]

pro_30 = [
    summary.loc[("256x256", "original"), ("aupro_30", "mean")],
    summary.loc[("256x256", "spatial"), ("aupro_30", "mean")],
    summary.loc[("1024x256", "original"), ("aupro_30", "mean")],
    summary.loc[("1024x256", "spatial"), ("aupro_30", "mean")],
]
pro_30_err = [
    summary.loc[("256x256", "original"), ("aupro_30", "std")],
    summary.loc[("256x256", "spatial"), ("aupro_30", "std")],
    summary.loc[("1024x256", "original"), ("aupro_30", "std")],
    summary.loc[("1024x256", "spatial"), ("aupro_30", "std")],
]

axes[1].bar(x - width/2, pro_05, width, yerr=pro_05_err, capsize=4, label="AU-PRO @ 0.05", color="#C44E52", alpha=0.85)
axes[1].bar(x + width/2, pro_30, width, yerr=pro_30_err, capsize=4, label="AU-PRO @ 0.30", color="#8172B2", alpha=0.85)
axes[1].set_ylabel("AU-PRO Score")
axes[1].set_title("AU-PRO Localization Comparison (Up to FPR Limit)")
axes[1].set_xticks(x)
axes[1].set_xticklabels(configs)
axes[1].set_ylim(0.0, 0.65)
axes[1].grid(axis="y", linestyle="--", alpha=0.5)
axes[1].legend(loc="upper left")

# Subplot 3: Recall and FPR at Calibrated Normal Validation Threshold
rec = [
    summary.loc[("256x256", "original"), ("defect_recall", "mean")] * 100,
    summary.loc[("256x256", "spatial"), ("defect_recall", "mean")] * 100,
    summary.loc[("1024x256", "original"), ("defect_recall", "mean")] * 100,
    summary.loc[("1024x256", "spatial"), ("defect_recall", "mean")] * 100,
]
rec_err = [
    summary.loc[("256x256", "original"), ("defect_recall", "std")] * 100,
    summary.loc[("256x256", "spatial"), ("defect_recall", "std")] * 100,
    summary.loc[("1024x256", "original"), ("defect_recall", "std")] * 100,
    summary.loc[("1024x256", "spatial"), ("defect_recall", "std")] * 100,
]

fpr_val = [
    summary.loc[("256x256", "original"), ("fpr", "mean")] * 100,
    summary.loc[("256x256", "spatial"), ("fpr", "mean")] * 100,
    summary.loc[("1024x256", "original"), ("fpr", "mean")] * 100,
    summary.loc[("1024x256", "spatial"), ("fpr", "mean")] * 100,
]
fpr_err = [
    summary.loc[("256x256", "original"), ("fpr", "std")] * 100,
    summary.loc[("256x256", "spatial"), ("fpr", "std")] * 100,
    summary.loc[("1024x256", "original"), ("fpr", "std")] * 100,
    summary.loc[("1024x256", "spatial"), ("fpr", "std")] * 100,
]

axes[2].bar(x - width/2, rec, width, yerr=rec_err, capsize=4, label="Defect Recall (%)", color="#CCB974", alpha=0.85)
axes[2].bar(x + width/2, fpr_val, width, yerr=fpr_err, capsize=4, label="False Positive Rate (%)", color="#64B5CD", alpha=0.85)
axes[2].set_ylabel("Percentage (%)")
axes[2].set_title("Recall vs FPR at Validation P95 Threshold")
axes[2].set_xticks(x)
axes[2].set_xticklabels(configs)
axes[2].set_ylim(0.0, 60.0)
axes[2].grid(axis="y", linestyle="--", alpha=0.5)
axes[2].legend(loc="upper left")

plt.tight_layout()
fig.savefig(figures_dir / "aspect_ratio_metric_comparison.png", dpi=200)
plt.close(fig)
print("Saved aspect_ratio_metric_comparison.png")

# 2. Anomaly Map Visual Case Studies
# We compare:
# - Original Image
# - Ground Truth Mask
# - 256x256 Original Map
# - 256x256 Spatial Map
# - 1024x256 Original Map
# - 1024x256 Spatial Map

cases = [
    ("bad_013_shift_3", "test_public/bad/013_shift_3.png", "test_public/ground_truth/bad/013_shift_3_mask.png", "Defect under Shift 3 Lighting"),
    ("bad_012_regular", "test_public/bad/012_regular.png", "test_public/ground_truth/bad/012_regular_mask.png", "Defect under Regular Lighting"),
    ("good_002_shift_2", "test_public/good/002_shift_2.png", None, "Normal Sheet under Shift 2 Lighting"),
    ("good_002_regular", "test_public/good/002_regular.png", None, "Normal Sheet under Regular Lighting"),
]

fig, axes = plt.subplots(len(cases), 6, figsize=(22, 3.2 * len(cases)))

for row_idx, (img_id, rel_img, rel_mask, title_label) in enumerate(cases):
    img_p = dataset_root / rel_img
    img = Image.open(img_p).convert("RGB")
    
    # 1. Input image
    axes[row_idx, 0].imshow(img)
    axes[row_idx, 0].set_title(f"{img_id}\n({title_label})", fontsize=10)
    axes[row_idx, 0].axis("off")
    
    # 2. GT Mask
    if rel_mask:
        mask_p = dataset_root / rel_mask
        mask = Image.open(mask_p).convert("L")
        axes[row_idx, 1].imshow(mask, cmap="gray")
        axes[row_idx, 1].set_title("Ground Truth Mask", fontsize=10)
    else:
        axes[row_idx, 1].imshow(np.zeros((img.height, img.width), dtype=np.uint8), cmap="gray")
        axes[row_idx, 1].set_title("Normal (No Defect)", fontsize=10)
    axes[row_idx, 1].axis("off")
    
    # 3. 256x256 Original
    m_256_orig = np.load(maps_dir / f"256x256_original_{img_id}.npy")
    axes[row_idx, 2].imshow(m_256_orig, cmap="jet")
    axes[row_idx, 2].set_title(f"256x256 Original\n(max: {m_256_orig.max():.1f})", fontsize=10)
    axes[row_idx, 2].axis("off")
    
    # 4. 256x256 Spatial
    m_256_spat = np.load(maps_dir / f"256x256_spatial_{img_id}.npy")
    axes[row_idx, 3].imshow(m_256_spat, cmap="jet")
    axes[row_idx, 3].set_title(f"256x256 Spatial\n(max: {m_256_spat.max():.1f})", fontsize=10)
    axes[row_idx, 3].axis("off")
    
    # 5. 1024x256 Original
    m_1024_orig = np.load(maps_dir / f"1024x256_original_{img_id}.npy")
    axes[row_idx, 4].imshow(m_1024_orig, cmap="jet")
    axes[row_idx, 4].set_title(f"1024x256 Original\n(max: {m_1024_orig.max():.1f})", fontsize=10)
    axes[row_idx, 4].axis("off")
    
    # 6. 1024x256 Spatial
    m_1024_spat = np.load(maps_dir / f"1024x256_spatial_{img_id}.npy")
    axes[row_idx, 5].imshow(m_1024_spat, cmap="jet")
    axes[row_idx, 5].set_title(f"1024x256 Spatial\n(max: {m_1024_spat.max():.1f})", fontsize=10)
    axes[row_idx, 5].axis("off")

plt.tight_layout()
fig.savefig(figures_dir / "case_studies_aspect_ratio.png", dpi=200)
plt.close(fig)
print("Saved case_studies_aspect_ratio.png")
