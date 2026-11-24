"""Deterministic paired synthetic illumination transformations.

Implements controlled illumination stress-test conditions:
- dark_075: intensity x 0.75, clipped to [0, 255]
- bright_125: intensity x 1.25, clipped to [0, 255]
- spatial_gradient: smooth horizontal ramp from 0.70 (left) to 1.30 (right), clipped
Preserves image dimensions, channels, geometry, and defect mask alignment.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, Tuple, Union
import numpy as np
from PIL import Image


def apply_dark_075(image: np.ndarray) -> np.ndarray:
    """Darken by factor of 0.75 with clipping to [0, 255]."""
    arr = image.astype(np.float32) * 0.75
    return np.clip(np.round(arr), 0, 255).astype(np.uint8)


def apply_bright_125(image: np.ndarray) -> np.ndarray:
    """Brighten by factor of 1.25 with clipping to [0, 255]."""
    arr = image.astype(np.float32) * 1.25
    return np.clip(np.round(arr), 0, 255).astype(np.uint8)


def apply_spatial_gradient(image: np.ndarray, gain_left: float = 0.70, gain_right: float = 1.30) -> np.ndarray:
    """Apply horizontal illumination gradient from gain_left to gain_right."""
    h, w = image.shape[:2]
    # Smooth linear ramp across width: shape (1, W) or (1, W, 1)
    ramp_1d = np.linspace(gain_left, gain_right, w, dtype=np.float32)
    if image.ndim == 2:
        # Grayscale (H, W)
        ramp = np.tile(ramp_1d, (h, 1))
    elif image.ndim == 3:
        # RGB / multi-channel (H, W, C)
        ramp = np.tile(ramp_1d, (h, 1))[:, :, np.newaxis]
    else:
        raise ValueError(f"Unsupported image shape: {image.shape}")

    arr = image.astype(np.float32) * ramp
    return np.clip(np.round(arr), 0, 255).astype(np.uint8)


def transform_image(
    image: Union[np.ndarray, Image.Image], condition: str
) -> Union[np.ndarray, Image.Image]:
    """Apply condition transform to a numpy array or PIL Image.
    
    Supported conditions: 'original', 'dark_075', 'bright_125', 'spatial_gradient'
    """
    is_pil = isinstance(image, Image.Image)
    if is_pil:
        arr = np.array(image)
    else:
        arr = np.array(image, copy=True)

    if condition == "original":
        out_arr = arr
    elif condition == "dark_075":
        out_arr = apply_dark_075(arr)
    elif condition == "bright_125":
        out_arr = apply_bright_125(arr)
    elif condition == "spatial_gradient":
        out_arr = apply_spatial_gradient(arr)
    else:
        raise ValueError(f"Unknown condition: '{condition}'. Supported: original, dark_075, bright_125, spatial_gradient")

    if is_pil:
        return Image.fromarray(out_arr)
    return out_arr


def batch_generate_pairs(
    input_dir: str | Path,
    output_base_dir: str | Path,
    extensions: Tuple[str, ...] = (".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff")
) -> Dict[str, int]:
    """Generates dark_075, bright_125, and spatial_gradient copies for all images in input_dir."""
    in_path = Path(input_dir)
    out_path = Path(output_base_dir)
    conditions = ["dark_075", "bright_125", "spatial_gradient"]

    for cond in conditions:
        (out_path / cond).mkdir(parents=True, exist_ok=True)

    counts = {cond: 0 for cond in conditions}
    for file_path in in_path.rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() in extensions:
            rel = file_path.relative_to(in_path)
            img = Image.open(file_path)
            for cond in conditions:
                trans = transform_image(img, cond)
                target_file = out_path / cond / rel
                target_file.parent.mkdir(parents=True, exist_ok=True)
                trans.save(target_file)
                counts[cond] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description="Generate paired synthetic illumination images")
    parser.add_argument("--input-dir", type=str, required=True, help="Input directory of original images")
    parser.add_argument("--output-dir", type=str, required=True, help="Output base directory for generated pairs")
    args = parser.parse_args()

    counts = batch_generate_pairs(args.input_dir, args.output_dir)
    print("Generation complete:", counts)


if __name__ == "__main__":
    main()
