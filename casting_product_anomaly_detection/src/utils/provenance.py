import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict
import numpy as np
import scipy
import torch
import torchvision


def compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def compute_dict_sha256(data: Dict[str, Any]) -> str:
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def get_git_revision(repo_root: Path) -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            check=True,
        )
        return res.stdout.strip()
    except Exception:
        return "unavailable"


def build_checkpoint_provenance(
    base_dir: Path,
    train_split_path: Path,
    manifest_path: Path,
    model_config: Dict[str, Any],
    memory_bank: torch.Tensor,
    raw_patch_count: int,
) -> Dict[str, Any]:
    """Build complete cryptographic provenance metadata for a PatchCore checkpoint."""
    patchcore_src = base_dir / "src" / "models" / "patchcore.py"
    dataset_src = base_dir / "src" / "dataset" / "dataset.py"
    return {
        "provenance_schema_version": "1.0.0",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "training_split_sha256": compute_file_sha256(train_split_path),
        "dataset_manifest_sha256": compute_file_sha256(manifest_path),
        "patchcore_source_sha256": compute_file_sha256(patchcore_src) if patchcore_src.exists() else "missing",
        "dataset_source_sha256": compute_file_sha256(dataset_src) if dataset_src.exists() else "missing",
        "parent_git_revision": get_git_revision(base_dir.parent),
        "model_config_sha256": compute_dict_sha256(model_config),
        "backbone_architecture": model_config["backbone"],
        "weights_identifier": model_config["weights"],
        "input_resolution": model_config["input_resolution"],
        "preprocessing_config": {
            "resize_interpolation": "BILINEAR",
            "color_mode": "RGB",
            "normalize_mean": [0.485, 0.456, 0.406],
            "normalize_std": [0.229, 0.224, 0.225],
        },
        "feature_layers": model_config["layers"],
        "feature_aggregation_config": {
            "upsample_mode": "bilinear",
            "align_corners": False,
            "avg_pool_kernel": 3,
            "avg_pool_stride": 1,
            "avg_pool_padding": 1,
        },
        "random_seed": model_config["random_seed"],
        "coreset_config": {
            "method": "minimax_greedy_jl",
            "target_capacity": model_config["coreset_target_capacity"],
            "dimension_reduction": model_config["dimension_reduction"],
            "raw_patch_count": int(raw_patch_count),
            "effective_coreset_ratio": round(float(memory_bank.shape[0] / raw_patch_count), 6),
        },
        "memory_bank_shape": list(memory_bank.shape),
        "memory_bank_dtype": str(memory_bank.dtype),
        "memory_bank_sha256": hashlib.sha256(memory_bank.cpu().numpy().tobytes()).hexdigest(),
        "dependency_versions": {
            "python": platform.python_version(),
            "torch": torch.__version__,
            "torchvision": torchvision.__version__,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
        },
    }


def verify_checkpoint_provenance(
    checkpoint: Dict[str, Any],
    expected_train_split_sha256: str,
    expected_config_sha256: str,
    expected_backbone: str,
    expected_input_res: list,
    expected_layers: list,
) -> Dict[str, Any]:
    """Verify that a loaded checkpoint matches the expected experiment provenance."""
    prov = checkpoint.get("provenance")
    if prov is None:
        raise ValueError("Checkpoint lacks 'provenance' metadata; refusing silent compatibility assumption.")

    checks = {
        "train_split_match": prov.get("training_split_sha256") == expected_train_split_sha256,
        "config_hash_match": prov.get("model_config_sha256") == expected_config_sha256,
        "backbone_match": prov.get("backbone_architecture") == expected_backbone,
        "input_resolution_match": list(prov.get("input_resolution", [])) == list(expected_input_res),
        "feature_layers_match": list(prov.get("feature_layers", [])) == list(expected_layers),
    }
    if not all(checks.values()):
        raise ValueError(f"Checkpoint provenance mismatch! Checks: {checks}")
    return {"verified": True, "checks": checks, "memory_bank_sha256": prov.get("memory_bank_sha256")}
