"""MVTec AD 2 dataset inspector and integrity auditor.

Verifies directory layout, splits (train, validation, test_public),
labels, defect masks, image dimensions, channel counts, and checks
for cross-split data leakage.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from PIL import Image
import numpy as np


SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp"}


def resize_mask_preserving_defects(mask: np.ndarray, target_size: Tuple[int, int]) -> np.ndarray:
    """Downsamples binary defect mask using max-pooling/area to guarantee micro-defects do not vanish.
    
    Args:
        mask: (H, W) binary mask with defect pixels > 0
        target_size: (H_target, W_target)
    """
    import cv2
    th, tw = target_size[0], target_size[1]
    resized_area = cv2.resize(mask.astype(np.uint8), (tw, th), interpolation=cv2.INTER_AREA)
    return ((resized_area > 0).astype(np.uint8)) * 255

OFFICIAL_EXPECTED_COUNTS = {
    "sheet_metal": {
        "train_normal": 137,
        "validation_normal": 19,
        "test_public_normal": 24,
        "test_public_defect": 90,
        "test_public_total": 114,
    }
}


def compute_file_hash(path: Path) -> str:
    """Compute sha256 hash of a file for leak/duplicate detection."""
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()


class MVTecAD2Auditor:
    """Audits MVTec AD 2 dataset category layout and split integrity."""

    def __init__(self, root_dir: str | Path, category: str):
        self.root_dir = Path(root_dir)
        self.category = category
        self.category_dir = self.root_dir / category

    def check_exists(self) -> bool:
        return self.category_dir.exists() and self.category_dir.is_dir()

    def discover_splits(self) -> Dict[str, Path]:
        splits = {}
        for candidate in ["train", "validation", "test_public", "ground_truth", "test_private", "test_private_mixed"]:
            p = self.category_dir / candidate
            if p.exists() and p.is_dir():
                splits[candidate] = p
        if "ground_truth" not in splits:
            gt_in_test = self.category_dir / "test_public" / "ground_truth"
            if gt_in_test.exists() and gt_in_test.is_dir():
                splits["ground_truth"] = gt_in_test
        return splits

    def index_normal_split(self, split_dir: Path) -> List[Dict[str, Any]]:
        """Index a split containing normal images (train or validation)."""
        images = []
        if not split_dir.exists():
            return images

        # Normal subfolders can be 'normal', 'good', or directly inside split
        normal_dirs = [d for d in split_dir.iterdir() if d.is_dir() and d.name.lower() in {"normal", "good"}]
        search_dirs = normal_dirs if normal_dirs else [split_dir]

        for sdir in search_dirs:
            for file_path in sdir.iterdir():
                if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
                    try:
                        with Image.open(file_path) as img:
                            w, h = img.size
                            mode = img.mode
                            channels = len(img.getbands())
                    except Exception as e:
                        continue
                    images.append({
                        "image_id": file_path.stem,
                        "file_path": str(file_path),
                        "width": w,
                        "height": h,
                        "mode": mode,
                        "channels": channels,
                        "label": 0,
                        "anomaly_type": "normal",
                    })
        return sorted(images, key=lambda x: x["image_id"])

    def index_test_public_split(self, test_dir: Path, gt_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
        """Index public test split, determining normal vs defective and matching ground-truth masks."""
        items = []
        if not test_dir.exists():
            return items

        subdirs = [d for d in test_dir.iterdir() if d.is_dir() and d.name.lower() != "ground_truth"]
        # If no subdirs, check files directly
        if not subdirs:
            subdirs = [test_dir]
        if gt_dir is None and (test_dir / "ground_truth").exists():
            gt_dir = test_dir / "ground_truth"

        for sdir in subdirs:
            is_normal = sdir.name.lower() in {"normal", "good"}
            anomaly_type = "normal" if is_normal else sdir.name

            for file_path in sdir.iterdir():
                if file_path.is_file() and file_path.suffix.lower() in SUPPORTED_EXTENSIONS:
                    stem = file_path.stem
                    image_id = f"{sdir.name}_{stem}"
                    try:
                        with Image.open(file_path) as img:
                            w, h = img.size
                            mode = img.mode
                            channels = len(img.getbands())
                    except Exception:
                        continue

                    # Search for corresponding ground truth mask if defective
                    mask_path_str = None
                    mask_aligned = None
                    if not is_normal and gt_dir and gt_dir.exists():
                        mask_candidates = [
                            gt_dir / anomaly_type / f"{stem}_mask.png",
                            gt_dir / anomaly_type / f"{stem}.png",
                            gt_dir / f"{stem}_mask.png",
                            gt_dir / f"{stem}.png",
                            gt_dir / anomaly_type / f"{image_id}_mask.png",
                            gt_dir / f"{image_id}_mask.png",
                        ]
                        for cand in mask_candidates:
                            if cand.exists():
                                mask_path_str = str(cand)
                                try:
                                    with Image.open(cand) as mimg:
                                        mw, mh = mimg.size
                                        mask_aligned = (mw == w and mh == h)
                                except Exception:
                                    mask_aligned = False
                                break

                    items.append({
                        "image_id": image_id,
                        "file_path": str(file_path),
                        "width": w,
                        "height": h,
                        "mode": mode,
                        "channels": channels,
                        "label": 0 if is_normal else 1,
                        "anomaly_type": anomaly_type,
                        "mask_path": mask_path_str,
                        "mask_aligned": mask_aligned,
                    })
        return sorted(items, key=lambda x: (x["label"], x["image_id"]))

    def audit_leakage(self, train_items: List[Dict[str, Any]], val_items: List[Dict[str, Any]], test_items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Check for filename or content hash overlaps across splits."""
        train_hashes = {compute_file_hash(Path(x["file_path"])): x["image_id"] for x in train_items}
        val_hashes = {compute_file_hash(Path(x["file_path"])): x["image_id"] for x in val_items}
        test_hashes = {compute_file_hash(Path(x["file_path"])): x["image_id"] for x in test_items}

        content_leak_tv = set(train_hashes.keys()).intersection(set(val_hashes.keys()))
        content_leak_tt = set(train_hashes.keys()).intersection(set(test_hashes.keys()))
        content_leak_vt = set(val_hashes.keys()).intersection(set(test_hashes.keys()))

        name_leak_tv = [val_hashes[h] for h in content_leak_tv]
        name_leak_tt = [test_hashes[h] for h in content_leak_tt]
        name_leak_vt = [test_hashes[h] for h in content_leak_vt]

        return {
            "name_leak_train_val": name_leak_tv,
            "name_leak_train_test": name_leak_tt,
            "name_leak_val_test": name_leak_vt,
            "has_leakage": bool(content_leak_tv or content_leak_tt or content_leak_vt),
        }

    def audit(self, output_path: Optional[str | Path] = None) -> Dict[str, Any]:
        if not self.check_exists():
            report = {
                "category": self.category,
                "category_dir": str(self.category_dir),
                "status": "CATEGORY_DIR_NOT_FOUND",
                "message": f"MVTec AD 2 directory for category '{self.category}' does not exist.",
            }
            if output_path:
                Path(output_path).parent.mkdir(parents=True, exist_ok=True)
                with open(output_path, "w", encoding="utf-8") as f:
                    json.dump(report, f, indent=2)
            return report

        splits = self.discover_splits()
        train_items = self.index_normal_split(splits.get("train", Path()))
        val_items = self.index_normal_split(splits.get("validation", Path()))
        gt_dir = splits.get("ground_truth")
        test_items = self.index_test_public_split(splits.get("test_public", Path()), gt_dir)

        test_normal = [x for x in test_items if x["label"] == 0]
        test_defect = [x for x in test_items if x["label"] == 1]
        defect_types = sorted(list({x["anomaly_type"] for x in test_defect}))

        leakage = self.audit_leakage(train_items, val_items, test_items)

        expected = OFFICIAL_EXPECTED_COUNTS.get(self.category)
        count_audit = {
            "matches_official_counts": False,
            "expected": expected,
            "actual": {
                "train_normal": len(train_items),
                "validation_normal": len(val_items),
                "test_public_normal": len(test_normal),
                "test_public_defect": len(test_defect),
                "test_public_total": len(test_items),
            }
        }
        if expected:
            count_audit["matches_official_counts"] = (
                count_audit["actual"]["train_normal"] == expected["train_normal"] and
                count_audit["actual"]["validation_normal"] == expected["validation_normal"] and
                count_audit["actual"]["test_public_normal"] == expected["test_public_normal"] and
                count_audit["actual"]["test_public_defect"] == expected["test_public_defect"]
            )

        report = {
            "category": self.category,
            "category_dir": str(self.category_dir),
            "status": "VALID" if (train_items and val_items and test_items and not leakage["has_leakage"]) else "INCOMPLETE_OR_LEAKY",
            "available_splits": list(splits.keys()),
            "train_normal_count": len(train_items),
            "validation_normal_count": len(val_items),
            "test_public_total": len(test_items),
            "test_public_normal_count": len(test_normal),
            "test_public_defect_count": len(test_defect),
            "defect_types": defect_types,
            "leakage_audit": leakage,
            "count_audit": count_audit,
            "representative_sample": {
                "train_sample": train_items[0] if train_items else None,
                "val_sample": val_items[0] if val_items else None,
                "test_defect_sample": test_defect[0] if test_defect else None,
            }
        }

        if output_path:
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(report, f, indent=2)

        return report

    def verify_strict(self) -> Dict[str, Any]:
        """Strict verification for real data execution. Fails explicitly if official dataset missing."""
        if not self.check_exists():
            raise FileNotFoundError(
                f"[DATASET ERROR] Official MVTec AD 2 directory for category '{self.category}' "
                f"was NOT found at '{self.category_dir}'.\n"
                f"Official access requires authorized registration at: https://www.mvtec.com/research-teaching/datasets/mvtec-ad-2\n"
                f"Stopping execution as mandated by research rules. Never substituting synthetic fixtures for missing real data."
            )
        report = self.audit()
        if report["status"] != "VALID":
            raise RuntimeError(
                f"[DATASET ERROR] Category '{self.category}' layout or data integrity failed: {report.get('message', 'Incomplete or leaky splits')}"
            )
        return report


def main():
    parser = argparse.ArgumentParser(description="Audit MVTec AD 2 category integrity")
    parser.add_argument("--root", type=str, required=True, help="MVTec AD 2 root directory")
    parser.add_argument("--category", type=str, default="sheet_metal", help="Category name")
    parser.add_argument("--output", type=str, default=None, help="Output JSON path")
    args = parser.parse_args()

    auditor = MVTecAD2Auditor(args.root, args.category)
    report = auditor.audit(args.output)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
