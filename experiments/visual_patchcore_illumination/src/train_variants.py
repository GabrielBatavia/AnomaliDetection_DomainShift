"""Training variants runner for controlled illumination ablation.

Implements matched memory-bank configurations:
- patchcore_original: Original normal training images only.
- patchcore_global: Original normal images + predefined global dark/bright variants.
- patchcore_spatial: Original normal images + predefined smooth spatial-gradient variants.

Ensures matched memory-bank capacity K across all configurations to avoid
confounding memory capacity with augmentation effect.
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Tuple
from PIL import Image

import torch
from run_patchcore import PatchCorePipeline
from generate_lighting import transform_image


def build_augmented_training_set(
    train_paths: List[Path],
    variant: str,
    temp_dir: Path,
    image_size: Tuple[int, int] = (256, 256),
) -> List[Path]:
    """Generates temporary augmented training images for global or spatial variants."""
    all_paths: List[Path] = list(train_paths)
    if variant == "patchcore_original":
        return all_paths

    variant_dir = temp_dir / variant
    variant_dir.mkdir(parents=True, exist_ok=True)

    if variant == "patchcore_global":
        # Global: dark_075 and bright_125
        for p in train_paths:
            img = Image.open(p).convert("RGB").resize(image_size, Image.BILINEAR)
            for cond in ["dark_075", "bright_125"]:
                trans = transform_image(img, cond)
                out_path = variant_dir / f"{p.stem}_{cond}.png"
                trans.save(out_path)
                all_paths.append(out_path)

    elif variant == "patchcore_spatial":
        # Spatial: horizontal spatial gradient
        for p in train_paths:
            img = Image.open(p).convert("RGB").resize(image_size, Image.BILINEAR)
            trans = transform_image(img, "spatial_gradient")
            out_path = variant_dir / f"{p.stem}_spatial_gradient.png"
            trans.save(out_path)
            all_paths.append(out_path)
    else:
        raise ValueError(f"Unknown variant: {variant}")

    return all_paths


def train_and_calibrate_variant(
    variant: str,
    train_paths: List[Path],
    val_items: List[Tuple[str, Path]],  # (image_id, path)
    target_capacity: int = 5000,
    backbone_name: str = "wide_resnet50_2",
    layers: Tuple[str, ...] = ("layer2", "layer3"),
    image_size: Tuple[int, int] = (256, 256),
    seed: int = 0,
    threshold_percentile: float = 95.0,
    device: str | None = None,
) -> Tuple[PatchCorePipeline, Dict[str, Any], List[Dict[str, Any]]]:
    """Train variant with strict capacity matching and calibrate threshold on normal validation."""
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        effective_train_paths = build_augmented_training_set(train_paths, variant, tmp_dir, image_size=image_size)

        pipeline = PatchCorePipeline(
            backbone_name=backbone_name,
            layers=layers,
            max_capacity=target_capacity,
            image_size=image_size,
            seed=seed,
            device=device,
        )

        fit_meta = pipeline.fit_from_images(
            effective_train_paths,
            batch_size=16,
            target_capacity=target_capacity,
        )

        # Calibrate threshold on unaugmented normal validation images ONLY
        threshold, val_scores = pipeline.calibrate_threshold_from_validation(
            val_items, percentile=threshold_percentile, batch_size=16
        )

        fit_meta["variant"] = variant
        fit_meta["calibrated_threshold"] = threshold
        fit_meta["effective_train_images"] = len(effective_train_paths)
        fit_meta["original_train_images"] = len(train_paths)
        return pipeline, fit_meta, val_scores
