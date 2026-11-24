"""Visualization engine for PatchCore illumination experiments.

Generates:
1. Multi-condition paired visual panels:
   - Normal sample: 4 conditions (original, dark_075, bright_125, spatial_gradient)
     displaying input image, continuous anomaly map, heatmap overlay, anomaly score, threshold, and binary decision.
   - Defective sample: 4 conditions displaying input image, anomaly map, heatmap overlay,
     ground-truth defect mask, anomaly score, threshold, and binary decision.
2. Distribution plots: boxplots / violin plots comparing score distributions across conditions
   for normal vs defective classes.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image


def overlay_heatmap_on_image(
    image: np.ndarray,
    anomaly_map: np.ndarray,
    alpha: float = 0.5,
    colormap: str = "jet",
) -> np.ndarray:
    """Overlay continuous anomaly map onto original image."""
    # Normalize anomaly map to [0, 1] for colormap
    map_min, map_max = anomaly_map.min(), anomaly_map.max()
    if map_max > map_min:
        norm_map = (anomaly_map - map_min) / (map_max - map_min)
    else:
        norm_map = np.zeros_like(anomaly_map)

    cmap = plt.get_cmap(colormap)
    heatmap_rgba = cmap(norm_map)  # (H, W, 4) in [0, 1]
    heatmap_rgb = (heatmap_rgba[:, :, :3] * 255).astype(np.uint8)

    # Ensure image is RGB uint8
    if image.ndim == 2:
        img_rgb = np.stack([image] * 3, axis=-1)
    else:
        img_rgb = image[:, :, :3]

    # Align spatial dimensions if image and anomaly map differ
    if img_rgb.shape[:2] != anomaly_map.shape[:2]:
        pil_img = Image.fromarray(img_rgb).resize((anomaly_map.shape[1], anomaly_map.shape[0]), Image.Resampling.BILINEAR)
        img_rgb = np.array(pil_img)

    overlay = (img_rgb * (1.0 - alpha) + heatmap_rgb * alpha).astype(np.uint8)
    return overlay


def plot_paired_sample_panel(
    sample_records: List[Dict[str, Any]],  # 4 conditions for one image_id
    threshold: float,
    output_path: str | Path,
    title_prefix: str = "Normal Sample",
    gt_mask: Optional[np.ndarray] = None,
):
    """Plot 4x3 panel: (condition) x [Input, Anomaly Map, Overlay] plus GT mask if defective."""
    conditions = ["original", "dark_075", "bright_125", "spatial_gradient"]
    rec_by_cond = {r["condition"]: r for r in sample_records}

    n_rows = len(conditions)
    n_cols = 4 if gt_mask is not None else 3
    fig, axes = plt.subplots(n_rows, n_cols, figsize=(4 * n_cols, 3.2 * n_rows))
    plt.subplots_adjust(hspace=0.3, wspace=0.2)

    for i, cond in enumerate(conditions):
        rec = rec_by_cond.get(cond)
        if rec is None:
            continue

        img_arr = np.array(Image.open(rec["image_path"]))
        score = rec["score"]
        pred_label = "ANOMALY (Reject)" if score > threshold else "NORMAL (Accept)"
        pred_color = "red" if score > threshold else "green"

        # Load or generate anomaly map
        if "anomaly_map_path" in rec and Path(rec["anomaly_map_path"]).exists():
            amap = np.load(rec["anomaly_map_path"])
        else:
            amap = np.zeros(img_arr.shape[:2], dtype=np.float32)

        overlay = overlay_heatmap_on_image(img_arr, amap)

        # Col 0: Input image
        ax_img = axes[i, 0] if n_rows > 1 else axes[0]
        ax_img.imshow(img_arr)
        ax_img.set_title(f"Input: {cond}\nScore: {score:.3f} | Thresh: {threshold:.3f}\nPred: {pred_label}", color=pred_color, fontsize=10)
        ax_img.axis("off")

        # Col 1: Anomaly Map
        ax_map = axes[i, 1] if n_rows > 1 else axes[1]
        im_map = ax_map.imshow(amap, cmap="jet")
        ax_map.set_title(f"Anomaly Map ({cond})", fontsize=10)
        ax_map.axis("off")
        fig.colorbar(im_map, ax=ax_map, fraction=0.046, pad=0.04)

        # Col 2: Heatmap Overlay
        ax_over = axes[i, 2] if n_rows > 1 else axes[2]
        ax_over.imshow(overlay)
        ax_over.set_title("Heatmap Overlay", fontsize=10)
        ax_over.axis("off")

        # Col 3: Ground Truth Mask (if defect)
        if gt_mask is not None:
            ax_gt = axes[i, 3] if n_rows > 1 else axes[3]
            aligned_gt = gt_mask
            if gt_mask.shape[:2] != amap.shape[:2]:
                aligned_gt = np.array(Image.fromarray(gt_mask).resize((amap.shape[1], amap.shape[0]), Image.Resampling.NEAREST))
            ax_gt.imshow(aligned_gt, cmap="gray")
            ax_gt.set_title("Ground Truth Mask", fontsize=10)
            ax_gt.axis("off")

    fig.suptitle(f"{title_prefix} — Paired Illumination Stress Test", fontsize=14, y=0.99)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_score_distributions(
    test_scores_df: pd.DataFrame,
    threshold: float,
    output_path: str | Path,
    category: str = "sheet_metal",
):
    """Plot boxplot and swarm/scatter of anomaly scores across conditions for normal vs defect."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), sharey=True)
    conditions = ["original", "dark_075", "bright_125", "spatial_gradient"]

    for idx, (label_val, label_name) in enumerate([(0, "Normal Objects (y=0)"), (1, "Defective Objects (y=1)")]):
        ax = axes[idx]
        subset = test_scores_df[test_scores_df["label"] == label_val]
        if subset.empty:
            ax.set_title(f"{label_name} (No samples)")
            continue

        data_to_plot = [subset[subset["condition"] == c]["score"].dropna().values for c in conditions]
        ax.boxplot(data_to_plot, tick_labels=conditions, patch_artist=True,
                   boxprops=dict(facecolor="lightblue" if label_val == 0 else "lightcoral", alpha=0.7))
        ax.axhline(threshold, color="darkred", linestyle="--", linewidth=1.5, label=f"Val Thresh ({threshold:.3f})")
        ax.set_title(f"{label_name} — Scores by Condition", fontsize=12)
        ax.set_ylabel("Anomaly Score (higher = more anomalous)")
        ax.grid(True, linestyle=":", alpha=0.6)
        ax.legend(loc="upper right")

    fig.suptitle(f"Anomaly Score Distribution under Illumination Shifts ({category})", fontsize=14)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
