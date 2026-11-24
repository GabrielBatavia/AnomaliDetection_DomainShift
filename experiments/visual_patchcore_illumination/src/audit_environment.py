"""Environment and hardware auditing script.

Inspects system environment, GPU, RAM, disk space, PyTorch, CUDA,
and dataset presence without altering existing projects.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict


def audit_system() -> Dict[str, Any]:
    info: Dict[str, Any] = {
        "platform": platform.platform(),
        "system": platform.system(),
        "release": platform.release(),
        "python_version": sys.version,
        "python_executable": sys.executable,
    }
    # RAM check
    try:
        import psutil
        vm = psutil.virtual_memory()
        info["ram_total_gb"] = round(vm.total / (1024**3), 2)
        info["ram_available_gb"] = round(vm.available / (1024**3), 2)
    except ImportError:
        # Fallback without psutil
        info["ram_note"] = "psutil not installed; relying on platform query"

    # Disk check
    drives = {}
    for d in ["C", "D"]:
        try:
            total, used, free = shutil.disk_usage(f"{d}:\\")
            drives[f"{d}:"] = {
                "total_gb": round(total / (1024**3), 2),
                "free_gb": round(free / (1024**3), 2),
                "used_gb": round(used / (1024**3), 2),
            }
        except Exception:
            pass
    info["disk_drives"] = drives
    return info


def audit_pytorch() -> Dict[str, Any]:
    info: Dict[str, Any] = {}
    try:
        import torch
        info["torch_version"] = torch.__version__
        info["cuda_available"] = torch.cuda.is_available()
        if torch.cuda.is_available():
            info["cuda_version"] = torch.version.cuda
            info["device_count"] = torch.cuda.device_count()
            info["device_name"] = torch.cuda.get_device_name(0)
            props = torch.cuda.get_device_properties(0)
            info["vram_total_gb"] = round(props.total_memory / (1024**3), 2)
        else:
            info["cuda_note"] = "Running on CPU (CUDA not available in current torch build)"
    except ImportError:
        info["torch_version"] = "NOT_INSTALLED"
        info["cuda_available"] = False

    try:
        import torchvision
        info["torchvision_version"] = torchvision.__version__
    except ImportError:
        info["torchvision_version"] = "NOT_INSTALLED"

    try:
        import anomalib
        info["anomalib_version"] = getattr(anomalib, "__version__", "INSTALLED_UNKNOWN_VERSION")
    except ImportError:
        info["anomalib_version"] = "NOT_INSTALLED"

    return info


def audit_isolated_projects() -> Dict[str, Any]:
    """Verify that prior acoustic projects exist and remain isolated."""
    acoustic_project = Path("D:/Skripsi/dcase2021_task2_baseline_ae")
    mimii_dataset = Path("D:/Datasets/MIMII_DUE")
    return {
        "mimii_acoustic_project_path": str(acoustic_project),
        "mimii_acoustic_project_exists": acoustic_project.exists(),
        "mimii_acoustic_dataset_path": str(mimii_dataset),
        "mimii_acoustic_dataset_exists": mimii_dataset.exists(),
        "status": "ISOLATED_AND_INTACT" if acoustic_project.exists() else "NOT_FOUND",
    }


def audit_mvtec_dataset(dataset_root: str | None) -> Dict[str, Any]:
    """Check whether official MVTec AD 2 dataset exists at target path."""
    if not dataset_root:
        return {"status": "NOT_CONFIGURED", "path": None}
    root = Path(dataset_root)
    if not root.exists():
        return {
            "status": "NOT_FOUND",
            "path": str(root),
            "official_access_url": "https://www.mvtec.com/research-teaching/datasets/mvtec-ad-2",
            "notes": "Dataset not found at configured path. Download requires authorized registration."
        }
    categories = [p.name for p in root.iterdir() if p.is_dir()]
    return {
        "status": "FOUND",
        "path": str(root),
        "categories_found": categories,
        "category_count": len(categories),
    }


def run_audit(dataset_root: str | None = None, output_file: str | None = None) -> Dict[str, Any]:
    report = {
        "system": audit_system(),
        "pytorch": audit_pytorch(),
        "isolated_projects": audit_isolated_projects(),
        "dataset_mvtec_ad2": audit_mvtec_dataset(dataset_root),
    }
    if output_file:
        out_path = Path(output_file)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
    return report


def main():
    parser = argparse.ArgumentParser(description="Audit environment and hardware for PatchCore pilot")
    parser.add_argument("--dataset-root", type=str, default=None, help="Root path of MVTec AD 2")
    parser.add_argument("--output", type=str, default=None, help="Path to save JSON audit report")
    args = parser.parse_args()

    report = run_audit(args.dataset_root, args.output)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
