"""
SQLite connection, migration runner, transaction management, FTS indexing, and backup/restore.
"""

from __future__ import annotations

import shutil
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator, Iterable, Optional

from app.core.config import LabSettings, settings


class DatabaseManager:
    def __init__(self, db_path: Optional[Path] = None, migrations_dir: Optional[Path] = None):
        self.db_path = db_path or settings.db_path
        self.migrations_dir = migrations_dir or settings.migrations_dir
        self._write_lock = threading.RLock()

    def connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), timeout=15.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA busy_timeout = 10000;")
        return conn

    @contextmanager
    def read(self) -> Generator[sqlite3.Connection, None, None]:
        conn = self.connect()
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def write(self) -> Generator[sqlite3.Connection, None, None]:
        with self._write_lock:
            conn = self.connect()
            try:
                conn.execute("BEGIN IMMEDIATE;")
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def apply_migrations(self) -> list[str]:
        """Run all unapplied *.sql migrations in numeric order."""
        applied_now: list[str] = []
        if not self.migrations_dir.exists():
            raise FileNotFoundError(f"Migrations directory missing: {self.migrations_dir}")

        migration_files = sorted(self.migrations_dir.glob("*.sql"))
        with self.write() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    version INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    applied_at TEXT NOT NULL
                );
                """
            )
            existing = {
                row["version"]
                for row in conn.execute("SELECT version FROM schema_migrations").fetchall()
            }
            for mf in migration_files:
                prefix = mf.stem.split("_", 1)[0]
                if not prefix.isdigit():
                    continue
                version = int(prefix)
                if version in existing:
                    continue
                sql = mf.read_text(encoding="utf-8")
                conn.executescript("BEGIN IMMEDIATE;\n" + sql)
                conn.execute(
                    "INSERT INTO schema_migrations (version, name, applied_at) VALUES (?, ?, ?)",
                    (version, mf.name, datetime.now(timezone.utc).isoformat()),
                )
                applied_now.append(mf.name)
        return applied_now

    def upsert_search_entry(
        self,
        conn: sqlite3.Connection,
        entity_type: str,
        entity_id: str,
        title: str,
        subtitle: str,
        body: str,
    ) -> None:
        conn.execute(
            "DELETE FROM search_index WHERE entity_type = ? AND entity_id = ?",
            (entity_type, entity_id),
        )
        conn.execute(
            "INSERT INTO search_index (entity_type, entity_id, title, subtitle, body) VALUES (?, ?, ?, ?, ?)",
            (entity_type, entity_id, title or "", subtitle or "", body or ""),
        )

    def create_backup(self, backups_dir: Optional[Path] = None, label: str = "manual") -> Path:
        target_dir = backups_dir or settings.backups_dir
        target_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        safe_label = "".join(c if c.isalnum() or c in "-_" else "_" for c in label)[:40]
        dest = target_dir / f"lab_backup_{stamp}_{safe_label}.db"
        with self._write_lock:
            src = self.connect()
            dst = sqlite3.connect(str(dest))
            try:
                src.backup(dst)
            finally:
                dst.close()
                src.close()
        return dest

    def restore_backup(self, backup_file: Path) -> None:
        if not backup_file.exists():
            raise FileNotFoundError(f"Backup file not found: {backup_file}")
        # Validate integrity of backup sqlite file first
        chk = sqlite3.connect(str(backup_file))
        try:
            res = chk.execute("PRAGMA integrity_check;").fetchone()
            if not res or res[0] != "ok":
                raise ValueError(f"Backup failed integrity_check: {res}")
        finally:
            chk.close()

        with self._write_lock:
            # Close WAL if present and copy safely via sqlite backup API
            src = sqlite3.connect(str(backup_file))
            dst = sqlite3.connect(str(self.db_path))
            try:
                src.backup(dst)
            finally:
                dst.close()
                src.close()

    def db_size_bytes(self) -> int:
        if not self.db_path.exists():
            return 0
        total = self.db_path.stat().st_size
        for suffix in ("-wal", "-shm"):
            side = Path(str(self.db_path) + suffix)
            try:
                total += side.stat().st_size
            except FileNotFoundError:
                pass
        return total


db_manager = DatabaseManager()


def get_db() -> DatabaseManager:
    return db_manager


def record_activity(
    conn: sqlite3.Connection,
    activity_type: str,
    contributor_id: str,
    summary: str,
    entity_type: str = "",
    entity_id: str = "",
    metadata: Optional[dict[str, Any]] = None,
    occurred_at: Optional[str] = None,
) -> None:
    import json

    conn.execute(
        """
        INSERT INTO activity_feed (activity_type, contributor_id, summary, entity_type, entity_id, metadata_json, occurred_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            activity_type,
            contributor_id,
            summary,
            entity_type,
            entity_id,
            json.dumps(metadata or {}),
            occurred_at or datetime.now(timezone.utc).isoformat(),
        ),
    )
