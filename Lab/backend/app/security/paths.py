"""
Canonical path validation with Windows SUBST and symlink/junction resolution.

Strictly restricts reads to approved research/application roots and restricts
writes exclusively to designated mutable subdirectories inside Lab.
"""

from __future__ import annotations

import ctypes
import os
import string
from pathlib import Path
from typing import Dict, Iterable, Optional

from app.core.config import LabSettings, settings


class PathSecurityError(PermissionError):
    """Raised when a path escapes approved roots or attempts unauthorized writes."""


def get_windows_subst_map() -> Dict[str, Path]:
    """
    Detect Windows SUBST drive mappings (e.g. D:\\ => F:\\) using QueryDosDeviceW.
    Returns mapping of uppercase drive prefix (e.g. 'D:') -> physical Path('F:\\').
    """
    if os.name != "nt":
        return {}
    mapping: Dict[str, Path] = {}
    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    buf = ctypes.create_unicode_buffer(4096)
    for letter in string.ascii_uppercase:
        drive = f"{letter}:"
        res = kernel32.QueryDosDeviceW(drive, buf, len(buf))
        if res > 0:
            target = buf.value
            # SUBST drives resolve to '\??\F:\' or '\??\F:\subdir'
            if target.startswith("\\??\\"):
                physical = target[4:]
                if len(physical) >= 2 and physical[1] == ":":
                    if len(physical) == 2:
                        physical += "\\"
                    mapping[drive] = Path(physical)
    return mapping


def canonicalize_path(raw_path: str | Path, subst_map: Optional[Dict[str, Path]] = None) -> Path:
    """
    Resolve symlinks, junctions, '..' traversal segments, and Windows SUBST aliases
    to a single canonical physical Path.
    """
    if not raw_path or "\x00" in str(raw_path):
        raise PathSecurityError("Empty or null-byte path rejected.")

    p_str = str(raw_path).strip()
    if p_str.startswith("\\\\") and not p_str.startswith("\\\\?\\"):
        raise PathSecurityError("UNC network paths are outside approved local roots.")

    p = Path(p_str)
    # Apply SUBST translation iteratively (max 4 hops to avoid loops)
    smap = subst_map if subst_map is not None else get_windows_subst_map()
    for _ in range(4):
        drive = p.drive.upper()
        if drive in smap:
            physical_base = smap[drive]
            # Strip drive + root slash to append relative tail cleanly
            tail_parts = p.parts[1:] if len(p.parts) > 1 else ()
            p = physical_base.joinpath(*tail_parts)
        else:
            break

    try:
        resolved = Path(os.path.realpath(p))
    except OSError as exc:
        raise PathSecurityError(f"Unable to resolve canonical path: {exc}") from exc
    return resolved


def is_within_root(candidate: Path, root: Path) -> bool:
    try:
        candidate.relative_to(root)
        return True
    except ValueError:
        return False


def validate_approved_read_path(
    raw_path: str | Path,
    cfg: LabSettings = settings,
    allowed_root_ids: Optional[Iterable[str]] = None,
) -> tuple[Path, str]:
    """
    Validate that `raw_path` resolves strictly inside an approved root.
    Returns (canonical_path, root_id).
    """
    smap = get_windows_subst_map()
    candidate = canonicalize_path(raw_path, subst_map=smap)

    roots = cfg.approved_roots
    target_ids = list(allowed_root_ids) if allowed_root_ids is not None else list(roots.keys())

    # Prefer most specific root match (longest canonical root path first)
    ordered = sorted(
        [(rid, canonicalize_path(roots[rid].path, subst_map=smap)) for rid in target_ids if rid in roots],
        key=lambda item: len(str(item[1])),
        reverse=True,
    )

    for rid, root_canon in ordered:
        if is_within_root(candidate, root_canon):
            return candidate, rid

    raise PathSecurityError(f"Path '{candidate}' is outside all approved research/application roots.")


def resolve_relative_in_root(
    root_id: str,
    relative_path: str | Path,
    cfg: LabSettings = settings,
) -> Path:
    """
    Safely join a relative path to an approved root and verify canonical containment
    (rejecting '../' traversal, absolute escapes, and cross-root junctions).
    """
    if not relative_path or "\x00" in str(relative_path):
        raise PathSecurityError("Invalid relative path.")
    rel = Path(relative_path)
    if rel.is_absolute() or rel.drive:
        raise PathSecurityError("Absolute paths are not allowed where relative paths are expected.")

    if root_id not in cfg.approved_roots:
        raise PathSecurityError(f"Unknown root_id '{root_id}'.")

    smap = get_windows_subst_map()
    root_canon = canonicalize_path(cfg.approved_roots[root_id].path, subst_map=smap)
    candidate = canonicalize_path(root_canon / rel, subst_map=smap)

    if not is_within_root(candidate, root_canon):
        raise PathSecurityError(f"Relative path '{relative_path}' escapes root '{root_id}'.")
    if root_id == "lab_root":
        public_dirs = ("workspace/attachments", "exports", "snapshots", "docs")
        if not any(is_within_root(candidate, canonicalize_path(root_canon / d, smap)) for d in public_dirs):
            raise PathSecurityError("Lab configuration, database, environment and runtime files are private.")
    if any(part.lower() in {".git", ".venv", "venv", "node_modules"} or part.lower().startswith(".env") for part in rel.parts):
        raise PathSecurityError("Environment and repository internals are private.")
    return candidate


def validate_lab_write_path(raw_path: str | Path, cfg: LabSettings = settings) -> Path:
    """
    Ensure write operations are strictly confined to mutable directories inside Lab
    (workspace/, runtime/, snapshots/, exports/, backups/, config/).
    Protected research roots and Lab source/code directories are never writable via API.
    """
    smap = get_windows_subst_map()
    candidate = canonicalize_path(raw_path, subst_map=smap)
    mutable_roots = [
        canonicalize_path(cfg.lab_root / "workspace", subst_map=smap),
        canonicalize_path(cfg.lab_root / "runtime", subst_map=smap),
        canonicalize_path(cfg.lab_root / "snapshots", subst_map=smap),
        canonicalize_path(cfg.lab_root / "exports", subst_map=smap),
        canonicalize_path(cfg.lab_root / "backups", subst_map=smap),
        canonicalize_path(cfg.lab_root / "config", subst_map=smap),
    ]
    for mroot in mutable_roots:
        if is_within_root(candidate, mroot):
            return candidate
    raise PathSecurityError(f"Write access denied outside Lab mutable directories: '{candidate}'.")
