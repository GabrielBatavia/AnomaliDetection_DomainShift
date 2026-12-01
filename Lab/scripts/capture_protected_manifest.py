"""
Protected Research Source Integrity Manifest Tool.

Captures a canonical baseline snapshot of all protected research repositories,
manifests, experimental artifacts, independent reviewer outputs, and dataset
inventories prior to Lab development, and verifies post-development integrity.

Bounded hashing strategy (explicitly documented):
1. Full SHA-256 of EVERY file under:
   - F:\\SkripsiIndo\\casting_product_anomaly_detection (excluding bulk excluded
     duplicates under data/raw/casting_data and data/archives/datasets, which are
     covered by exact count/total_bytes + 25 deterministic sample SHA-256s +
     the existing casting_product_dataset_v2.zip full SHA-256)
   - F:\\SkripsiIndo\\docs
   - F:\\SkripsiIndo\\experiments\\visual_patchcore_illumination (excluding
     temp_cache and >50MB binaries which get size + head/tail bounded hash)
   - F:\\SkripsiIndo root meta files (README.md, requirements.txt, .gitignore)
   - F:\\Skripsi\\dcase2021_task2_baseline_ae (all code, docs, logs, CSVs, JSONs;
     model binaries >50MB get size+mtime+bounded hash)
   - C:\\Users\\GabrielBatavia\\Documents\\AI_Research (all code, docs, results,
     phase_g_scientific_audit, phase_g11_remediation)
2. Bounded bulk-dataset census (file counts, extension breakdown, total bytes,
   plus 25 sampled SHA-256s and all metadata files) for:
   - F:\\Datasets\\MIMII_DUE
   - F:\\Datasets\\mvtec_ad2
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


FULL_HASH_MAX_BYTES = 50 * 1024 * 1024  # 50 MiB
SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "node_modules"}

PROTECTED_ROOTS = [
    {
        "id": "casting_active",
        "path": r"F:\SkripsiIndo\casting_product_anomaly_detection",
        "role": "Active Phase E research repository (Casting Product PatchCore)",
        "mode": "casting_repo",
    },
    {
        "id": "mvtec_docs",
        "path": r"F:\SkripsiIndo\docs",
        "role": "Phase D MVTec AD 2 reports, dataset audit, and verified metrics",
        "mode": "full_repo",
    },
    {
        "id": "mvtec_experiments",
        "path": r"F:\SkripsiIndo\experiments\visual_patchcore_illumination",
        "role": "Phase D MVTec AD 2 source code, configs, outputs, and checkpoints",
        "mode": "full_repo",
    },
    {
        "id": "skripsi_root_meta",
        "path": r"F:\SkripsiIndo",
        "role": "Parent repository root files only (README.md, requirements.txt, .gitignore)",
        "mode": "top_files_only",
    },
    {
        "id": "mimii_dl_repo",
        "path": r"F:\Skripsi\dcase2021_task2_baseline_ae",
        "role": "Phase A MIMII DUE deep learning repository and logs",
        "mode": "full_repo",
    },
    {
        "id": "ai_research_classical",
        "path": r"C:\Users\GabrielBatavia\Documents\AI_Research",
        "role": "Phase B classical FFT/Mahalanobis baselines and Phase G/G11 audit",
        "mode": "full_repo",
    },
    {
        "id": "dataset_mimii_due",
        "path": r"F:\Datasets\MIMII_DUE",
        "role": "Raw MIMII DUE acoustic dataset (external bulk storage)",
        "mode": "bounded_dataset",
    },
    {
        "id": "dataset_mvtec_ad2",
        "path": r"F:\Datasets\mvtec_ad2",
        "role": "Raw MVTec AD 2 visual dataset (external bulk storage)",
        "mode": "bounded_dataset",
    },
]

DEFAULT_MANIFEST_PATH = Path(r"F:\SkripsiIndo\Lab\docs\PROTECTED_SOURCE_MANIFEST.json")


def hash_file(path: Path) -> tuple[str, str]:
    size = path.stat().st_size
    h = hashlib.sha256()
    if size <= FULL_HASH_MAX_BYTES:
        with path.open("rb") as f:
            while chunk := f.read(1024 * 1024):
                h.update(chunk)
        return h.hexdigest(), "sha256_full"
    h.update(str(size).encode("utf-8"))
    with path.open("rb") as f:
        h.update(f.read(4 * 1024 * 1024))
        f.seek(max(0, size - 4 * 1024 * 1024))
        h.update(f.read(4 * 1024 * 1024))
    return h.hexdigest(), "sha256_bounded_head_tail_4mb"


def capture_git_status(repo_path: Path) -> dict[str, Any]:
    if not (repo_path / ".git").exists():
        return {"is_git_repo": False}
    try:
        head = subprocess.check_output(
            ["git", "-C", str(repo_path), "rev-parse", "HEAD"],
            text=True,
            stderr=subprocess.STDOUT,
            timeout=10,
        ).strip()
        branch = subprocess.check_output(
            ["git", "-C", str(repo_path), "rev-parse", "--abbrev-ref", "HEAD"],
            text=True,
            stderr=subprocess.STDOUT,
            timeout=10,
        ).strip()
        status = subprocess.check_output(
            ["git", "-C", str(repo_path), "status", "--porcelain", "--untracked-files=no"],
            text=True,
            stderr=subprocess.STDOUT,
            timeout=15,
        ).splitlines()
        return {
            "is_git_repo": True,
            "branch": branch,
            "head": head,
            "tracked_status_lines": status,
        }
    except Exception as exc:
        return {"is_git_repo": True, "error": str(exc)}


def scan_root(spec: dict[str, str]) -> dict[str, Any]:
    root = Path(spec["path"])
    if not root.exists():
        return {**spec, "exists": False, "file_count": 0, "total_bytes": 0, "files": {}}

    print(f"[manifest] Scanning {spec['id']} ({root})...", flush=True)
    files: dict[str, Any] = {}
    total_bytes = 0
    file_count = 0
    ext_counts: dict[str, int] = {}
    bounded_buckets: dict[str, dict[str, Any]] = {}

    if spec["mode"] == "top_files_only":
        for p in sorted(root.iterdir()):
            if p.is_file():
                st = p.stat()
                digest, method = hash_file(p)
                files[p.name] = {
                    "size": st.st_size,
                    "mtime_ns": st.st_mtime_ns,
                    "hash": digest,
                    "method": method,
                }
                total_bytes += st.st_size
                file_count += 1
        return {
            **spec,
            "exists": True,
            "file_count": file_count,
            "total_bytes": total_bytes,
            "files": files,
        }

    for dp, dn, fn in os.walk(root):
        dn[:] = sorted(d for d in dn if d not in SKIP_DIRS)
        rel_dir = Path(dp).relative_to(root).as_posix()
        for name in sorted(fn):
            p = Path(dp) / name
            rel = p.relative_to(root).as_posix()
            st = p.stat()
            total_bytes += st.st_size
            file_count += 1
            ext = p.suffix.lower() or "<none>"
            ext_counts[ext] = ext_counts.get(ext, 0) + 1

            is_bulk_excluded = False
            bucket_name = None
            if spec["mode"] == "bounded_dataset":
                is_bulk_excluded = True
                bucket_name = "dataset_bulk"
            elif spec["mode"] == "casting_repo":
                if rel.startswith("data/raw/casting_data/") or rel.startswith("data/archives/datasets/"):
                    is_bulk_excluded = True
                    bucket_name = "excluded_or_archived_mirror"

            if is_bulk_excluded and bucket_name:
                b = bounded_buckets.setdefault(
                    bucket_name, {"file_count": 0, "total_bytes": 0, "sampled_hashes": 0}
                )
                b["file_count"] += 1
                b["total_bytes"] += st.st_size
                # Hash metadata files + first 25 sampled bulk files deterministically
                if ext in {".json", ".csv", ".txt", ".md", ".yaml"} or b["sampled_hashes"] < 25:
                    digest, method = hash_file(p)
                    files[rel] = {
                        "size": st.st_size,
                        "mtime_ns": st.st_mtime_ns,
                        "hash": digest,
                        "method": method,
                    }
                    b["sampled_hashes"] += 1
            else:
                digest, method = hash_file(p)
                files[rel] = {
                    "size": st.st_size,
                    "mtime_ns": st.st_mtime_ns,
                    "hash": digest,
                    "method": method,
                }

    return {
        **spec,
        "exists": True,
        "file_count": file_count,
        "total_bytes": total_bytes,
        "extension_counts": ext_counts,
        "bounded_buckets": bounded_buckets,
        "files": files,
    }


def build_manifest() -> dict[str, Any]:
    subst_output = ""
    try:
        subst_output = subprocess.check_output(["cmd", "/c", "subst"], text=True, timeout=5).strip()
    except Exception:
        pass

    roots_data = [scan_root(spec) for spec in PROTECTED_ROOTS]

    git_repos = {
        "F:\\SkripsiIndo": capture_git_status(Path(r"F:\SkripsiIndo")),
        "F:\\Skripsi\\dcase2021_task2_baseline_ae": capture_git_status(
            Path(r"F:\Skripsi\dcase2021_task2_baseline_ae")
        ),
        "C:\\Users\\GabrielBatavia\\Documents\\AI_Research\\phase_g11_remediation": capture_git_status(
            Path(r"C:\Users\GabrielBatavia\Documents\AI_Research\phase_g11_remediation")
        ),
    }

    return {
        "schema_version": "1.1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "hashing_policy": {
            "full_hash_max_bytes": FULL_HASH_MAX_BYTES,
            "skipped_dirs": sorted(SKIP_DIRS),
            "bounded_rules": {
                "casting_active": "Full SHA-256 for all 1,300 casting_512x512 images, manifests, splits, code, logs, checkpoints, outputs, and independent_review; bounded count+bytes+25 samples for excluded data/raw/casting_data and data/archives/datasets (plus full SHA-256 of casting_product_dataset_v2.zip).",
                "bounded_datasets": "Exact count, total bytes, extension counts, metadata files, and 25 deterministic samples for F:\\Datasets\\MIMII_DUE and F:\\Datasets\\mvtec_ad2.",
            },
            "note": "Lab writes strictly inside F:\\SkripsiIndo\\Lab. All listed roots are read-only protected sources.",
        },
        "windows_subst_mappings": subst_output.splitlines() if subst_output else [],
        "git_repositories": git_repos,
        "roots": roots_data,
    }


def verify_manifest(manifest_path: Path) -> dict[str, Any]:
    baseline = json.loads(manifest_path.read_text(encoding="utf-8"))
    current = build_manifest()

    base_by_id = {r["id"]: r for r in baseline["roots"]}
    curr_by_id = {r["id"]: r for r in current["roots"]}

    discrepancies: list[dict[str, Any]] = []
    root_summaries: list[dict[str, Any]] = []

    for rid, base_root in base_by_id.items():
        curr_root = curr_by_id.get(rid)
        if not curr_root:
            discrepancies.append({"root": rid, "type": "missing_root"})
            continue

        base_files = base_root.get("files", {})
        curr_files = curr_root.get("files", {})

        missing = sorted(set(base_files.keys()) - set(curr_files.keys()))
        added = sorted(set(curr_files.keys()) - set(base_files.keys()))
        changed = []
        for k in sorted(set(base_files.keys()) & set(curr_files.keys())):
            if base_files[k]["hash"] != curr_files[k]["hash"] or base_files[k]["size"] != curr_files[k]["size"]:
                changed.append(k)

        count_mismatch = base_root["file_count"] != curr_root["file_count"]
        bytes_mismatch = base_root["total_bytes"] != curr_root["total_bytes"]

        for m in missing:
            discrepancies.append({"root": rid, "type": "missing_file", "path": m})
        for a in added:
            discrepancies.append({"root": rid, "type": "added_file", "path": a})
        for c in changed:
            discrepancies.append({"root": rid, "type": "modified_file", "path": c})
        if count_mismatch or bytes_mismatch:
            discrepancies.append(
                {
                    "root": rid,
                    "type": "count_or_size_mismatch",
                    "before": {"count": base_root["file_count"], "bytes": base_root["total_bytes"]},
                    "after": {"count": curr_root["file_count"], "bytes": curr_root["total_bytes"]},
                }
            )

        root_summaries.append(
            {
                "root": rid,
                "path": base_root["path"],
                "baseline_file_count": base_root["file_count"],
                "current_file_count": curr_root["file_count"],
                "hashed_entries_checked": len(base_files),
                "missing_count": len(missing),
                "added_count": len(added),
                "changed_count": len(changed),
                "intact": not (missing or added or changed or count_mismatch or bytes_mismatch),
            }
        )

    return {
        "verified_at_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_created_at_utc": baseline["created_at_utc"],
        "all_protected_intact": len(discrepancies) == 0,
        "root_summaries": root_summaries,
        "discrepancies": discrepancies,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture or verify protected research source manifest.")
    parser.add_argument("--output", type=Path, default=DEFAULT_MANIFEST_PATH)
    parser.add_argument("--verify", action="store_true", help="Verify against existing manifest instead of overwriting")
    parser.add_argument("--verify-output", type=Path, default=None, help="Optional path to write verification report JSON")
    args = parser.parse_args()

    if args.verify:
        if not args.output.exists():
            print(f"ERROR: Manifest not found at {args.output}", file=sys.stderr)
            return 2
        report = verify_manifest(args.output)
        if args.verify_output:
            args.verify_output.parent.mkdir(parents=True, exist_ok=True)
            args.verify_output.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return 0 if report["all_protected_intact"] else 1

    manifest = build_manifest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    summary = {
        "manifest_path": str(args.output),
        "created_at_utc": manifest["created_at_utc"],
        "roots": [
            {
                "id": r["id"],
                "exists": r["exists"],
                "file_count": r["file_count"],
                "total_bytes": r["total_bytes"],
                "hashed_entries": len(r.get("files", {})),
                "bounded_buckets": r.get("bounded_buckets", {}),
            }
            for r in manifest["roots"]
        ],
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
