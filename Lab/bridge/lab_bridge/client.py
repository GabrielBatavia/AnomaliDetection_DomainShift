import json
import os
import sqlite3
import shutil
import threading
import urllib.error
import urllib.request
from urllib.parse import urlparse
import uuid
from pathlib import Path
from datetime import datetime, timezone


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def atomic_json(path, value):
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    with temporary.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)


class Bridge:
    def __init__(self, root=None, url=None, agent="codex"):
        self.root = Path(root or Path(__file__).resolve().parents[2])
        self.url = (url or os.environ.get("LAB_URL", "http://127.0.0.1:8421")).rstrip("/")
        parsed = urlparse(self.url)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"} or parsed.username or parsed.path:
            raise ValueError("Bridge URL must be a local HTTP origin")
        if agent not in {"codex", "antigravity", "researcher"}:
            raise ValueError("Unknown contributor")
        self.agent = agent
        self.outbox = self.root / "runtime" / "outbox"
        self.outbox.mkdir(parents=True, exist_ok=True)
        self.state = self.root / "runtime" / "bridge.db"
        with sqlite3.connect(self.state) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS producers (session_id TEXT PRIMARY KEY, producer_id TEXT NOT NULL, sequence INTEGER NOT NULL)")

    def request(self, method, path, body=None):
        token_file = self.root / "config" / "tokens.json"
        if not token_file.exists():
            raise ConnectionError("Start Lab once to initialize scoped local tokens. Events remain queued.")
        tokens = json.loads(token_file.read_text(encoding="utf-8"))["tokens"]
        key = "researcher_cli" if self.agent == "researcher" else self.agent
        headers = {"Content-Type": "application/json", "Authorization": "Bearer " + tokens[key]["token"]}
        req = urllib.request.Request(self.url + path, data=json.dumps(body).encode() if body is not None else None, headers=headers, method=method)
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(req, timeout=2) as response:
            return json.load(response)

    def emit(self, session_id, event_type, payload, sync=True):
        eid = uuid.uuid4().hex
        with sqlite3.connect(self.state, timeout=10) as conn:
            conn.execute("BEGIN IMMEDIATE")
            self.prune_acknowledged()
            budget = int(os.environ.get("LAB_OUTBOX_BUDGET_BYTES", 256 * 1024**2))
            occupied = 0
            for path in self.outbox.rglob("*"):
                try:
                    if path.is_file():
                        occupied += path.stat().st_size
                except FileNotFoundError:
                    pass
            if occupied >= budget or shutil.disk_usage(self.outbox).free < 128 * 1024**2:
                raise OSError("Lab outbox capacity reached. Existing events are retained; resolve conflicts/quarantine or archive data before recording more.")
            conn.execute("INSERT OR IGNORE INTO producers VALUES (?, ?, 0)", (session_id, uuid.uuid4().hex))
            producer, sequence = conn.execute("SELECT producer_id,sequence FROM producers WHERE session_id=?", (session_id,)).fetchone()
            event = dict(schema_version="1.0", event_id=eid, session_id=session_id, producer_id=producer, sequence=sequence, occurred_at=timestamp(), agent=self.agent, event_type=event_type, payload=payload)
            if occupied + len(json.dumps(event, allow_nan=False).encode("utf-8")) > budget:
                raise OSError("Event exceeds remaining outbox capacity; existing events are retained")
            atomic_json(self.outbox / f"{producer}-{sequence:012}-{eid}.event.json", event)
            conn.execute("UPDATE producers SET sequence=sequence+1 WHERE session_id=?", (session_id,))
        if sync:
            self.sync()
        return event

    def sync(self):
        counts = dict(accepted=0, duplicate=0, conflict=0, pending=0, quarantined=0, error=None)
        for path in sorted(self.outbox.glob("*.event.json")):
            try:
                event = json.loads(path.read_text(encoding="utf-8"))
            except FileNotFoundError:
                continue
            except PermissionError:
                counts["error"] = "Spool file is busy; retained for retry"
                continue
            except (ValueError, UnicodeError) as exc:
                self.quarantine(path, str(exc))
                counts["quarantined"] += 1
                continue
            try:
                result = self.request("POST", "/api/live/events", event)
            except urllib.error.HTTPError as exc:
                if exc.code in {400, 422}:
                    self.quarantine(path, exc.read().decode("utf-8", errors="replace"))
                    counts["quarantined"] += 1
                    continue
                counts["error"] = f"HTTP {exc.code}; events retained"
                break
            except (OSError, ConnectionError, ValueError) as exc:
                counts["error"] = f"Backend unavailable ({type(exc).__name__}); events retained"
                break
            status = result.get("status")
            if status == "deferred":
                counts["error"] = result.get("detail", "Storage capacity reached; events retained")
                break
            if status in {"accepted", "duplicate", "conflict"}:
                target = self.outbox / ("conflicts" if status == "conflict" else "acked")
                target.mkdir(exist_ok=True)
                try:
                    path.replace(target / path.name)
                except (FileNotFoundError, PermissionError):
                    pass
                counts[status] += 1
            else:
                self.quarantine(path, str(result))
                counts["quarantined"] += 1
        counts["pending"] = len(list(self.outbox.glob("*.event.json")))
        self.prune_acknowledged()
        return counts

    def prune_acknowledged(self):
        metadata = []
        for path in (self.outbox / "acked").glob("*.event.json"):
            try:
                metadata.append((path, path.stat()))
            except (FileNotFoundError, PermissionError):
                pass
        metadata.sort(key=lambda item: item[1].st_mtime)
        files = [p for p, _ in metadata]
        size = sum(s.st_size for _, s in metadata)
        while files and (len(files) > 2000 or size > 64 * 1024**2):
            path = files.pop(0)
            try:
                size -= path.stat().st_size
                path.unlink(missing_ok=True)
            except (FileNotFoundError, PermissionError):
                pass

    def quarantine(self, path, reason):
        directory = self.outbox / "quarantine"
        directory.mkdir(exist_ok=True)
        try:
            path.replace(directory / path.name)
            (directory / (path.name + ".error.txt")).write_text(reason, encoding="utf-8")
        except (FileNotFoundError, PermissionError):
            pass


