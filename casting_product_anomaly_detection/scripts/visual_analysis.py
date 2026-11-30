import os
import sys
import json
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
MANIFEST_PATH = BASE_DIR / "data" / "manifests" / "dataset_manifest.csv"
VIS_DIR = BASE_DIR / "outputs" / "visualizations" / "dataset_exploration"
DUP_CONTACT_DIR = BASE_DIR / "outputs" / "data_audit" / "duplicate_contact_sheets"

VIS_DIR.mkdir(parents=True, exist_ok=True)
DUP_CONTACT_DIR.mkdir(parents=True, exist_ok=True)

def run_visual_analysis():
    print("=== STARTING VISUAL DATASET ANALYSIS ===")
    if not MANIFEST_PATH.exists():
        print(f"Error: Manifest {MANIFEST_PATH} not found!")
        return

    df = pd.read_csv(MANIFEST_PATH)
    # Focus on casting_512x512
    df_512 = df[df["dataset_collection"] == "casting_512x512"].copy()
    print(f"Loaded {len(df_512)} records from casting_512x512.")

    df_ok = df_512[df_512["ground_truth_class"] == "normal"].copy()
    df_def = df_512[df_512["ground_truth_class"] == "defective"].copy()

    # Set random seed for reproducibility
    np.random.seed(42)

    # 1. Contact Sheet of 50 Representative Normal Images (5 rows x 10 cols)
    print("Generating 50-sample Normal contact sheet...")
    sample_ok = df_ok.sample(n=min(50, len(df_ok)), random_state=42).reset_index(drop=True)
    fig, axes = plt.subplots(5, 10, figsize=(20, 10))
    fig.suptitle("Contact Sheet: 50 Representative Normal (ok_front) Casting Impellers (512x512)", fontsize=16, fontweight='bold', y=0.98)
    for idx, ax in enumerate(axes.flat):
        if idx < len(sample_ok):
            row = sample_ok.iloc[idx]
            img_path = BASE_DIR / row["relative_path"]
            img = Image.open(img_path).convert("RGB")
            ax.imshow(img)
            ax.set_title(f"ID: {idx+1}\nMean:{row['mean_pixel_intensity']:.1f}", fontsize=8)
        ax.axis("off")
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    contact_ok_path = VIS_DIR / "contact_sheet_normal_50.png"
    plt.savefig(contact_ok_path, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"Saved: {contact_ok_path}")

    # 2. Contact Sheet of 50 Representative Defective Images (5 rows x 10 cols)
    print("Generating 50-sample Defective contact sheet...")
    sample_def = df_def.sample(n=min(50, len(df_def)), random_state=42).reset_index(drop=True)
    fig, axes = plt.subplots(5, 10, figsize=(20, 10))
    fig.suptitle("Contact Sheet: 50 Representative Defective (def_front) Casting Impellers (512x512)", fontsize=16, fontweight='bold', y=0.98)
    for idx, ax in enumerate(axes.flat):
        if idx < len(sample_def):
            row = sample_def.iloc[idx]
            img_path = BASE_DIR / row["relative_path"]
            img = Image.open(img_path).convert("RGB")
            ax.imshow(img)
            ax.set_title(f"ID: {idx+1}\nMean:{row['mean_pixel_intensity']:.1f}", fontsize=8)
        ax.axis("off")
    plt.tight_layout(rect=[0, 0, 1, 0.95])
    contact_def_path = VIS_DIR / "contact_sheet_defective_50.png"
    plt.savefig(contact_def_path, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"Saved: {contact_def_path}")

    # 3. Side-by-Side Normal vs Defective Comparison (8 pairs)
    print("Generating Side-by-Side Comparison...")
    pair_ok = df_ok.sample(n=8, random_state=101).reset_index(drop=True)
    pair_def = df_def.sample(n=8, random_state=202).reset_index(drop=True)
    fig, axes = plt.subplots(4, 4, figsize=(16, 16))
    fig.suptitle("Side-by-Side Visual Comparison: Normal (Left) vs Defective (Right) Casting Impellers", fontsize=16, fontweight='bold', y=0.99)
    for i in range(8):
        row_grid = i // 2
        col_pair = (i % 2) * 2
        ax_ok = axes[row_grid, col_pair]
        ax_def = axes[row_grid, col_pair + 1]

        r_ok = pair_ok.iloc[i]
        r_def = pair_def.iloc[i]

        img_ok = Image.open(BASE_DIR / r_ok["relative_path"]).convert("RGB")
        img_def = Image.open(BASE_DIR / r_def["relative_path"]).convert("RGB")

        ax_ok.imshow(img_ok)
        ax_ok.set_title(f"Pair {i+1} - Normal (ok_front)\n{r_ok['original_filename']}", fontsize=9, color="green")
        ax_ok.axis("off")

        ax_def.imshow(img_def)
        ax_def.set_title(f"Pair {i+1} - Defective (def_front)\n{r_def['original_filename']}", fontsize=9, color="red")
        ax_def.axis("off")

    plt.tight_layout(rect=[0, 0, 1, 0.97])
    side_path = VIS_DIR / "side_by_side_comparison.png"
    plt.savefig(side_path, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"Saved: {side_path}")

    # 4. Intensity, Brightness & Contrast Distributions
    print("Generating Pixel Intensity & Contrast Distributions...")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    
    # Histogram of mean brightness
    ax1.hist(df_ok["mean_pixel_intensity"], bins=30, alpha=0.6, color="forestgreen", label=f"Normal (n={len(df_ok)})", density=True)
    ax1.hist(df_def["mean_pixel_intensity"], bins=30, alpha=0.6, color="crimson", label=f"Defective (n={len(df_def)})", density=True)
    ax1.set_title("Distribution of Mean Pixel Intensity (Brightness)", fontsize=12, fontweight='bold')
    ax1.set_xlabel("Mean Pixel Intensity (0-255)")
    ax1.set_ylabel("Density")
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.legend()

    # Scatter plot: Mean Intensity vs Standard Deviation (Contrast)
    ax2.scatter(df_ok["mean_pixel_intensity"], df_ok["std_pixel_intensity"], alpha=0.5, color="forestgreen", s=25, label="Normal")
    ax2.scatter(df_def["mean_pixel_intensity"], df_def["std_pixel_intensity"], alpha=0.5, color="crimson", s=25, label="Defective")
    ax2.set_title("Brightness vs Contrast (Std Dev) Scatter", fontsize=12, fontweight='bold')
    ax2.set_xlabel("Mean Pixel Intensity")
    ax2.set_ylabel("Standard Deviation of Intensity")
    ax2.grid(True, linestyle="--", alpha=0.5)
    ax2.legend()

    plt.tight_layout()
    dist_path = VIS_DIR / "brightness_contrast_distributions.png"
    plt.savefig(dist_path, dpi=200, bbox_inches="tight")
    plt.close()
    print(f"Saved: {dist_path}")

    # 5. Near-duplicate contact sheets
    near_csv = BASE_DIR / "outputs" / "data_audit" / "near_duplicate_candidates.csv"
    if near_csv.exists():
        df_near = pd.read_csv(near_csv)
        print(f"Generating contact sheets for top near-duplicate candidates (total: {len(df_near)})...")
        top_candidates = df_near.sort_values(by="hamming_distance").head(12)
        if len(top_candidates) > 0:
            n_pairs = len(top_candidates)
            fig, axes = plt.subplots(n_pairs, 2, figsize=(8, 3 * n_pairs))
            if n_pairs == 1:
                axes = np.array([axes])
            fig.suptitle("Near-Duplicate Candidates in casting_512x512 (Perceptual Hash)", fontsize=14, fontweight='bold', y=0.99)
            for idx, (_, row) in enumerate(top_candidates.iterrows()):
                img1 = Image.open(BASE_DIR / row["path_1"]).convert("RGB")
                img2 = Image.open(BASE_DIR / row["path_2"]).convert("RGB")
                axes[idx, 0].imshow(img1)
                axes[idx, 0].set_title(f"Image 1: {row['image_id_1']} ({row['class_1']})", fontsize=8)
                axes[idx, 0].axis("off")

                axes[idx, 1].imshow(img2)
                axes[idx, 1].set_title(f"Image 2: {row['image_id_2']} ({row['class_2']})\nHamming Dist: {row['hamming_distance']}", fontsize=8)
                axes[idx, 1].axis("off")

            plt.tight_layout(rect=[0, 0, 1, 0.98])
            near_dup_path = DUP_CONTACT_DIR / "top_near_duplicates_contact_sheet.png"
            plt.savefig(near_dup_path, dpi=200, bbox_inches="tight")
            plt.close()
            print(f"Saved: {near_dup_path}")

    print("=== VISUAL ANALYSIS COMPLETE ===")

if __name__ == "__main__":
    run_visual_analysis()
