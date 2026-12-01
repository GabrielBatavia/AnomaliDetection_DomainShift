"""
Level 1 System Telemetry, Research Candidate Process Discovery, and Stale Session Detection.

Strictly adheres to privacy & honesty boundaries:
- Only inspects command lines/working directories of processes matching approved
  research paths (never exposes unrelated personal/system command lines).
- Reports explicit unavailable states if NVML or any sensor fails (never fabricates).
- Uses (pid, create_time) uniqueness to avoid PID reuse collisions.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import psutil

from app.core.config import settings
from app.core.websocket_hub import live_hub
from app.database.db import DatabaseManager, db_manager
from app.security.http_guard import sanitize_untrusted_text
from app.security.paths import canonicalize_path, get_windows_subst_map, is_within_root

try:
    import pynvml  # type: ignore

    _HAS_PYNVML = True
except Exception:
    _HAS_PYNVML = False


def _dir_size_fast(path: Path) -> int:
    if not path.exists():
        return 0
    total = 0
    try:
        for entry in os.scandir(path):
            if entry.is_file(follow_symlinks=False):
                total += entry.stat(follow_symlinks=False).st_size
            elif entry.is_dir(follow_symlinks=False):
                total += _dir_size_fast(Path(entry.path))
    except OSError:
        pass
    return total


class TelemetryCollector:
    def __init__(self, db: DatabaseManager = db_manager):
        self.db = db
        self._nvml_initialized = False
        self._nvml_error: Optional[str] = None
        self._last_sample: Dict[str, Any] = {}
        self._last_candidates: List[Dict[str, Any]] = []
        self._storage_cache: Dict[str, Any] = {}
        self._last_storage_check = 0.0
        self._lock = threading.Lock()
        # Prime psutil cpu_percent
        psutil.cpu_percent(interval=None)

    def _ensure_nvml(self) -> bool:
        if self._nvml_initialized:
            return True
        if not _HAS_PYNVML:
            self._nvml_error = "nvidia-ml-py package not installed."
            return False
        try:
            pynvml.nvmlInit()
            self._nvml_initialized = True
            self._nvml_error = None
            return True
        except Exception as exc:
            self._nvml_error = f"NVML unavailable: {exc}"
            return False

    def shutdown(self) -> None:
        if self._nvml_initialized and _HAS_PYNVML:
            try:
                pynvml.nvmlShutdown()
            except Exception:
                pass
            self._nvml_initialized = False

    def sample_once(self) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        now_iso = now.isoformat()
        cpu_pct = float(psutil.cpu_percent(interval=None))
        cores = int(psutil.cpu_count(logical=True) or 1)
        vm = psutil.virtual_memory()

        gpu_info: Dict[str, Any] = {
            "gpu_available": False,
            "gpu_name": None,
            "gpu_util_percent": None,
            "vram_used_bytes": None,
            "vram_total_bytes": None,
            "gpu_temp_c": None,
            "gpu_unavailable_reason": None,
            "gpu_process_pids": [],
        }

        if self._ensure_nvml():
            try:
                handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                name_raw = pynvml.nvmlDeviceGetName(handle)
                gpu_name = name_raw.decode("utf-8", errors="ignore") if isinstance(name_raw, bytes) else str(name_raw)
                util = pynvml.nvmlDeviceGetUtilizationRates(handle)
                mem = pynvml.nvmlDeviceGetMemoryInfo(handle)
                try:
                    temp = float(pynvml.nvmlDeviceGetTemperature(handle, pynvml.NVML_TEMPERATURE_GPU))
                except Exception:
                    temp = None
                try:
                    procs = pynvml.nvmlDeviceGetComputeRunningProcesses(handle)
                    gpu_pids = [int(p.pid) for p in procs]
                except Exception:
                    gpu_pids = []
                gpu_info.update(
                    {
                        "gpu_available": True,
                        "gpu_name": gpu_name,
                        "gpu_util_percent": float(util.gpu),
                        "vram_used_bytes": int(mem.used),
                        "vram_total_bytes": int(mem.total),
                        "gpu_temp_c": temp,
                        "gpu_process_pids": gpu_pids,
                    }
                )
            except Exception as exc:
                gpu_info["gpu_unavailable_reason"] = f"NVML query failed: {exc}"
        else:
            gpu_info["gpu_unavailable_reason"] = self._nvml_error or "NVML unavailable."

        # Disk storage summary (cached every 30s to avoid overhead)
        ts_epoch = now.timestamp()
        if ts_epoch - self._last_storage_check >= 30.0 or not self._storage_cache:
            try:
                du_f = shutil.disk_usage(str(settings.lab_root))
                disk_f_free, disk_f_total = du_f.free, du_f.total
            except OSError:
                disk_f_free, disk_f_total = None, None
            self._storage_cache = {
                "disk_f_free_bytes": disk_f_free,
                "disk_f_total_bytes": disk_f_total,
                "lab_db_bytes": self.db.db_size_bytes(),
                "runtime_logs_bytes": _dir_size_fast(settings.logs_dir),
                "snapshots_bytes": _dir_size_fast(settings.snapshots_dir),
                "exports_bytes": _dir_size_fast(settings.exports_dir),
            }
            self._last_storage_check = ts_epoch

        sample = {
            "recorded_at": now_iso,
            "cpu_percent": cpu_pct,
            "cpu_logical_cores": cores,
            "ram_used_bytes": int(vm.used),
            "ram_total_bytes": int(vm.total),
            "ram_percent": float(vm.percent),
            **gpu_info,
            **self._storage_cache,
        }

        with self._lock:
            self._last_sample = sample

        # Persist bounded telemetry history
        with self.db.write() as conn:
            conn.execute(
                """
                INSERT INTO telemetry_samples (
                    recorded_at, cpu_percent, cpu_logical_cores, ram_used_bytes, ram_total_bytes, ram_percent,
                    gpu_available, gpu_name, gpu_util_percent, vram_used_bytes, vram_total_bytes, gpu_temp_c,
                    gpu_unavailable_reason, disk_f_free_bytes, disk_f_total_bytes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    now_iso,
                    cpu_pct,
                    cores,
                    int(vm.used),
                    int(vm.total),
                    float(vm.percent),
                    1 if gpu_info["gpu_available"] else 0,
                    gpu_info["gpu_name"],
                    gpu_info["gpu_util_percent"],
                    gpu_info["vram_used_bytes"],
                    gpu_info["vram_total_bytes"],
                    gpu_info["gpu_temp_c"],
                    gpu_info["gpu_unavailable_reason"],
                    self._storage_cache.get("disk_f_free_bytes"),
                    self._storage_cache.get("disk_f_total_bytes"),
                ),
            )
            # Enforce bounded telemetry retention
            conn.execute(
                """
                DELETE FROM telemetry_samples
                WHERE id < (SELECT COALESCE(MAX(id), 0) - ? FROM telemetry_samples)
                """,
                (settings.telemetry_max_rows,),
            )

        return sample

    def discover_research_processes(self) -> List[Dict[str, Any]]:
        """
        Inspect running OS processes restricted strictly to approved research directories.
        Unrelated processes are ignored and never recorded or exposed.
        """
        smap = get_windows_subst_map()
        approved_research_paths = [
            canonicalize_path(settings.casting_root, subst_map=smap),
            canonicalize_path(settings.mvtec_exp_root, subst_map=smap),
            canonicalize_path(settings.mimii_repo_root, subst_map=smap),
            canonicalize_path(settings.ai_research_root, subst_map=smap),
        ]
        lab_canon = canonicalize_path(settings.lab_root, subst_map=smap)

        with self.db.read() as conn:
            registered_rows = conn.execute(
                "SELECT pid, create_time, process_record_id, session_id FROM processes WHERE status = 'running'"
            ).fetchall()
        registered_keys = {(int(r["pid"]), round(float(r["create_time"]), 2)) for r in registered_rows}

        candidates: List[Dict[str, Any]] = []
        current_pid = os.getpid()

        for proc in psutil.process_iter(["pid", "name", "create_time", "cpu_percent", "memory_info"]):
            try:
                pid = int(proc.info["pid"])
                if pid == current_pid:
                    continue
                pname = str(proc.info.get("name") or "")
                # Only inspect candidate interpreter/research tool processes for speed & privacy
                if pname.lower() not in {"python.exe", "python3.exe", "pythonw.exe", "node.exe", "cmd.exe", "powershell.exe", "pwsh.exe"}:
                    continue
                ctime = float(proc.info.get("create_time") or 0.0)
                if (pid, round(ctime, 2)) in registered_keys:
                    # Update runtime metrics for explicitly registered process
                    mem_info = proc.info.get("memory_info")
                    candidates.append(
                        {
                            "pid": pid,
                            "create_time": ctime,
                            "name": pname,
                            "classification": "explicitly_registered",
                            "cpu_percent": float(proc.info.get("cpu_percent") or 0.0),
                            "ram_bytes": int(mem_info.rss) if mem_info else 0,
                            "working_dir": "",
                            "cmdline_summary": "[Registered Lab Bridge Process]",
                        }
                    )
                    continue

                cwd = ""
                try:
                    cwd = proc.cwd()
                except Exception:
                    cwd = ""
                matched_scope = None
                if cwd:
                    try:
                        cwd_canon = canonicalize_path(cwd, subst_map=smap)
                        if is_within_root(cwd_canon, lab_canon):
                            continue  # Lab's own processes are not external research runs
                        for arp in approved_research_paths:
                            if is_within_root(cwd_canon, arp):
                                matched_scope = str(arp)
                                break
                    except Exception:
                        pass

                if matched_scope:
                    try:
                        cmdline_joined = " ".join(proc.cmdline())
                    except (psutil.AccessDenied, psutil.NoSuchProcess):
                        cmdline_joined = "[Command unavailable]"
                    mem_info = proc.info.get("memory_info")
                    candidates.append(
                        {
                            "pid": pid,
                            "create_time": ctime,
                            "name": pname,
                            "classification": "candidate_research",
                            "matched_scope": matched_scope,
                            "cpu_percent": float(proc.info.get("cpu_percent") or 0.0),
                            "ram_bytes": int(mem_info.rss) if mem_info else 0,
                            "working_dir": sanitize_untrusted_text(cwd),
                            "cmdline_summary": sanitize_untrusted_text(cmdline_joined[:300]),
                        }
                    )
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        # Reconcile any explicitly registered 'running' processes whose (pid, create_time) vanished unexpectedly
        live_pids = {int(p.pid): float(p.create_time()) for p in psutil.process_iter(["pid", "create_time"]) if p.info.get("create_time")}
        with self.db.write() as conn:
            for r in registered_rows:
                rpid = int(r["pid"])
                rctime = float(r["create_time"])
                alive = rpid in live_pids and abs(live_pids[rpid] - rctime) < 2.0
                if not alive:
                    conn.execute(
                        """
                        UPDATE processes
                        SET status = 'unknown', ended_at = COALESCE(ended_at, ?)
                        WHERE process_record_id = ? AND status = 'running'
                        """,
                        (datetime.now(timezone.utc).isoformat(), r["process_record_id"]),
                    )

        with self._lock:
            self._last_candidates = candidates
        return candidates

    def refresh_stale_sessions(self) -> int:
        cutoff = (datetime.now(timezone.utc) - timedelta(seconds=settings.stale_session_seconds)).isoformat()
        with self.db.write() as conn:
            cur = conn.execute(
                """
                UPDATE agent_sessions
                SET status = 'stale'
                WHERE status IN ('running', 'live')
                  AND is_reconstructed = 0
                  AND COALESCE(last_heartbeat_at, last_event_at, started_at) < ?
                """,
                (cutoff,),
            )
            return cur.rowcount

    def get_latest(self) -> Dict[str, Any]:
        with self._lock:
            sample = dict(self._last_sample)
            candidates = list(self._last_candidates)
        if not sample:
            sample = self.sample_once()
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(sample["recorded_at"])).total_seconds()
        sample["age_seconds"] = max(0, age)
        sample["freshness"] = "live" if age <= max(5, settings.telemetry_interval_sec * 3) else "stale"
        return {"telemetry": sample, "candidate_processes": candidates}


telemetry_collector = TelemetryCollector()


async def telemetry_background_loop(stop_event: asyncio.Event) -> None:
    tick = 0
    while not stop_event.is_set():
        try:
            sample = await asyncio.to_thread(telemetry_collector.sample_once)
            payload: Dict[str, Any] = {"type": "telemetry.update", "telemetry": sample}
            if tick % 2 == 0:
                candidates = await asyncio.to_thread(telemetry_collector.discover_research_processes)
                stale_count = await asyncio.to_thread(telemetry_collector.refresh_stale_sessions)
                payload["candidate_processes"] = candidates
                payload["stale_marked"] = stale_count
            await live_hub.broadcast(payload)
        except Exception:
            import logging
            logging.getLogger("lab.telemetry").exception("Telemetry update failed")
        tick += 1
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=settings.telemetry_interval_sec)
        except asyncio.TimeoutError:
            pass
