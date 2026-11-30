import os
from typing import List, Tuple, Dict, Any, Optional
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import models
from scipy.ndimage import gaussian_filter

class PatchCore(nn.Module):
    """
    PatchCore Anomaly Detection Model.
    Reference: Roth et al., 'Towards Total Recall in Industrial Anomaly Detection', CVPR 2022.
    """
    def __init__(
        self,
        backbone_name: str = "wide_resnet50_2",
        layers: Tuple[str, ...] = ("layer2", "layer3"),
        input_size: int = 256,
        coreset_ratio: float = 0.1,
        target_capacity: Optional[int] = 5000,
        dimension_reduction: int = 128,
        device: Optional[torch.device] = None,
        random_seed: int = 42
    ):
        super().__init__()
        self.backbone_name = backbone_name
        self.layers = layers
        self.input_size = input_size
        self.coreset_ratio = coreset_ratio
        self.target_capacity = target_capacity
        self.dimension_reduction = dimension_reduction
        self.random_seed = random_seed
        self.device = device or (torch.device("cuda" if torch.cuda.is_available() else "cpu"))

        # Load backbone pretrained on ImageNet-1K
        print(f"Initializing {backbone_name} backbone with ImageNet-1K weights...")
        if backbone_name == "wide_resnet50_2":
            weights = models.Wide_ResNet50_2_Weights.IMAGENET1K_V1
            self.backbone = models.wide_resnet50_2(weights=weights)
        elif backbone_name == "resnet50":
            weights = models.ResNet50_Weights.IMAGENET1K_V1
            self.backbone = models.resnet50(weights=weights)
        else:
            raise ValueError(f"Unsupported backbone: {backbone_name}")

        self.backbone.eval()
        for param in self.backbone.parameters():
            param.requires_grad = False
        self.backbone.to(self.device)

        # Hook registration
        self.features: Dict[str, torch.Tensor] = {}
        self.hooks = []
        for layer_name in self.layers:
            layer = getattr(self.backbone, layer_name)
            self.hooks.append(layer.register_forward_hook(self._get_hook(layer_name)))

        # Average pool for local neighborhood patch aggregation (3x3, stride 1, padding 1)
        self.patch_pool = nn.AvgPool2d(kernel_size=3, stride=1, padding=1)

        # Memory bank container (Coreset)
        self.memory_bank: Optional[torch.Tensor] = None
        self.feature_dim: Optional[int] = None
        self.patch_spatial_shape: Optional[Tuple[int, int]] = None

    def _get_hook(self, name: str):
        def hook(model, input, output):
            self.features[name] = output
        return hook

    def extract_patch_features(self, x: torch.Tensor) -> Tuple[torch.Tensor, Tuple[int, int]]:
        """
        Extract multiscale patch features from layer2 and layer3.
        Returns:
            patches: Tensor of shape [B, num_patches, feature_dim]
            spatial_shape: (H, W) of the patch feature map
        """
        self.features.clear()
        _ = self.backbone(x)

        f2 = self.features["layer2"] # [B, 512, H2, W2]
        f3 = self.features["layer3"] # [B, 1024, H3, W3]

        # Bilinearly interpolate f3 to match f2 spatial dimensions
        f3_upsampled = F.interpolate(f3, size=f2.shape[-2:], mode="bilinear", align_corners=False)

        # Concatenate multiscale features -> [B, 1536, H2, W2]
        f_cat = torch.cat([f2, f3_upsampled], dim=1)

        # Apply local neighborhood average pooling
        f_pooled = self.patch_pool(f_cat) # [B, 1536, H2, W2]

        B, C, H, W = f_pooled.shape
        # Permute and reshape to [B, H*W, C]
        patches = f_pooled.permute(0, 2, 3, 1).reshape(B, H * W, C)
        return patches, (H, W)

    def fit_memory_bank(self, dataloader: torch.utils.data.DataLoader):
        """
        Construct PatchCore memory bank from training normal images only.
        """
        print(f"\n--- Constructing Memory Bank from Normal Images (device: {self.device}) ---")
        all_patches = []
        spatial_shape = None

        with torch.no_grad():
            for batch_idx, batch in enumerate(dataloader):
                images = batch["image"].to(self.device)
                patches, spatial_shape = self.extract_patch_features(images)
                # Reshape to [B * num_patches, C]
                patches_flat = patches.reshape(-1, patches.shape[-1]).cpu()
                all_patches.append(patches_flat)

        raw_memory = torch.cat(all_patches, dim=0) # [N_total_patches, C]
        self.patch_spatial_shape = spatial_shape
        self.feature_dim = raw_memory.shape[-1]
        n_raw_patches = raw_memory.shape[0]

        print(f"Extracted raw memory bank: {n_raw_patches} patches, feature dim: {self.feature_dim}")
        print(f"Patch feature spatial grid: {spatial_shape[0]}x{spatial_shape[1]} = {spatial_shape[0]*spatial_shape[1]} patches/image")

        # Subsample using Minimax Greedy Coreset
        if self.target_capacity is not None and self.target_capacity > 0:
            n_target = min(self.target_capacity, n_raw_patches)
        else:
            n_target = max(1, int(n_raw_patches * self.coreset_ratio))
        print(f"Subsampling memory bank via Minimax Greedy Coreset: {n_raw_patches} -> {n_target} anchors (ratio: {self.coreset_ratio:.2f}, dim_red: {self.dimension_reduction})...")

        coreset = self._minimax_greedy_coreset(raw_memory, n_target)
        self.memory_bank = coreset.to(self.device)
        print(f"Memory bank ready! Stored {self.memory_bank.shape[0]} nominal anchor vectors in {self.device}.")

    def _minimax_greedy_coreset(self, features: torch.Tensor, n_samples: int) -> torch.Tensor:
        """
        Deterministic Minimax Greedy Coreset Subsampling with Johnson-Lindenstrauss Random Projection.
        Reference: Roth et al. (CVPR 2022), Algorithm 1.
        """
        N, d_feat = features.shape
        if n_samples >= N:
            return features

        torch.manual_seed(self.random_seed)
        np.random.seed(self.random_seed)

        # Apply Johnson-Lindenstrauss projection for fast distance estimation
        if 0 < self.dimension_reduction < d_feat:
            proj = torch.randn(d_feat, self.dimension_reduction, device=self.device) / np.sqrt(self.dimension_reduction)
            # Project features in chunks to preserve VRAM
            projected_list = []
            chunk_size = 10000
            for i in range(0, N, chunk_size):
                chunk = features[i:i + chunk_size].to(self.device)
                projected_list.append(torch.matmul(chunk, proj))
            projected = torch.cat(projected_list, dim=0) # [N, dimension_reduction]
        else:
            projected = features.to(self.device)

        first_idx = int(torch.randint(0, N, (1,), device=self.device).item())
        selected_indices = [first_idx]

        # Distance from all points to first seed
        first_feat = projected[first_idx:first_idx + 1]
        min_distances = torch.norm(projected - first_feat, dim=1) # [N]

        for step in range(1, n_samples):
            new_idx = int(torch.argmax(min_distances).item())
            selected_indices.append(new_idx)

            new_feat = projected[new_idx:new_idx + 1]
            dist_to_new = torch.norm(projected - new_feat, dim=1)
            min_distances = torch.minimum(min_distances, dist_to_new)

            if (step + 1) % 1000 == 0 or (step + 1) == n_samples:
                print(f"  Coreset progress: {step + 1}/{n_samples} vectors selected...")

        selected_tensor = torch.tensor(selected_indices, dtype=torch.long)
        return features[selected_tensor]

    def predict(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        """
        Predict image anomaly score and 2D anomaly heatmap.
        Args:
            x: Input tensor [B, 3, H, W]
        Returns:
            image_scores: [B] anomaly scores
            heatmaps: [B, H, W] 2D anomaly maps
        """
        if self.memory_bank is None:
            raise RuntimeError("Memory bank is empty. Call fit_memory_bank() first.")

        self.eval()
        with torch.no_grad():
            x = x.to(self.device)
            patches, (H_grid, W_grid) = self.extract_patch_features(x)
            B, P, C = patches.shape

            # Compute nearest neighbor distance for all patches
            # Using chunked torch.cdist for memory efficiency
            # patches: [B*P, C], memory_bank: [M, C]
            patches_flat = patches.reshape(B * P, C)

            # Batch distance computation
            # dist = torch.cdist(patches_flat, self.memory_bank) -> [B*P, M]
            # min over dim=1 -> [B*P]
            min_dists = []
            chunk_size = 1024
            for i in range(0, patches_flat.shape[0], chunk_size):
                chunk = patches_flat[i : i + chunk_size]
                # Fast L2 distance via cdist
                chunk_dists = torch.cdist(chunk, self.memory_bank)
                min_chunk, _ = torch.min(chunk_dists, dim=1)
                min_dists.append(min_chunk)

            all_min_dists = torch.cat(min_dists, dim=0) # [B * P]
            patch_scores = all_min_dists.reshape(B, H_grid, W_grid) # [B, H_grid, W_grid]

            # Image anomaly score is the maximum patch score
            image_scores, _ = torch.max(patch_scores.reshape(B, -1), dim=1) # [B]

            # Anomaly heatmaps: interpolate to input image size [B, 1, H_in, W_in]
            heatmaps_tensor = F.interpolate(
                patch_scores.unsqueeze(1),
                size=(x.shape[-2], x.shape[-1]),
                mode="bilinear",
                align_corners=False
            ).squeeze(1) # [B, H_in, W_in]

            # Apply Gaussian smoothing
            heatmaps_np = heatmaps_tensor.cpu().numpy()
            smoothed_heatmaps = []
            for b in range(B):
                smoothed = gaussian_filter(heatmaps_np[b], sigma=4.0)
                smoothed_heatmaps.append(smoothed)
            smoothed_tensor = torch.from_numpy(np.stack(smoothed_heatmaps, axis=0)).to(self.device)

        return image_scores, smoothed_tensor

    def save_checkpoint(self, checkpoint_path: str):
        checkpoint = {
            "backbone_name": self.backbone_name,
            "layers": self.layers,
            "input_size": self.input_size,
            "coreset_ratio": self.coreset_ratio,
            "random_seed": self.random_seed,
            "feature_dim": self.feature_dim,
            "patch_spatial_shape": self.patch_spatial_shape,
            "memory_bank": self.memory_bank.cpu() if self.memory_bank is not None else None
        }
        Path(checkpoint_path).parent.mkdir(parents=True, exist_ok=True)
        torch.save(checkpoint, checkpoint_path)
        print(f"Checkpoint successfully saved to {checkpoint_path}")

    def load_checkpoint(self, checkpoint_path: str):
        checkpoint = torch.load(checkpoint_path, map_location=self.device, weights_only=False)
        self.backbone_name = checkpoint["backbone_name"]
        self.layers = checkpoint["layers"]
        self.input_size = checkpoint["input_size"]
        self.coreset_ratio = checkpoint["coreset_ratio"]
        self.random_seed = checkpoint["random_seed"]
        self.feature_dim = checkpoint["feature_dim"]
        self.patch_spatial_shape = checkpoint["patch_spatial_shape"]
        self.memory_bank = checkpoint["memory_bank"].to(self.device)
        print(f"Checkpoint loaded from {checkpoint_path} ({self.memory_bank.shape[0]} anchor vectors).")
