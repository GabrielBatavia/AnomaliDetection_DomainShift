"""Unit tests for synthetic illumination transformations."""

import sys
from pathlib import Path
import numpy as np
from PIL import Image
import pytest

# Add src to sys.path
SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from generate_lighting import apply_dark_075, apply_bright_125, apply_spatial_gradient, transform_image


def test_lighting_deterministic_rgb():
    np.random.seed(42)
    img = np.random.randint(0, 256, (128, 128, 3), dtype=np.uint8)

    dark1 = apply_dark_075(img)
    dark2 = apply_dark_075(img)
    np.testing.assert_array_equal(dark1, dark2)

    bright1 = apply_bright_125(img)
    bright2 = apply_bright_125(img)
    np.testing.assert_array_equal(bright1, bright2)

    grad1 = apply_spatial_gradient(img)
    grad2 = apply_spatial_gradient(img)
    np.testing.assert_array_equal(grad1, grad2)


def test_lighting_grayscale_and_dimensions():
    gray = np.full((64, 64), 100, dtype=np.uint8)
    dark_gray = apply_dark_075(gray)
    bright_gray = apply_bright_125(gray)
    grad_gray = apply_spatial_gradient(gray)

    assert dark_gray.shape == (64, 64)
    assert bright_gray.shape == (64, 64)
    assert grad_gray.shape == (64, 64)
    assert dark_gray.dtype == np.uint8
    assert bright_gray.dtype == np.uint8
    assert grad_gray.dtype == np.uint8

    # Check intensity math
    assert np.all(dark_gray == 75)
    assert np.all(bright_gray == 125)
    # Check gradient slopes from left to right
    assert grad_gray[:, 0].mean() < grad_gray[:, -1].mean()


def test_lighting_clipping():
    bright = np.full((32, 32, 3), 240, dtype=np.uint8)
    brightened = apply_bright_125(bright)
    # 240 * 1.25 = 300 -> must clip to 255
    assert np.all(brightened <= 255)
    assert np.all(brightened == 255)


def test_pil_support():
    pil_img = Image.new("RGB", (64, 64), color=(100, 150, 200))
    out = transform_image(pil_img, "dark_075")
    assert isinstance(out, Image.Image)
    assert out.size == (64, 64)
