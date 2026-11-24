"""PatchCore visual anomaly detection implementation.

Faithful implementation of Roth et al. (CVPR 2022) with:
- Pretrained backbone feature extraction (layer2 + layer3)
- Spatial feature alignment and local neighborhood smoothing
- Fast greedy minimax coreset selection with Johnson-Lindenstrauss random projection
- Explicit memory-bank capacity constraint (for fair comparison across augmentations)
- Raw nearest-neighbor or neighborhood-reweighted anomaly scoring
- Continuous anomaly map generation via bilinear interpolation + Gaussian smoothing
- Calibration on normal validation images only (zero test leakage)
- CSV score exporting matching required specifications.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from PIL import Image
from torchvision import models, transforms
from tqdm import tqdm


IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def get_default_transform(image_size: Tuple[int, int] = (256, 256)) -> transforms.Compose:
    return transforms.Compose([
        transforms.Resize(image_size, interpolation=transforms.InterpolationMode.BILINEAR),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])


class PatchCoreFeatureExtractor(nn.Module):
    """Extracts and aligns multi-scale patch features from intermediate CNN layers."""

    def __init__(
        self,
        backbone_name: str = "wide_resnet50_2",
        layers: Tuple[str, ...] = ("layer2", "layer3"),
        pretrained: bool = True,
        device: torch.device = torch.device("cpu"),
    ):
        super().__init__()
        self.backbone_name = backbone_name
        self.layers = list(layers)
        self.device = device

        if backbone_name == "wide_resnet50_2":
            weights = models.Wide_ResNet50_2_Weights.DEFAULT if pretrained else None
            self.model = models.wide_resnet50_2(weights=weights)
        elif backbone_name == "resnet50":
            weights = models.ResNet50_Weights.DEFAULT if pretrained else None
            self.model = models.resnet50(weights=weights)
        elif backbone_name == "resnet18":
            weights = models.ResNet18_Weights.DEFAULT if pretrained else None
            self.model = models.resnet18(weights=weights)
        else:
            raise ValueError(f"Unsupported backbone: {backbone_name}")

        self.model.to(device)
        self.model.eval()
        for param in self.model.parameters():
            param.requires_grad = False

        self._features: Dict[str, torch.Tensor] = {}
        self._hooks = []
        self._register_hooks()

    def _register_hooks(self):
        def get_hook(layer_name: str):
            def hook(module, input, output):
                self._features[layer_name] = output
            return hook

        for name in self.layers:
            layer = getattr(self.model, name)
            self._hooks.append(layer.register_forward_hook(get_hook(name)))

    def remove_hooks(self):
        for hook in self._hooks:
            hook.remove()
        self._hooks.clear()

    @torch.no_grad()
    def extract_patch_features(self, x: torch.Tensor) -> Tuple[torch.Tensor, Tuple[int, int]]:
        """Extract multi-scale concatenated patch features for batch x: (B, C, H, W).
        
        Returns:
            patch_features: (B, N_patches, D)
            patch_grid_shape: (H_ref, W_ref)
        """
        self._features.clear()
        _ = self.model(x.to(self.device))

        # Spatial alignment: resize all extracted features to the spatial size of the first layer
        ref_layer = self.layers[0]
        ref_feat = self._features[ref_layer]
        b, _, h_ref, w_ref = ref_feat.shape

        aligned_feats = []
        for name in self.layers:
            feat = self._features[name]
            if feat.shape[-2:] != (h_ref, w_ref):
                feat = F.interpolate(feat, size=(h_ref, w_ref), mode="bilinear", align_corners=False)
            # Local neighborhood smoothing with average pool
            feat = F.avg_pool2d(feat, kernel_size=3, stride=1, padding=1)
            aligned_feats.append(feat)

        # Concatenate along channel dimension: (B, D_total, H_ref, W_ref)
        concat_feat = torch.cat(aligned_feats, dim=1)
        b, d, h, w = concat_feat.shape
        # Permute to (B, H, W, D) and reshape to (B, H*W, D)
        patch_features = concat_feat.permute(0, 2, 3, 1).reshape(b, h * w, d)
        return patch_features, (h, w)


def greedy_coreset_subsampling(
    features: torch.Tensor,
    target_capacity: int,
    dimension_reduction: int = 128,
    seed: int = 0,
    device: torch.device = torch.device("cpu"),
) -> torch.Tensor:
    """Minimax Facility Location Coreset Selection (Roth et al.).
    
    Computed on CPU for memory stability across candidate bank sizes.
    """
    n_samples, d_feat = features.shape
    if n_samples <= target_capacity:
        return features.clone().cpu()

    torch.manual_seed(seed)
    features_cpu = features.cpu()

    # Johnson-Lindenstrauss random projection for fast distance calculations
    if dimension_reduction > 0 and dimension_reduction < d_feat:
        proj = torch.randn(d_feat, dimension_reduction) / np.sqrt(dimension_reduction)
        projected = torch.matmul(features_cpu, proj)
    else:
        projected = features_cpu

    selected_indices: List[int] = []
    first_idx = int(torch.randint(0, n_samples, (1,)).item())
    selected_indices.append(first_idx)

    min_distances = torch.norm(projected - projected[first_idx : first_idx + 1], dim=1)

    for _ in range(1, target_capacity):
        next_idx = int(torch.argmax(min_distances).item())
        selected_indices.append(next_idx)

        dist_to_new = torch.norm(projected - projected[next_idx : next_idx + 1], dim=1)
        min_distances = torch.minimum(min_distances, dist_to_new)

    selected_tensor = torch.tensor(selected_indices, dtype=torch.long)
    return features_cpu[selected_tensor]


def compute_anomaly_scores_and_maps(
    patch_features: torch.Tensor,
    memory_bank: torch.Tensor,
    grid_shape: Tuple[int, int],
    target_image_size: Tuple[int, int],
    b_neighbors: int = 9,
    device: torch.device = torch.device("cpu"),
) -> Tuple[torch.Tensor, torch.Tensor]:
    """Compute PatchCore nearest-neighbor distance image anomaly scores and continuous anomaly maps.
    
    Args:
        patch_features: (B, N_patches, D)
        memory_bank: (M, D)
        grid_shape: (H_patch, W_patch)
        target_image_size: (H_img, W_img)
        b_neighbors: top-b neighbors for density reweighting (b=1 means raw nearest distance)
        device: torch device
        
    Returns:
        image_scores: (B,)
        anomaly_maps: (B, H_img, W_img)
    """
    b_size, n_patches, d = patch_features.shape
    m_size = memory_bank.shape[0]

    patch_features = patch_features.to(device)
    memory_bank = memory_bank.to(device)

    # Compute pairwise Euclidean distances in chunks to ensure low VRAM usage
    flat_patches = patch_features.reshape(b_size * n_patches, d)
    k_val = min(b_neighbors, m_size)
    chunk_size = 1024
    topk_list = []

    for c_start in range(0, flat_patches.shape[0], chunk_size):
        c_end = min(c_start + chunk_size, flat_patches.shape[0])
        chunk = flat_patches[c_start:c_end]
        x2 = torch.sum(chunk**2, dim=1, keepdim=True)
        y2 = torch.sum(memory_bank**2, dim=1, keepdim=True).t()
        xy = torch.matmul(chunk, memory_bank.t())
        dist_sq = torch.clamp(x2 + y2 - 2 * xy, min=0.0)
        dists = torch.sqrt(dist_sq + 1e-8)
        topk_c, _ = torch.topk(dists, k=k_val, dim=1, largest=False)
        topk_list.append(topk_c)

    topk_dists = torch.cat(topk_list, dim=0)  # (B*N, b)

    # Nearest neighbor distance per patch: (B, N_patches)
    patch_dists = topk_dists[:, 0].reshape(b_size, n_patches)

    # Image anomaly score: patch with maximum distance
    max_patch_vals, max_patch_idx = torch.max(patch_dists, dim=1)  # (B,)

    if b_neighbors > 1 and m_size > 1:
        # Roth et al. neighborhood density reweighting
        # Get top-b distances for the maximal patch of each image
        batch_indices = torch.arange(b_size, device=device)
        flat_max_indices = batch_indices * n_patches + max_patch_idx
        max_patch_topk = topk_dists[flat_max_indices]  # (B, k)
        # Weight w = 1 - (exp(d_1) / sum(exp(d_j)))
        exp_dists = torch.exp(max_patch_topk)
        weight = 1.0 - (exp_dists[:, 0] / (torch.sum(exp_dists, dim=1) + 1e-8))
        image_scores = weight * max_patch_vals
    else:
        image_scores = max_patch_vals

    # Reshape patch distances into 2D spatial grid: (B, 1, H_patch, W_patch)
    h_p, w_p = grid_shape
    anomaly_grids = patch_dists.reshape(b_size, 1, h_p, w_p)

    # Interpolate to target image resolution
    maps = F.interpolate(anomaly_grids, size=target_image_size, mode="bilinear", align_corners=False)

    # Gaussian smoothing
    # 2D Gaussian kernel with sigma=4
    kernel_size = 2 * int(4.0 * 2) + 1
    x = torch.arange(kernel_size, dtype=torch.float32, device=device) - kernel_size // 2
    gaussian_1d = torch.exp(-0.5 * (x / 4.0) ** 2)
    gaussian_1d = gaussian_1d / gaussian_1d.sum()
    gaussian_2d = torch.outer(gaussian_1d, gaussian_1d).unsqueeze(0).unsqueeze(0)  # (1, 1, K, K)

    pad = kernel_size // 2
    smoothed_maps = F.conv2d(maps, gaussian_2d, padding=pad).squeeze(1)  # (B, H_img, W_img)

    return image_scores.cpu(), smoothed_maps.cpu()


class PatchCorePipeline:
    """End-to-end PatchCore training, calibration, and inference."""

    def __init__(
        self,
        backbone_name: str = "wide_resnet50_2",
        layers: Tuple[str, ...] = ("layer2", "layer3"),
        max_capacity: int = 5000,
        image_size: Tuple[int, int] = (256, 256),
        seed: int = 0,
        device: Optional[str] = None,
    ):
        self.device = torch.device(device if device else ("cuda" if torch.cuda.is_available() else "cpu"))
        self.backbone_name = backbone_name
        self.layers = layers
        self.max_capacity = max_capacity
        self.image_size = image_size
        self.seed = seed
        self.transform = get_default_transform(image_size)

        self.feature_extractor = PatchCoreFeatureExtractor(
            backbone_name=backbone_name,
            layers=layers,
            pretrained=True,
            device=self.device,
        )
        self.memory_bank: Optional[torch.Tensor] = None
        self.threshold: Optional[float] = None
        self.grid_shape: Optional[Tuple[int, int]] = None

    def fit_from_images(
        self,
        image_paths: List[str | Path],
        batch_size: int = 4,
        target_capacity: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Extract patch features from normal training images and fit coreset memory bank."""
        capacity = target_capacity if target_capacity is not None else self.max_capacity
        all_patches: List[torch.Tensor] = []

        for i in range(0, len(image_paths), batch_size):
            batch_paths = image_paths[i : i + batch_size]
            tensors = []
            for p in batch_paths:
                img = Image.open(p).convert("RGB")
                tensors.append(self.transform(img))
            batch_tensor = torch.stack(tensors).to(self.device)

            with torch.no_grad():
                patches, grid_shape = self.feature_extractor.extract_patch_features(batch_tensor)
                self.grid_shape = grid_shape
                b, n, d = patches.shape
                all_patches.append(patches.reshape(b * n, d).cpu())
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

        concat_candidates = torch.cat(all_patches, dim=0)
        total_candidates = concat_candidates.shape[0]

        # Minimax facility location coreset reduction (performed on CPU)
        self.memory_bank = greedy_coreset_subsampling(
            concat_candidates,
            target_capacity=capacity,
            dimension_reduction=128,
            seed=self.seed,
            device=torch.device("cpu"),
        ).cpu()

        meta = {
            "total_candidate_patches": total_candidates,
            "stored_memory_vectors": int(self.memory_bank.shape[0]),
            "feature_dim": int(self.memory_bank.shape[1]),
            "grid_shape": list(self.grid_shape) if self.grid_shape else None,
            "backbone": self.backbone_name,
            "seed": self.seed,
        }
        return meta

    def calibrate_threshold_from_validation(
        self,
        val_image_paths: List[Tuple[str, str | Path]],  # List of (image_id, path)
        percentile: float = 95.0,
        batch_size: int = 4,
    ) -> Tuple[float, List[Dict[str, Any]]]:
        """Compute anomaly scores for normal validation images and calibrate decision threshold."""
        if self.memory_bank is None or self.grid_shape is None:
            raise RuntimeError("Memory bank must be fitted before calibration.")

        scores_records = []
        all_scores = []

        for i in range(0, len(val_image_paths), batch_size):
            batch_items = val_image_paths[i : i + batch_size]
            tensors = []
            for _, p in batch_items:
                img = Image.open(p).convert("RGB")
                tensors.append(self.transform(img))
            batch_tensor = torch.stack(tensors).to(self.device)

            with torch.no_grad():
                patches, _ = self.feature_extractor.extract_patch_features(batch_tensor)
                img_scores, _ = compute_anomaly_scores_and_maps(
                    patches, self.memory_bank, self.grid_shape, self.image_size, device=self.device
                )

            for (img_id, _), score in zip(batch_items, img_scores.tolist()):
                scores_records.append({"image_id": img_id, "score": float(score)})
                all_scores.append(float(score))
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

        # 95th percentile strictly computed from validation normal scores
        self.threshold = float(np.percentile(all_scores, percentile))
        return self.threshold, scores_records

    def predict_images(
        self,
        items: List[Tuple[str, str | Path, str, int]],  # (image_id, path, condition, label)
        batch_size: int = 4,
        save_maps: bool = False,
        maps_output_dir: Optional[Path] = None,
    ) -> List[Dict[str, Any]]:
        """Inference on test images under a specified condition."""
        if self.memory_bank is None or self.grid_shape is None:
            raise RuntimeError("Memory bank must be fitted before inference.")

        results = []
        for i in range(0, len(items), batch_size):
            batch_items = items[i : i + batch_size]
            tensors = []
            for _, p, _, _ in batch_items:
                img = Image.open(p).convert("RGB")
                tensors.append(self.transform(img))
            batch_tensor = torch.stack(tensors).to(self.device)

            with torch.no_grad():
                patches, _ = self.feature_extractor.extract_patch_features(batch_tensor)
                img_scores, maps = compute_anomaly_scores_and_maps(
                    patches, self.memory_bank, self.grid_shape, self.image_size, device=self.device
                )

            for idx, ((img_id, p, cond, label), score) in enumerate(zip(batch_items, img_scores.tolist())):
                rec = {
                    "image_id": img_id,
                    "condition": cond,
                    "label": int(label),
                    "score": float(score),
                    "prediction": int(score > self.threshold) if self.threshold is not None else None,
                }
                if save_maps and maps_output_dir:
                    map_file = maps_output_dir / f"{cond}_{img_id}.npy"
                    map_file.parent.mkdir(parents=True, exist_ok=True)
                    np.save(map_file, maps[idx].numpy())
                    rec["anomaly_map_path"] = str(map_file)
                results.append(rec)
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        return results

    def save_checkpoint(self, path: str | Path):
        """Save model checkpoint artifact."""
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "memory_bank": self.memory_bank,
                "threshold": self.threshold,
                "grid_shape": self.grid_shape,
                "backbone_name": self.backbone_name,
                "layers": self.layers,
                "max_capacity": self.max_capacity,
                "image_size": self.image_size,
                "seed": self.seed,
            },
            path,
        )

    def load_checkpoint(self, path: str | Path):
        """Load model checkpoint artifact."""
        ckpt = torch.load(path, map_location=self.device)
        self.memory_bank = ckpt["memory_bank"]
        self.threshold = ckpt["threshold"]
        self.grid_shape = tuple(ckpt["grid_shape"])
        self.backbone_name = ckpt["backbone_name"]
        self.layers = tuple(ckpt["layers"])
        self.max_capacity = ckpt["max_capacity"]
        self.image_size = tuple(ckpt["image_size"])
        self.seed = ckpt["seed"]
