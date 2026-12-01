"""
Read-only artifact adapters for verified research files across Phases A-E.

All reads are validated against approved roots via canonical path resolution.
Partial writes, missing files, and schema anomalies produce explicit warnings
rather than silent fabrication or crashes.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

from app.core.config import LabSettings, settings
from app.security.paths import resolve_relative_in_root


def safe_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def safe_read_json(root_id: str, rel_path: str, cfg: LabSettings = settings) -> Tuple[Optional[Any], Optional[str]]:
    try:
        p = resolve_relative_in_root(root_id, rel_path, cfg)
        if not p.exists():
            return None, f"Missing JSON artifact: {root_id}:{rel_path}"
        return json.loads(p.read_text(encoding="utf-8")), None
    except Exception as exc:
        return None, f"Invalid JSON artifact {root_id}:{rel_path}: {exc}"


def safe_read_yaml(root_id: str, rel_path: str, cfg: LabSettings = settings) -> Tuple[Optional[Any], Optional[str]]:
    try:
        p = resolve_relative_in_root(root_id, rel_path, cfg)
        if not p.exists():
            return None, f"Missing YAML artifact: {root_id}:{rel_path}"
        return yaml.safe_load(p.read_text(encoding="utf-8")), None
    except Exception as exc:
        return None, f"Invalid YAML artifact {root_id}:{rel_path}: {exc}"


def safe_read_csv(
    root_id: str,
    rel_path: str,
    required_columns: Optional[List[str]] = None,
    cfg: LabSettings = settings,
) -> Tuple[List[Dict[str, str]], Optional[str]]:
    try:
        p = resolve_relative_in_root(root_id, rel_path, cfg)
        if not p.exists():
            return [], f"Missing CSV artifact: {root_id}:{rel_path}"
        before = p.stat()
        with p.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                return [], f"Empty CSV header in {root_id}:{rel_path}"
            if required_columns:
                missing_cols = [c for c in required_columns if c not in reader.fieldnames]
                if missing_cols:
                    return [], f"CSV schema mismatch in {root_id}:{rel_path}, missing {missing_cols}"
            rows = [dict(row) for row in reader]
        after = p.stat()
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            return [], f"Artifact changed during read; retry after producer finalizes: {root_id}:{rel_path}"
        if any(None in row or any(value is None for value in row.values()) for row in rows):
            return [], f"Incomplete CSV row; artifact may still be writing: {root_id}:{rel_path}"
        return rows, None
    except Exception as exc:
        return [], f"Failed reading CSV {root_id}:{rel_path}: {exc}"


def safe_read_text(
    root_id: str,
    rel_path: str,
    max_bytes: Optional[int] = None,
    cfg: LabSettings = settings,
) -> Tuple[Optional[str], bool, Optional[str]]:
    """Read read-only text/code/markdown with bounded byte size. Returns (content, truncated, error)."""
    cap = max_bytes or cfg.max_text_preview_bytes
    try:
        p = resolve_relative_in_root(root_id, rel_path, cfg)
        if not p.exists() or not p.is_file():
            return None, False, f"File not found: {root_id}:{rel_path}"
        size = p.stat().st_size
        with p.open("rb") as f:
            raw = f.read(cap)
        truncated = size > cap
        return raw.decode("utf-8", errors="replace"), truncated, None
    except Exception as exc:
        return None, False, str(exc)


def to_float(val: Any) -> Optional[float]:
    if val is None or val == "" or str(val).lower() in {"nan", "inf", "-inf", "none", "null"}:
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def to_int(val: Any) -> Optional[int]:
    if val is None or val == "":
        return None
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return None


def to_bool_int(val: Any) -> int:
    if isinstance(val, bool):
        return 1 if val else 0
    s = str(val).strip().lower()
    return 1 if s in {"1", "true", "yes", "ya"} else 0
