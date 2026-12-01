"""Health, overview, settings, artifact registry, read-only source viewer, and backup/restore endpoints."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse

from app.artifacts.adapters import safe_read_text
from app.core.config import settings
from app.core.websocket_hub import live_hub
from app.database.db import db_manager, record_activity
from app.monitoring.telemetry import telemetry_collector
from app.security.auth import ContributorIdentity, require_human_approval, resolve_contributor
from app.security.http_guard import sanitize_markdown_html
from app.security.paths import PathSecurityError, resolve_relative_in_root
from app.services.migration import run_migration

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def get_health():
    from app.services.storage import storage_status
    tel = telemetry_collector.get_latest()
    with db_manager.read() as conn:
        pending_outbox = len(list(settings.outbox_dir.glob("*.event.json"))) if settings.outbox_dir.exists() else 0
        quarantined = len(list(settings.quarantine_dir.glob("*.event.json*"))) if settings.quarantine_dir.exists() else 0
        active_sessions = conn.execute(
            "SELECT COUNT(*) FROM agent_sessions WHERE status IN ('live','running') AND is_reconstructed = 0"
        ).fetchone()[0]
    return {
        "status": "ok",
        "storage": storage_status(),
        "app_name": settings.app_name,
        "server_pid": os.getpid(),
        "subtitle": settings.app_subtitle,
        "host": settings.host,
        "db_path": str(settings.db_path),
        "db_size_bytes": db_manager.db_size_bytes(),
        "ws_clients": live_hub.client_count,
        "active_live_sessions": active_sessions,
        "outbox_pending": pending_outbox,
        "outbox_quarantined": quarantined,
        "outbox_conflicts": len(list((settings.outbox_dir / 'conflicts').glob('*.event.json'))),
        "telemetry": tel.get("telemetry", {}),
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/overview")
def get_overview():
    with db_manager.read() as conn:
        exp001 = conn.execute("SELECT * FROM experiments WHERE experiment_id = 'EXP001'").fetchone()
        exp003_conds = conn.execute(
            "SELECT condition_id, family, param, auroc, fpr, fnr, balanced_accuracy, tn, fp, fn, tp FROM exp003_conditions ORDER BY family, param"
        ).fetchall()
        findings_counts = conn.execute(
            "SELECT severity, COUNT(*) as cnt FROM review_findings WHERE issue_status!='REPORTED_BY_AGENT' GROUP BY severity"
        ).fetchall()
        pending_decisions = conn.execute(
            "SELECT decision_id, title, category, status, proposed_by, proposed_at FROM research_decisions WHERE status IN ('proposed','under_review') ORDER BY proposed_at DESC"
        ).fetchall()
        recent_pages = conn.execute(
            "SELECT id, slug, title, category, updated_by, updated_at, current_revision FROM research_pages WHERE is_archived = 0 ORDER BY updated_at DESC LIMIT 6"
        ).fetchall()
        recent_activity = conn.execute(
            "SELECT * FROM activity_feed ORDER BY id DESC LIMIT 12"
        ).fetchall()
        draft_meeting = conn.execute(
            "SELECT id, title, meeting_date, status, supervisor_name, agenda_json FROM meetings WHERE status IN ('draft','scheduled') ORDER BY updated_at DESC LIMIT 1"
        ).fetchone()
        collections = conn.execute("SELECT * FROM dataset_collections").fetchall()
        live_sessions = conn.execute(
            "SELECT session_id, agent_id, title, status, current_stage, last_event_at FROM agent_sessions WHERE is_reconstructed = 0 ORDER BY started_at DESC LIMIT 5"
        ).fetchall()

    return {
        "working_title": "Stability Analysis of Anomaly Scores and Fixed-Threshold Decisions in Simplified PatchCore under Synthetic Photometric Perturbations on Industrial Casting Impeller Images",
        "legacy_title": "Analysis of Illumination Variation Effects on PatchCore Anomaly Score Stability in Industrial Casting Visual Defect Detection",
        "research_question": "How do image-level anomaly scores, normal-vs-defective score ranking (AUROC), and fixed validation-calibrated P95 binary decisions (FPR/FNR) in Simplified PatchCore behave when identical casting impeller images undergo controlled synthetic brightness, gamma, and contrast perturbations?",
        "research_stage": "Phase E — Diagnostic & Independent Review Complete (Preliminary Supervisor Consultation Ready; EXP004 Unauthorized)",
        "current_focus": "Synthesizing EXP001–EXP003 evidence, addressing Independent Scientific Review corrections, and preparing interactive supervisor briefing.",
        "dataset_collections": [dict(c) for c in collections],
        "exp001_summary": json.loads(exp001["metrics_summary_json"]) if exp001 else {},
        "exp003_key_conditions": [dict(r) for r in exp003_conds if r["condition_id"] in {"reference_1.00", "brightness_0.60", "brightness_1.10", "brightness_1.25", "brightness_1.40", "gamma_0.70", "contrast_0.85", "contrast_1.15", "contrast_1.30"}],
        "review_severity_counts": {r["severity"]: r["cnt"] for r in findings_counts},
        "pending_decisions": [dict(r) for r in pending_decisions],
        "recent_pages": [dict(r) for r in recent_pages],
        "recent_activity": [dict(r) for r in recent_activity],
        "upcoming_meeting": dict(draft_meeting) if draft_meeting else None,
        "live_sessions": [dict(r) for r in live_sessions],
        "outstanding_limitations": [
            "Simplified PatchCore implementation differs materially from official PatchCore paper & repository.",
            "Historical 870-image test set already inspected (EXP002 & EXP003 are exploratory diagnostics).",
            "Synthetic JPEG transforms do not model physical factory lighting, shadows, or camera exposure.",
            "15 strong repeated-capture normal candidates cross train-test; no physical serial IDs or ground-truth pixel masks exist.",
            "EXP004 (mitigation) is NOT authorized and requires formal human/supervisor approval.",
        ],
    }


@router.get("/settings")
def get_settings_info():
    from app.services.storage import storage_status
    roots = [
        {
            "id": r.id,
            "path": str(r.path),
            "exists": r.path.exists(),
            "writable": r.writable,
            "phase": r.phase,
            "description": r.description,
        }
        for r in settings.approved_roots.values()
    ]
    backups = []
    if settings.backups_dir.exists():
        for b in sorted(settings.backups_dir.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True):
            backups.append({"filename": b.name, "size_bytes": b.stat().st_size, "modified_at": datetime.fromtimestamp(b.stat().st_mtime, tz=timezone.utc).isoformat()})
    return {
        "app_name": settings.app_name,
        "subtitle": settings.app_subtitle,
        "deployment": "Localhost Only (127.0.0.1)",
        "mode": "Monitoring Mode (No Remote Command Execution)",
        "approved_roots": roots,
        "db_path": str(settings.db_path),
        "db_size_bytes": db_manager.db_size_bytes(),
        "telemetry_interval_sec": settings.telemetry_interval_sec,
        "stale_session_seconds": settings.stale_session_seconds,
        "backups": backups,
        "storage": storage_status(),
        "bundles": [{"filename": p.name, "size_bytes": p.stat().st_size} for p in sorted(settings.backups_dir.glob("lab_bundle_*.zip"), reverse=True)],
        "license_notice": "Dataset licensed under CC BY-NC-ND 4.0 (kaggle_metadata_evidence.json). Keep all dataset images local and private.",
        "redaction_notice": "Automatic log secret redaction is best-effort via regex and cannot guarantee removal of arbitrary secret formats.",
    }


@router.get("/artifacts")
def list_artifacts(
    experiment_id: Optional[str] = None,
    phase: Optional[str] = None,
    state: Optional[str] = None,
):
    query = "SELECT * FROM artifacts WHERE 1=1"
    params: list[str] = []
    if experiment_id:
        query += " AND experiment_id = ?"
        params.append(experiment_id)
    if phase:
        query += " AND research_phase = ?"
        params.append(phase)
    if state:
        query += " AND state = ?"
        params.append(state)
    query += " ORDER BY research_phase, experiment_id, relative_path"
    with db_manager.read() as conn:
        rows = conn.execute(query, params).fetchall()
    return {"artifacts": [dict(r) for r in rows]}


@router.get("/artifacts/read")
def read_readonly_artifact_text(
    root_id: str = Query(...),
    path: str = Query(...),
):
    """Read-only source/report viewer strictly confined to approved roots."""
    try:
        resolved = resolve_relative_in_root(root_id, path)
    except PathSecurityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    if not resolved.exists() or not resolved.is_file():
        raise HTTPException(status_code=404, detail=f"Artifact not found: {root_id}:{path}")

    ext = resolved.suffix.lower()
    if ext not in {".md", ".txt", ".json", ".csv", ".tsv", ".yaml", ".yml", ".py", ".ps1", ".bat", ".toml", ".bib", ".tex", ".log", ".pt", ".pth", ".hdf5", ".h5", ".pkl", ".joblib", ".zip"}:
        raise HTTPException(415, "This artifact format is metadata-only or unsupported by the text viewer")
    if ext in {".pt", ".pth", ".hdf5", ".h5", ".pkl", ".joblib", ".zip"}:
        st = resolved.stat()
        return {
            "root_id": root_id,
            "path": path,
            "format": ext.lstrip("."),
            "binary_metadata_only": True,
            "size_bytes": st.st_size,
            "message": "Binary model checkpoint/archive cannot be deserialized via viewer for security safety.",
        }

    content, truncated, err = safe_read_text(root_id, path)
    if err or content is None:
        raise HTTPException(status_code=400, detail=err or "Unable to read artifact")

    return {
        "root_id": root_id,
        "path": path,
        "format": ext.lstrip(".") or "text",
        "binary_metadata_only": False,
        "truncated": truncated,
        "content": content,
    }


@router.get("/artifacts/image")
def read_readonly_artifact_image(
    root_id: str = Query(...),
    path: str = Query(...),
):
    try:
        resolved = resolve_relative_in_root(root_id, path)
    except PathSecurityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    if not resolved.exists() or not resolved.is_file():
        raise HTTPException(status_code=404, detail="Image not found")
    if resolved.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise HTTPException(status_code=400, detail="Unsupported image extension")
    return FileResponse(resolved)


@router.get("/migration/status")
def get_migration_status():
    rep_path = settings.logs_dir / "migration_report.json"
    if not rep_path.exists():
        return {"status": "not_run", "warnings": [], "stats": {}}
    return json.loads(rep_path.read_text(encoding="utf-8"))


@router.post("/migration/refresh")
def trigger_migration_refresh(identity: ContributorIdentity = Depends(resolve_contributor)):
    require_human_approval(identity)
    try:
        return run_migration(force_refresh=True)
    except ValueError as exc:
        raise HTTPException(409,str(exc)) from exc


@router.post("/backups")
def create_backup(
    label: str = Query(default="manual"),
    identity: ContributorIdentity = Depends(resolve_contributor),
):
    require_human_approval(identity)
    dest = db_manager.create_backup(label=label)
    with db_manager.write() as conn:
        record_activity(conn, "backup.created", identity.contributor_id, f"Created database backup {dest.name}", "backup", dest.name)
    return {"filename": dest.name, "path": str(dest), "size_bytes": dest.stat().st_size}


@router.post("/backups/{filename}/restore")
def restore_backup(
    filename: str,
    identity: ContributorIdentity = Depends(resolve_contributor),
):
    require_human_approval(identity)
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid backup filename")
    target = settings.backups_dir / filename
    if not target.exists():
        raise HTTPException(status_code=404, detail="Backup not found")
    db_manager.restore_backup(target)
    return {"status": "restored", "filename": filename}
