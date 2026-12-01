import json
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from app.database.db import db_manager
from app.monitoring.telemetry import telemetry_collector
from app.security.auth import resolve_contributor
from app.services.event_processor import ingest_raw_event, sync_outbox_directory
from app.api.workspace import decoded, require_row

router = APIRouter(prefix="/api/live", tags=["live"])


@router.post("/events")
def ingest(body: dict, identity=Depends(resolve_contributor)):
    try:
        result = ingest_raw_event(body, authenticated_contributor=identity.contributor_id)
    except (ValueError, PermissionError) as exc:
        raise HTTPException(422, str(exc))
    if result.status == "rejected":
        raise HTTPException(422, result.to_dict())
    return result.to_dict()


@router.post("/sync")
def sync(identity=Depends(resolve_contributor)):
    return sync_outbox_directory()


@router.get("/telemetry")
def telemetry():
    return telemetry_collector.get_latest()


@router.get("/sessions")
def sessions():
    with db_manager.read() as conn:
        return {"sessions": [decoded(r) for r in conn.execute("SELECT * FROM agent_sessions ORDER BY started_at DESC")]}


@router.get("/sessions/{session_id}")
def session(session_id: str):
    with db_manager.read() as conn:
        return {
            "session": decoded(require_row(conn, "agent_sessions", "session_id", session_id)),
            "events": [decoded(r) for r in conn.execute("SELECT * FROM events WHERE session_id=? ORDER BY producer_id,sequence,occurred_at LIMIT 10000", (session_id,))],
            "processes": [decoded(r) for r in conn.execute("SELECT * FROM processes WHERE session_id=?", (session_id,))],
            "tasks": [decoded(r) for r in conn.execute("SELECT * FROM session_tasks WHERE session_id=? ORDER BY updated_at DESC", (session_id,))],
            "metrics": [decoded(r) for r in conn.execute("SELECT * FROM live_metrics WHERE session_id=? ORDER BY id DESC LIMIT 1000", (session_id,))],
        }


@router.get("/logs")
def logs(session_id: str, after: int = 0, q: str = "", severity: str = "", process_id: str = "", limit: int = Query(1000, ge=1, le=5000)):
    sql = "SELECT * FROM log_entries WHERE session_id=? AND id>? AND message LIKE ?"
    params = [session_id, after, f"%{q}%"]
    for key, value in (("severity", severity), ("process_record_id", process_id)):
        if value:
            sql += f" AND {key}=?"
            params.append(value)
    with db_manager.read() as conn:
        return {"logs": [dict(r) for r in conn.execute(sql + " ORDER BY id LIMIT ?", (*params, limit))]}


@router.get("/logs/export")
def export_logs(session_id: str):
    def lines():
        with db_manager.read() as conn:
            cursor = conn.execute("SELECT * FROM log_entries WHERE session_id=? ORDER BY id", (session_id,))
            while rows := cursor.fetchmany(1000):
                for r in rows:
                    yield f"{r['occurred_at']} [{r['stream']}/{r['severity']}] {r['message']}\n"
    return StreamingResponse(lines(), media_type="text/plain", headers={"Content-Disposition": 'attachment; filename="lab-logs.txt"'})


@router.get("/activity")
def activity():
    with db_manager.read() as conn:
        return {"activity": [decoded(r) for r in conn.execute("SELECT * FROM activity_feed ORDER BY id DESC LIMIT 100")]}
