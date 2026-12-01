"""Local state bundles with consistent SQLite, file digests and staged restoration."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import stat
import tempfile
from datetime import datetime, timezone
import zipfile
from contextlib import closing
from app.core.config import settings
from app.database.db import db_manager

MAX_BYTES = 5 * 1024**3
DATA_ROOTS = ("workspace/attachments", "snapshots", "exports")
APP_ROOTS = ("backend/app", "backend/migrations", "bridge/lab_bridge", "frontend/src", "frontend/public", "scripts", "docs", "tests")
APP_FILES = ("README.md", "AGENTS.md", "LAB_INTEGRATION.md", "backend/requirements.txt", "frontend/package.json", "frontend/package-lock.json", "frontend/index.html", "frontend/tsconfig.json", "frontend/vite.config.ts", "Launch Lab.bat", "Stop Lab.bat", "Setup Lab.bat")


def safe_path(root, relative):
    parts = PurePosixPath(relative).parts
    if not parts or "\\" in relative or any(p in {".", ".."} or ":" in p or p.endswith((".", " ")) for p in parts) or PurePosixPath(relative).is_absolute():
        raise ValueError("Unsafe bundle path")
    base = Path(root).resolve()
    target = base.joinpath(*parts)
    if not target.resolve().is_relative_to(base):
        raise ValueError("Bundle path escapes its destination")
    for parent in (target, *target.parents):
        if parent == base:
            break
        if parent.exists() and (parent.is_symlink() or getattr(parent.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError("Reparse points are not allowed in backup paths")
    return target


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def archive_path(filename, root=None):
    directory = root or settings.backups_dir
    if Path(filename).name != filename or not filename.startswith("lab_bundle_") or not filename.endswith(".zip") or ":" in filename:
        raise ValueError("Invalid bundle filename")
    return safe_path(directory, filename)


def create_bundle(db=db_manager, root=None, backups_dir=None):
    root = Path(root or settings.lab_root).resolve()
    backups = Path(backups_dir or settings.backups_dir)
    backups.mkdir(parents=True, exist_ok=True)
    runtime = root / "runtime"
    runtime.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dest = backups / f"lab_bundle_{stamp}.zip"
    temporary = dest.with_suffix(".tmp")
    try:
        with db._write_lock, tempfile.TemporaryDirectory(prefix="bundle-", dir=runtime) as staging:
            database = db.create_backup(Path(staging), "bundle")
            entries = [(database, "workspace/database/lab.db")]
            for name in DATA_ROOTS + APP_ROOTS:
                directory = safe_path(root, name)
                if directory.exists():
                    for path in sorted(directory.rglob("*")):
                        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                            safe_path(root, path.relative_to(root).as_posix())
                            relative = path.relative_to(root).as_posix()
                            entries.append((path, ("application/" if name in APP_ROOTS else "") + relative))
            for name in APP_FILES:
                path = safe_path(root, name)
                if path.is_file():
                    entries.append((path, "application/" + name))
            if sum(p.stat().st_size for p, _ in entries) > MAX_BYTES:
                raise ValueError("Bundle exceeds the 5 GiB uncompressed limit; use the documented offline backup procedure")
            files = {}
            with zipfile.ZipFile(temporary, "x", zipfile.ZIP_DEFLATED) as bundle:
                for path, relative in entries:
                    before = path.stat()
                    checksum = hashlib.sha256()
                    with path.open("rb") as source, bundle.open(relative, "w") as target:
                        while chunk := source.read(1024 * 1024):
                            checksum.update(chunk); target.write(chunk)
                    after = path.stat()
                    if before.st_size != after.st_size or before.st_mtime_ns != after.st_mtime_ns:
                        raise ValueError("A file changed while backing up; retry once the write finishes")
                    files[relative] = {"sha256": checksum.hexdigest(), "bytes": before.st_size}
                manifest = {"format": "lab-state-bundle-v1", "created_at": datetime.now(timezone.utc).isoformat(), "files": files, "excludes": ["tokens", "environments", "node_modules", "runtime/outbox", "protected research sources"], "application_restore": "Source files are included for offline recovery; live restoration only restores workspace data."}
                bundle.writestr("manifest.json", json.dumps(manifest, indent=2))
            with zipfile.ZipFile(temporary) as verification:
                if verification.testzip() is not None:
                    raise ValueError("Backup ZIP checksum verification failed")
        os.replace(temporary, dest)
        return dest
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def restore_bundle(filename, db=db_manager, root=None, backups_dir=None):
    root = Path(root or settings.lab_root).resolve()
    source = archive_path(filename, backups_dir or settings.backups_dir)
    runtime = root / "runtime"
    runtime.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="restore-", dir=runtime) as staging:
        staging = Path(staging)
        with zipfile.ZipFile(source) as bundle:
            infos = bundle.infolist()
            names = [i.filename for i in infos]
            if len(names) > 50000 or len({n.casefold() for n in names}) != len(names) or sum(i.file_size for i in infos) > MAX_BYTES:
                raise ValueError("Duplicate entries or excessive bundle size")
            if "manifest.json" not in names or bundle.getinfo("manifest.json").file_size > 10 * 1024**2:
                raise ValueError("Bundle manifest is missing or too large")
            manifest = json.loads(bundle.read("manifest.json"))
            if manifest.get("format") != "lab-state-bundle-v1" or set(manifest.get("files", {})) != set(names) - {"manifest.json"}:
                raise ValueError("Bundle manifest does not match archive entries")
            if "workspace/database/lab.db" not in manifest["files"]:
                raise ValueError("Bundle does not contain a database")
            for info in infos:
                if info.filename == "manifest.json":
                    continue
                name = info.filename
                if not (name == "workspace/database/lab.db" or any(name.startswith(p + "/") for p in DATA_ROOTS) or name.startswith("application/")) or stat.S_ISLNK(info.external_attr >> 16):
                    raise ValueError("Disallowed bundle entry")
                target = safe_path(staging, name)
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.open(info) as stream, target.open("xb") as output:
                    shutil.copyfileobj(stream, output, 1024 * 1024)
                item = manifest["files"][name]
                if target.stat().st_size != item["bytes"] or digest(target) != item["sha256"]:
                    raise ValueError("Bundle digest mismatch: " + name)
        database = staging / "workspace/database/lab.db"
        with closing(sqlite3.connect(database)) as conn, db.read() as current:
            if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or conn.execute("PRAGMA foreign_key_check").fetchone():
                raise ValueError("Bundle database integrity failed")
            required = {r[0] for r in current.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
            actual = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not required.issubset(actual):
                raise ValueError("Bundle schema is incompatible with this application; use its matching application sources offline")
            if conn.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0] != current.execute("SELECT MAX(version) FROM schema_migrations").fetchone()[0]:
                raise ValueError("Bundle migration version does not match this application")
        with db._write_lock:
            recovery = create_bundle(db, root, backups_dir)
            restored = 0
            for name in manifest["files"]:
                if not any(name.startswith(p + "/") for p in DATA_ROOTS):
                    continue
                target = safe_path(root, name)
                target.parent.mkdir(parents=True, exist_ok=True)
                temporary = target.with_name(target.name + ".restore-tmp")
                shutil.copyfile(staging / name, temporary)
                os.replace(temporary, target)
                restored += 1
            db.restore_backup(database)
        return {"status": "restored", "files_restored": restored, "recovery_bundle": recovery.name, "notice": "Application source, tokens, pending events and protected research sources were not overwritten. Extra current files were retained."}