class LabSession:
    def __init__(self, agent="codex", title="Research task", experiment_id=None, session_id=None, is_integration_test=False, root=None, url=None):
        self.bridge = Bridge(root, url, agent)
        self.id = session_id or uuid.uuid4().hex
        self.title = title
        self.experiment_id = experiment_id
        self.is_integration_test = is_integration_test
        self.stop = threading.Event()

    def emit(self, kind, **payload):
        return self.bridge.emit(self.id, kind, payload)

    def start(self):
        self.emit("session.started", title=self.title, experiment_id=self.experiment_id, is_integration_test=self.is_integration_test)
        return self

    def heartbeat(self):
        return self.emit("session.heartbeat")

    def log(self, message, stream="stdout", severity="info", process_record_id=None):
        return self.emit("log.received", message=message, stream=stream, severity=severity, process_record_id=process_record_id)

    def progress(self, stage, processed, total=None, unit="items", condition_id=None):
        return self.emit("experiment.progress", stage=stage, processed=processed, total=total, unit=unit, condition_id=condition_id, experiment_id=self.experiment_id)

    def record_metric(self, name, value, status="provisional", **kwargs):
        return self.emit("metric.recorded", name=name, value=value, status=status, experiment_id=self.experiment_id, **kwargs)

    def register_artifact(self, artifact_id, root_id, relative_path, logical_type, file_format, file_size_bytes, **kwargs):
        return self.emit("artifact.created", artifact_id=artifact_id, root_id=root_id, relative_path=relative_path, logical_type=logical_type, file_format=file_format, file_size_bytes=file_size_bytes, **kwargs)

    def finish(self, summary="", failed=False):
        self.stop.set()
        return self.emit("session.failed" if failed else "session.completed", summary=summary)

    def __enter__(self):
        self.start()
        def heartbeats():
            while not self.stop.wait(20):
                self.heartbeat()
        self.thread = threading.Thread(target=heartbeats, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.finish(str(exc) if exc else "Completed", failed=exc is not None)
        self.thread.join(timeout=3)
