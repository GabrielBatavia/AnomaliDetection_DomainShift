"""
Debounced file watcher for:
1. Lab outbox spool directory (runtime/outbox/*.event.json) -> immediate offline replay
2. Approved active research directory (read-only artifact change detection)
"""

from __future__ import annotations

import threading
import time
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

from app.core.config import settings
from app.core.websocket_hub import live_hub
from app.database.db import db_manager, record_activity
from app.services.event_processor import sync_outbox_directory
from app.security.paths import resolve_relative_in_root, PathSecurityError


class _OutboxHandler(FileSystemEventHandler):
    def __init__(self, debounce_sec: float = 0.25):
        self._debounce = debounce_sec
        self._timer: Optional[threading.Timer] = None
        self._lock = threading.Lock()

    def _trigger(self) -> None:
        try:
            res = sync_outbox_directory()
            if res["processed"] > 0:
                live_hub.broadcast_threadsafe({"type": "outbox.synced", "summary": res})
        except Exception:
            logging.getLogger("lab.watcher").exception("Outbox synchronization failed; pending files retained")

    def on_any_event(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        name = Path(str(event.src_path)).name
        destination = Path(str(getattr(event, "dest_path", ""))).name
        if not name.endswith(".event.json") and not destination.endswith(".event.json"):
            return
        with self._lock:
            if self._timer:
                self._timer.cancel()
            self._timer = threading.Timer(self._debounce, self._trigger)
            self._timer.daemon = True
            self._timer.start()


class _ResearchReadOnlyWatchHandler(FileSystemEventHandler):
    """
    Read-only artifact observer on approved research directories.
    NEVER modifies files; NEVER auto-creates new active scientific experiments;
    records artifact discovery/change events in the artifact registry.
    """

    def __init__(self, root_id: str, root_path: Path, debounce_sec: float = 1.0):
        self.root_id = root_id
        self.root_path = root_path
        self._debounce = debounce_sec
        self._pending: Dict[str, str] = {}
        self._timer: Optional[threading.Timer] = None
        self._lock = threading.Lock()

    def _flush(self) -> None:
        with self._lock:
            batch = dict(self._pending)
            self._pending.clear()
        if not batch:
            return

        now_iso = datetime.now(timezone.utc).isoformat()
        updates = []
        with db_manager.write() as conn:
            for src_path_str, ev_type in batch.items():
                p = Path(src_path_str)
                try:
                    rel = p.relative_to(self.root_path).as_posix()
                except ValueError:
                    continue
                if any(part in {"__pycache__", ".git", ".venv", ".pytest_cache"} for part in Path(rel).parts):
                    continue
                if p.suffix.lower() in {".tmp", ".part", ".swp"}:
                    continue
                try:
                    p = resolve_relative_in_root(self.root_id, rel)
                except PathSecurityError:
                    continue

                exists = p.exists() and p.is_file()
                if exists:
                    try:
                        st = p.stat()
                        size = st.st_size
                        mtime_iso = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat()
                    except OSError:
                        continue
                    existing = conn.execute(
                        "SELECT artifact_id, file_size_bytes, modified_at FROM artifacts WHERE root_id = ? AND relative_path = ?",
                        (self.root_id, rel),
                    ).fetchone()
                    if existing:
                        if existing["file_size_bytes"] == size and existing["modified_at"] == mtime_iso:
                            continue
                        conn.execute(
                            """
                            UPDATE artifacts
                            SET file_size_bytes = ?, modified_at = ?, state = 'changed', verification_status = 'pending_validation'
                            WHERE artifact_id = ?
                            """,
                            (size, mtime_iso, existing["artifact_id"]),
                        )
                        updates.append({"relative_path": rel, "state": "changed"})
                    else:
                        art_id = f"watch_{self.root_id}_{abs(hash(rel))}"
                        conn.execute(
                            """
                            INSERT OR IGNORE INTO artifacts (
                                artifact_id, logical_type, research_phase, experiment_id, root_id,
                                relative_path, file_format, file_size_bytes, modified_at,
                                source_status, verification_status, state
                            ) VALUES (?, 'observed_file', 'watched', NULL, ?, ?, ?, ?, ?, 'filesystem_observed', 'pending_validation', 'discovered')
                            """,
                            (art_id, self.root_id, rel, p.suffix.lstrip(".") or "bin", size, mtime_iso),
                        )
                        updates.append({"relative_path": rel, "state": "discovered"})
                else:
                    conn.execute(
                        "UPDATE artifacts SET state = 'missing' WHERE root_id = ? AND relative_path = ?",
                        (self.root_id, rel),
                    )
                    updates.append({"relative_path": rel, "state": "missing"})

            if updates:
                record_activity(
                    conn,
                    "artifact.filesystem_observed",
                    "system",
                    f"Observed {len(updates)} file update(s) in {self.root_id}",
                    "artifact_root",
                    self.root_id,
                    {"samples": updates[:5]},
                    now_iso,
                )

        if updates:
            live_hub.broadcast_threadsafe({"type": "artifacts.observed", "root_id": self.root_id, "updates": updates})

    def on_any_event(self, event: FileSystemEvent) -> None:
        if event.is_directory or event.event_type not in {"created", "modified", "deleted", "moved"}:
            return
        with self._lock:
            self._pending[str(event.src_path)] = event.event_type
            if getattr(event, "dest_path", None):
                self._pending[str(event.dest_path)] = "created"
            if self._timer:
                self._timer.cancel()
            self._timer = threading.Timer(self._debounce, self._flush)
            self._timer.daemon = True
            self._timer.start()


class LabWatchService:
    def __init__(self) -> None:
        self._observer: Optional[Observer] = None

    def start(self) -> None:
        if self._observer is not None:
            return
        settings.outbox_dir.mkdir(parents=True, exist_ok=True)
        obs = Observer()
        obs.schedule(_OutboxHandler(), str(settings.outbox_dir), recursive=False)
        if settings.casting_root.exists():
            obs.schedule(
                _ResearchReadOnlyWatchHandler("casting_active", settings.casting_root),
                str(settings.casting_root),
                recursive=True,
            )
        obs.daemon = True
        obs.start()
        self._observer = obs

    def stop(self) -> None:
        if self._observer is not None:
            self._observer.stop()
            self._observer.join(timeout=3.0)
            self._observer = None


watch_service = LabWatchService()
