"""
Idempotent event ingestion, outbox spool replay, invalid-event quarantine, and
live state reconciliation.
"""

from __future__ import annotations

import json
import re
import sqlite3
import uuid
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from pydantic import ValidationError

from app.core.config import settings
from app.core.websocket_hub import live_hub
from app.database.db import DatabaseManager, db_manager, record_activity
from app.schemas.events import LabEvent
from app.security.http_guard import sanitize_markdown_html, sanitize_untrusted_text
from app.security.paths import resolve_relative_in_root

_sync_lock = threading.Lock()


def _blocks_to_plain_text(blocks: list[dict[str, Any]]) -> str:
    parts: list[str] = []
    for b in blocks:
        if isinstance(b.get("content"), str):
            parts.append(b["content"])
        elif isinstance(b.get("content"), list):
            for span in b["content"]:
                if isinstance(span, dict) and isinstance(span.get("text"), str):
                    parts.append(span["text"])
        if isinstance(b.get("children"), list):
            parts.append(_blocks_to_plain_text(b["children"]))
    return " ".join(p for p in parts if p).strip()


def _slugify(title: str, fallback: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or fallback


class EventIngestionResult:
    def __init__(self, event_id: str, status: str, detail: str = ""):
        self.event_id = event_id
        self.status = status  # accepted | duplicate | conflict | rejected
        self.detail = detail

    def to_dict(self) -> Dict[str, Any]:
        return {"event_id": self.event_id, "status": self.status, "detail": self.detail}


def ingest_raw_event(
    raw_data: Dict[str, Any],
    db: DatabaseManager = db_manager,
    broadcast: bool = True,
    authenticated_contributor: Optional[str] = None,
) -> EventIngestionResult:
    """
    Validate and idempotently ingest a single LabEvent dict.
    - Deduplicates by unique event_id.
    - Enforces authenticated contributor identity if provided via API token.
    - Preserves out-of-order sequence numbers (updates session last_event_at only if newer).
    - Never allows agent events to approve decisions or alter protected evidence.
    """
    if not isinstance(raw_data, dict):
        return EventIngestionResult("unknown", "rejected", "Event must be a JSON object")
    raw_id = str(raw_data.get("event_id") or "unknown")
    try:
        ev = LabEvent.model_validate(raw_data)
    except ValidationError as exc:
        return EventIngestionResult(raw_id, "rejected", f"Schema validation failed: {exc.errors()[0]['msg']}")

    if authenticated_contributor and authenticated_contributor != "researcher":
        if ev.agent != authenticated_contributor:
            return EventIngestionResult(
                ev.event_id,
                "rejected",
                f"Agent attribution '{ev.agent}' does not match authenticated token '{authenticated_contributor}'.",
            )

    ingested_at = datetime.now(timezone.utc).isoformat()
    result_status = "accepted"
    detail_msg = ""

    if ev.event_type.startswith("artifact."):
        try:
            resolve_relative_in_root(ev.payload["root_id"], ev.payload["relative_path"])
        except PermissionError as exc:
            return EventIngestionResult(ev.event_id, "rejected", str(exc))
    if ev.event_type in {"page.created", "page.updated"}:
        from app.api.workspace import validate_blocks
        from fastapi import HTTPException
        try:
            with db.read() as validation_conn:
                validate_blocks(ev.payload["blocks"], validation_conn)
        except HTTPException as exc:
            return EventIngestionResult(ev.event_id, "rejected", str(exc.detail))
    def sanitize_payload(value):
        if isinstance(value, str):
            return sanitize_untrusted_text(value)
        if isinstance(value, dict):
            return {key: sanitize_payload(item) for key, item in value.items()}
        if isinstance(value, list):
            return [sanitize_payload(item) for item in value]
        return value
    ev.payload = sanitize_payload(ev.payload)

    with db.write() as conn:
        existing = conn.execute(
            "SELECT event_id FROM events WHERE event_id = ?", (ev.event_id,)
        ).fetchone()
        if existing is not None:
            return EventIngestionResult(ev.event_id, "duplicate", "Event already ingested.")
        from app.services.storage import storage_status
        storage = storage_status(db)
        if storage["event_ingestion_paused"]:
            return EventIngestionResult(ev.event_id, "deferred", storage["reason"])
        if conn.execute("SELECT 1 FROM events WHERE session_id=? AND producer_id=? AND sequence=?", (ev.session_id, ev.producer_id, ev.sequence)).fetchone():
            return EventIngestionResult(ev.event_id, "rejected", "Producer sequence was already used by a different event ID")

        owner = conn.execute("SELECT agent_id FROM agent_sessions WHERE session_id=?", (ev.session_id,)).fetchone()
        if owner and owner["agent_id"] != ev.agent:
            return EventIngestionResult(ev.event_id, "rejected", "Session belongs to another contributor")
        if ev.event_type in {"finding.created", "claim.proposed"}:
            table, key, prop = ("review_findings", "finding_id", "finding_id") if ev.event_type == "finding.created" else ("review_claims", "claim_id", "claim_id")
            if conn.execute(f"SELECT 1 FROM {table} WHERE {key}=?", (ev.payload[prop],)).fetchone():
                return EventIngestionResult(ev.event_id, "rejected", "Original review evidence cannot be replaced")

        conn.execute(
            """
            INSERT INTO events (event_id, schema_version, session_id, producer_id, sequence, occurred_at, ingested_at, agent, event_type, payload_json)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ev.event_id,
                ev.schema_version,
                ev.session_id,
                ev.producer_id,
                ev.sequence,
                ev.occurred_at,
                ingested_at,
                ev.agent,
                ev.event_type,
                json.dumps(ev.payload),
            ),
        )

        # Ensure session row exists even if events arrive out-of-order before session.started
        sess_row = conn.execute(
            "SELECT * FROM agent_sessions WHERE session_id = ?", (ev.session_id,)
        ).fetchone()
        if sess_row is None:
            is_test = 1 if (ev.event_type == "session.started" and ev.payload.get("is_integration_test")) else 0
            title = ev.payload.get("title", f"Session {ev.session_id}") if ev.event_type == "session.started" else f"Session {ev.session_id}"
            conn.execute(
                """
                INSERT INTO agent_sessions (
                    session_id, agent_id, title, description, objective, experiment_id,
                    session_kind, is_reconstructed, is_integration_test, sanitized_prompt_ref,
                    status, started_at, last_heartbeat_at, last_event_at
                ) VALUES (?, ?, ?, ?, ?, ?, 'live_bridge', 0, ?, ?, 'running', ?, ?, ?)
                """,
                (
                    ev.session_id,
                    ev.agent,
                    sanitize_untrusted_text(title),
                    sanitize_untrusted_text(str(ev.payload.get("description", ""))),
                    sanitize_untrusted_text(str(ev.payload.get("objective", ""))),
                    ev.payload.get("experiment_id"),
                    is_test,
                    sanitize_untrusted_text(str(ev.payload.get("sanitized_prompt_ref", ""))),
                    ev.occurred_at,
                    ev.occurred_at,
                    ev.occurred_at,
                ),
            )
            db.upsert_search_entry(
                conn,
                "session",
                ev.session_id,
                title,
                f"{ev.agent} | live_bridge",
                f"{ev.payload.get('description', '')} {ev.payload.get('objective', '')}",
            )

        # Apply type-specific state projection
        p = ev.payload
        if ev.event_type in {"task.created", "task.updated"}:
            conn.execute("INSERT INTO session_tasks (session_id,task_id,title,status,notes,updated_at) VALUES (?,?,?,?,?,?) ON CONFLICT(session_id,task_id) DO UPDATE SET title=excluded.title,status=excluded.status,notes=excluded.notes,updated_at=excluded.updated_at WHERE excluded.updated_at>=session_tasks.updated_at", (ev.session_id,p["task_id"],p["title"],p["status"],p["notes"],ev.occurred_at))

        elif ev.event_type == "claim.proposed":
            conn.execute("INSERT OR IGNORE INTO proposed_claims (claim_id,statement,evidence,limitations,proposed_by,session_id,created_at) VALUES (?,?,?,?,?,?,?)", (p["claim_id"],p["statement"],p["evidence"],p["limitations"],ev.agent,ev.session_id,ev.occurred_at))
            db.upsert_search_entry(conn,"proposed_claim",p["claim_id"],p["statement"],"Proposed; not independently verified",p["evidence"])

        elif ev.event_type == "session.started":
            conn.execute(
                """
                UPDATE agent_sessions
                SET title = ?, description = ?, objective = ?, experiment_id = COALESCE(?, experiment_id),
                    is_integration_test = ?, sanitized_prompt_ref = ?, started_at = MIN(started_at, ?),
                    last_heartbeat_at = COALESCE(last_heartbeat_at, ?), last_event_at = MAX(COALESCE(last_event_at, ''), ?)
                WHERE session_id = ?
                """,
                (
                    sanitize_untrusted_text(p["title"]),
                    sanitize_untrusted_text(p.get("description", "")),
                    sanitize_untrusted_text(p.get("objective", "")),
                    p.get("experiment_id"),
                    1 if p.get("is_integration_test") else 0,
                    sanitize_untrusted_text(p.get("sanitized_prompt_ref", "")),
                    ev.occurred_at,
                    ev.occurred_at,
                    ev.occurred_at,
                    ev.session_id,
                ),
            )
            record_activity(
                conn,
                "session.started",
                ev.agent,
                f"{ev.agent} started session: {p['title']}",
                "session",
                ev.session_id,
                {"is_integration_test": p.get("is_integration_test", False)},
                ev.occurred_at,
            )

        elif ev.event_type == "session.heartbeat":
            conn.execute(
                """
                UPDATE agent_sessions
                SET last_heartbeat_at = MAX(COALESCE(last_heartbeat_at, ''), ?),
                    last_event_at = MAX(COALESCE(last_event_at, ''), ?),
                    current_stage = CASE WHEN ? != '' THEN ? ELSE current_stage END,
                    status = CASE WHEN status IN ('stale','disconnected','idle') THEN 'running' ELSE status END
                WHERE session_id = ?
                """,
                (ev.occurred_at, ev.occurred_at, p.get("stage", ""), p.get("stage", ""), ev.session_id),
            )

        elif ev.event_type in ("session.completed", "session.failed", "session.interrupted"):
            new_status = ev.event_type.split(".", 1)[1]
            conn.execute(
                """
                UPDATE agent_sessions
                SET status = ?, ended_at = MAX(COALESCE(ended_at, ''), ?),
                    last_event_at = MAX(COALESCE(last_event_at, ''), ?)
                WHERE session_id = ?
                """,
                (new_status, ev.occurred_at, ev.occurred_at, ev.session_id),
            )
            record_activity(
                conn,
                ev.event_type,
                ev.agent,
                f"Session {ev.session_id} marked {new_status}: {p.get('summary') or p.get('exit_reason') or ''}".strip(),
                "session",
                ev.session_id,
                {},
                ev.occurred_at,
            )

        elif ev.event_type == "process.started":
            conn.execute(
                """
                INSERT OR IGNORE INTO processes (
                    process_record_id, pid, create_time, session_id, agent_id,
                    process_name, working_dir, sanitized_cmdline, classification, status, started_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'explicitly_registered', 'running', ?)
                """,
                (
                    p["process_record_id"],
                    p["pid"],
                    p["create_time"],
                    ev.session_id,
                    ev.agent,
                    sanitize_untrusted_text(p["process_name"]),
                    sanitize_untrusted_text(p.get("working_dir", "")),
                    sanitize_untrusted_text(p.get("sanitized_cmdline", "")),
                    ev.occurred_at,
                ),
            )

        elif ev.event_type == "process.exited":
            conn.execute(
                """
                UPDATE processes
                SET status = ?, ended_at = ?, exit_code = ?
                WHERE process_record_id = ? AND session_id = ? AND pid = ? AND create_time = ?
                """,
                (p.get("status", "exited"), ev.occurred_at, p.get("exit_code"), p["process_record_id"], ev.session_id, p["pid"], p["create_time"]),
            )

        elif ev.event_type == "log.received":
            conn.execute(
                """
                INSERT INTO log_entries (session_id, process_record_id, stream, severity, message, occurred_at, ingested_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ev.session_id,
                    p.get("process_record_id"),
                    p["stream"],
                    p["severity"],
                    sanitize_untrusted_text(p["message"]),
                    ev.occurred_at,
                    ingested_at,
                ),
            )

        elif ev.event_type == "experiment.progress":
            conn.execute(
                """
                UPDATE agent_sessions
                SET current_stage = ?, progress_processed = ?, progress_total = ?, progress_unit = ?,
                    last_event_at = MAX(COALESCE(last_event_at, ''), ?)
                WHERE session_id = ?
                """,
                (
                    sanitize_untrusted_text(p["stage"]),
                    p["processed"],
                    p.get("total"),
                    p.get("unit", "items"),
                    ev.occurred_at,
                    ev.session_id,
                ),
            )

        elif ev.event_type == "metric.recorded":
            conn.execute(
                """
                INSERT INTO live_metrics (
                    session_id, experiment_id, metric_name, metric_value, status,
                    step, sample_count, class_counts_json, recorded_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ev.session_id,
                    p.get("experiment_id"),
                    p["name"],
                    p["value"],
                    p["status"],
                    p.get("step"),
                    p.get("sample_count"),
                    json.dumps(p.get("class_counts", {})),
                    ev.occurred_at,
                ),
            )

        elif ev.event_type in ("artifact.created", "artifact.verified"):
            # Validate relative path does not traverse outside approved root
            resolve_relative_in_root(p["root_id"], p["relative_path"])
            art_state = "verified" if ev.event_type == "artifact.verified" else "discovered"
            conn.execute(
                """
                INSERT INTO artifacts (
                    artifact_id, logical_type, research_phase, experiment_id, root_id, relative_path,
                    file_format, file_size_bytes, modified_at, content_hash, source_status,
                    verification_status, state
                ) VALUES (?, ?, 'live', ?, ?, ?, ?, ?, ?, ?, 'bridge_reported', ?, ?)
                ON CONFLICT(root_id, relative_path) DO UPDATE SET
                    file_size_bytes = excluded.file_size_bytes,
                    modified_at = excluded.modified_at,
                    content_hash = CASE WHEN excluded.content_hash != '' THEN excluded.content_hash ELSE artifacts.content_hash END,
                    verification_status = excluded.verification_status,
                    state = excluded.state
                WHERE artifacts.source_status = 'bridge_reported'
                """,
                (
                    p["artifact_id"],
                    p["logical_type"],
                    p.get("experiment_id"),
                    p["root_id"],
                    p["relative_path"],
                    p["file_format"],
                    p["file_size_bytes"],
                    ev.occurred_at,
                    p.get("content_hash", ""),
                    p.get("verification_status", art_state),
                    art_state,
                ),
            )
            record_activity(
                conn,
                ev.event_type,
                ev.agent,
                f"Artifact {art_state}: {p['relative_path']} ({p['logical_type']})",
                "artifact",
                p["artifact_id"],
                {"root_id": p["root_id"]},
                ev.occurred_at,
            )

        elif ev.event_type == "page.created":
            page_id = p["page_id"]
            exists = conn.execute("SELECT id FROM research_pages WHERE id = ?", (page_id,)).fetchone()
            if exists:
                result_status = "conflict"
                detail_msg = f"Page '{page_id}' already exists."
            else:
                title = sanitize_markdown_html(p["title"])
                slug_base = p.get("slug") or _slugify(title, page_id)
                slug = slug_base
                suffix = 1
                while conn.execute("SELECT 1 FROM research_pages WHERE slug = ?", (slug,)).fetchone():
                    suffix += 1
                    slug = f"{slug_base}-{suffix}"
                blocks_json = json.dumps(p.get("blocks", []))
                plain = sanitize_markdown_html(_blocks_to_plain_text(p.get("blocks", [])))
                conn.execute(
                    """
                    INSERT INTO research_pages (
                        id, slug, title, category, current_revision, blocks_json, plain_text,
                        created_by, updated_by, created_at, updated_at
                    ) VALUES (?, ?, ?, 'agent_note', 1, ?, ?, ?, ?, ?, ?)
                    """,
                    (page_id, slug, title, blocks_json, plain, ev.agent, ev.agent, ev.occurred_at, ev.occurred_at),
                )
                conn.execute(
                    """
                    INSERT INTO page_revisions (id, page_id, revision_number, parent_revision, title, blocks_json, contributor_id, change_summary, created_at)
                    VALUES (?, ?, 1, NULL, ?, ?, ?, ?, ?)
                    """,
                    (str(uuid.uuid4()), page_id, title, blocks_json, ev.agent, p.get("change_summary", "Created via event"), ev.occurred_at),
                )
                db.upsert_search_entry(conn, "page", page_id, title, f"Created by {ev.agent}", plain)
                record_activity(conn, "page.created", ev.agent, f"Created page '{title}'", "page", page_id, {}, ev.occurred_at)

        elif ev.event_type == "page.updated":
            page_id = p["page_id"]
            row = conn.execute("SELECT * FROM research_pages WHERE id = ?", (page_id,)).fetchone()
            if row is None:
                result_status = "rejected"
                detail_msg = f"Target page '{page_id}' does not exist."
            else:
                expected_rev = p.get("expected_revision")
                if expected_rev is not None and expected_rev != row["current_revision"]:
                    # Preserve conflict record safely without silently overwriting
                    result_status = "conflict"
                    detail_msg = (
                        f"Revision conflict on page '{page_id}': expected {expected_rev}, "
                        f"current is {row['current_revision']}."
                    )
                    record_activity(
                        conn,
                        "page.conflict",
                        ev.agent,
                        detail_msg,
                        "page",
                        page_id,
                        {"expected_revision": expected_rev, "actual_revision": row["current_revision"], "proposed_title": p["title"]},
                        ev.occurred_at,
                    )
                else:
                    new_rev = row["current_revision"] + 1
                    title = sanitize_markdown_html(p["title"])
                    blocks_json = json.dumps(p.get("blocks", []))
                    plain = sanitize_markdown_html(_blocks_to_plain_text(p.get("blocks", [])))
                    conn.execute(
                        """
                        UPDATE research_pages
                        SET title = ?, blocks_json = ?, plain_text = ?, current_revision = ?,
                            updated_by = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (title, blocks_json, plain, new_rev, ev.agent, ev.occurred_at, page_id),
                    )
                    conn.execute(
                        """
                        INSERT INTO page_revisions (id, page_id, revision_number, parent_revision, title, blocks_json, contributor_id, change_summary, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            str(uuid.uuid4()),
                            page_id,
                            new_rev,
                            row["current_revision"],
                            title,
                            blocks_json,
                            ev.agent,
                            p.get("change_summary", "Updated via event"),
                            ev.occurred_at,
                        ),
                    )
                    db.upsert_search_entry(conn, "page", page_id, title, f"Updated by {ev.agent}", plain)
                    record_activity(conn, "page.updated", ev.agent, f"Updated page '{title}' (rev {new_rev})", "page", page_id, {}, ev.occurred_at)

        elif ev.event_type == "finding.created":
            conn.execute(
                """
                INSERT OR IGNORE INTO review_findings (
                    finding_id, title, severity, issue_status, evidence, source_path, source_line,
                    source_statement, reproduction_procedure, affected_experiments, scientific_consequences,
                    confidence, recommended_corrective_action, necessary_before_professor_meeting,
                    necessary_before_final_thesis, resolution_status
                ) VALUES (?, ?, ?, 'REPORTED_BY_AGENT', ?, ?, '', '', 'Agent-reported event', ?, '', 'Reported', ?, 'No', 'Yes', 'open')
                """,
                (
                    p["finding_id"],
                    sanitize_untrusted_text(p["title"]),
                    p["severity"],
                    sanitize_untrusted_text(p["evidence"]),
                    f"session:{ev.session_id}",
                    sanitize_untrusted_text(p.get("affected_experiments", "")),
                    sanitize_untrusted_text(p.get("recommended_corrective_action", "")),
                ),
            )
            db.upsert_search_entry(
                conn, "finding", p["finding_id"], p["title"], p["severity"], p["evidence"]
            )
            record_activity(
                conn, "finding.created", ev.agent, f"Recorded finding {p['finding_id']}: {p['title']}", "finding", p["finding_id"], {}, ev.occurred_at
            )

        elif ev.event_type == "decision.proposed":
            # Always created strictly in 'proposed' state; agents can NEVER self-approve
            conn.execute(
                """
                INSERT OR IGNORE INTO research_decisions (
                    decision_id, title, category, proposed_statement, existing_statement, reason,
                    supporting_evidence_json, affected_records_json, proposed_by, proposed_at,
                    status, is_historical
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'proposed', 0)
                """,
                (
                    p["decision_id"],
                    sanitize_untrusted_text(p["title"]),
                    sanitize_untrusted_text(p["category"]),
                    sanitize_untrusted_text(p["proposed_statement"]),
                    sanitize_untrusted_text(p.get("existing_statement", "")),
                    sanitize_untrusted_text(p["reason"]),
                    json.dumps(p.get("supporting_evidence", [])),
                    json.dumps(p.get("affected_records", [])),
                    ev.agent,
                    ev.occurred_at,
                ),
            )
            record_activity(
                conn,
                "decision.proposed",
                ev.agent,
                f"Proposed research decision '{p['title']}' (awaiting human approval)",
                "decision",
                p["decision_id"],
                {},
                ev.occurred_at,
            )

        elif ev.event_type in ("error.reported", "warning.reported"):
            sev = "error" if ev.event_type == "error.reported" else "warning"
            conn.execute(
                """
                INSERT INTO log_entries (session_id, process_record_id, stream, severity, message, occurred_at, ingested_at)
                VALUES (?, NULL, 'system', ?, ?, ?, ?)
                """,
                (
                    ev.session_id,
                    sev,
                    sanitize_untrusted_text(f"[{p.get('code', 'ALERT')}] {p['message']} {p.get('details', '')}".strip()),
                    ev.occurred_at,
                    ingested_at,
                ),
            )
            record_activity(conn, ev.event_type, ev.agent, f"{sev.upper()}: {p['message']}", "session", ev.session_id, {}, ev.occurred_at)

        # Always bump last_event_at monotonically
        conn.execute(
            """
            UPDATE agent_sessions
            SET last_event_at = MAX(COALESCE(last_event_at, ''), ?)
            WHERE session_id = ?
            """,
            (ev.occurred_at, ev.session_id),
        )

        # Reconcile delayed delivery without treating arrival order as occurrence order.
        latest_end = conn.execute("SELECT event_type,occurred_at FROM events WHERE session_id=? AND event_type IN ('session.completed','session.failed','session.interrupted') ORDER BY occurred_at DESC,sequence DESC LIMIT 1", (ev.session_id,)).fetchone()
        if latest_end:
            conn.execute("UPDATE agent_sessions SET status=?,ended_at=? WHERE session_id=?", (latest_end["event_type"].split(".")[1], latest_end["occurred_at"], ev.session_id))
        latest_progress = conn.execute("SELECT payload_json FROM events WHERE session_id=? AND event_type='experiment.progress' ORDER BY occurred_at DESC,sequence DESC LIMIT 1", (ev.session_id,)).fetchone()
        if latest_progress:
            progress = json.loads(latest_progress["payload_json"])
            conn.execute("UPDATE agent_sessions SET current_stage=?,progress_processed=?,progress_total=?,progress_unit=? WHERE session_id=?", (progress["stage"], progress["processed"], progress.get("total"), progress["unit"], ev.session_id))
        if ev.event_type == "process.started":
            conn.execute("UPDATE processes SET parent_pid=?,parent_create_time=? WHERE process_record_id=? AND session_id=?",(p.get('parent_pid'),p.get('parent_create_time'),p['process_record_id'],ev.session_id))
            prior_exit = conn.execute("SELECT payload_json,occurred_at FROM events WHERE session_id=? AND event_type='process.exited' AND json_extract(payload_json,'$.process_record_id')=? ORDER BY occurred_at DESC LIMIT 1", (ev.session_id, p["process_record_id"])).fetchone()
            if prior_exit:
                exited = json.loads(prior_exit["payload_json"])
                conn.execute("UPDATE processes SET status=?,exit_code=?,ended_at=? WHERE process_record_id=? AND pid=? AND create_time=? AND session_id=?", (exited["status"], exited["exit_code"], prior_exit["occurred_at"], p["process_record_id"], p["pid"], p["create_time"], ev.session_id))

    if broadcast:
        live_hub.broadcast_threadsafe(
            {
                "type": "lab.event",
                "status": result_status,
                "event": ev.model_dump(),
                "ingested_at": ingested_at,
                "detail": detail_msg,
            }
        )

    return EventIngestionResult(ev.event_id, result_status, detail_msg)


def sync_outbox_directory(
    outbox_dir: Optional[Path] = None,
    quarantine_dir: Optional[Path] = None,
    db: DatabaseManager = db_manager,
) -> Dict[str, Any]:
    with _sync_lock:
        return _sync_outbox_directory(outbox_dir, quarantine_dir, db)


def _sync_outbox_directory(outbox_dir=None, quarantine_dir=None, db=db_manager):
    """
    Scan durable outbox directory for unacknowledged *.event.json files,
    ingest them idempotently, move accepted/duplicate files to acked/ or delete
    acked files safely, and quarantine invalid files.
    """
    ob = outbox_dir or settings.outbox_dir
    qd = quarantine_dir or settings.quarantine_dir
    acked_dir = ob / "acked"
    ob.mkdir(parents=True, exist_ok=True)
    qd.mkdir(parents=True, exist_ok=True)
    acked_dir.mkdir(parents=True, exist_ok=True)

    counts = {"processed": 0, "accepted": 0, "duplicate": 0, "conflict": 0, "quarantined": 0, "deferred": 0}
    files = sorted(ob.glob("*.event.json"))
    for fp in files:
        counts["processed"] += 1
        try:
            raw = json.loads(fp.read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        except PermissionError:
            counts["busy"] = counts.get("busy", 0) + 1
            continue
        except (ValueError, UnicodeError) as exc:
            dest = qd / f"{fp.name}.corrupt"
            try:
                fp.replace(dest)
            except (FileNotFoundError, PermissionError):
                continue
            (qd / f"{fp.name}.error.txt").write_text(str(exc), encoding="utf-8")
            counts["quarantined"] += 1
            continue

        res = ingest_raw_event(raw, db=db, broadcast=True)
        if res.status == "deferred":
            counts["deferred"] += 1
            counts["reason"] = res.detail
            break
        if res.status in {"accepted", "duplicate", "conflict"}:
            counts[res.status] += 1
            target = ob / "conflicts" if res.status == "conflict" else acked_dir
            target.mkdir(exist_ok=True)
            try:
                fp.replace(target / fp.name)
            except (FileNotFoundError, PermissionError):
                pass
        else:
            try:
                fp.replace(qd / fp.name)
            except (FileNotFoundError, PermissionError):
                continue
            (qd / f"{fp.name}.error.txt").write_text(res.detail, encoding="utf-8")
            counts["quarantined"] += 1

    # Prune acked spool files beyond 2,000 most recent to keep storage bounded
    if not files:
        return counts
    metadata = []
    for path in acked_dir.glob("*.event.json"):
        try:
            metadata.append((path, path.stat()))
        except (FileNotFoundError, PermissionError):
            pass
    metadata.sort(key=lambda item:item[1].st_mtime)
    acked_files = [p for p,_ in metadata]
    acked_bytes = sum(s.st_size for _,s in metadata)
    while acked_files and (len(acked_files) > 2000 or acked_bytes > 64 * 1024**2):
        old = acked_files.pop(0)
        try:
            acked_bytes -= old.stat().st_size
            old.unlink(missing_ok=True)
        except (FileNotFoundError, PermissionError):
            pass

    return counts
