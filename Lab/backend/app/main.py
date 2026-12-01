from contextlib import asynccontextmanager
import asyncio
import logging
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.websocket_hub import live_hub
from app.database.db import db_manager
from app.security.auth import ensure_local_tokens, UI_SESSION_TOKEN
from app.security.http_guard import LoopbackSecurityMiddleware
from app.services.migration import run_migration
from app.services.event_processor import sync_outbox_directory
from app.monitoring.telemetry import telemetry_background_loop, telemetry_collector
from app.monitoring.file_watcher import LabWatchService

log = logging.getLogger("lab")


async def sync_loop(stop):
    while not stop.is_set():
        try:
            await asyncio.to_thread(sync_outbox_directory)
        except Exception:
            log.exception("Outbox synchronization failed; pending events retained")
        try:
            await asyncio.wait_for(stop.wait(), 2)
        except asyncio.TimeoutError:
            pass


@asynccontextmanager
async def lifespan(app):
    for directory in (settings.runtime_dir, settings.logs_dir, settings.attachments_dir, settings.snapshots_dir, settings.exports_dir):
        directory.mkdir(parents=True, exist_ok=True)
    ensure_local_tokens()
    db_manager.apply_migrations()
    with db_manager.read() as conn:
        initialized = conn.execute("SELECT count(*) FROM dataset_images").fetchone()[0]
    if not initialized:
        await asyncio.to_thread(run_migration)
    stop = asyncio.Event()
    live_hub.bind_loop(asyncio.get_running_loop())
    watcher = LabWatchService()
    watcher.start()
    tasks = [asyncio.create_task(telemetry_background_loop(stop)), asyncio.create_task(sync_loop(stop))]
    try:
        yield
    finally:
        stop.set()
        await asyncio.gather(*tasks, return_exceptions=True)
        watcher.stop()
        telemetry_collector.shutdown()


app = FastAPI(title="Lab", version="0.2.0", lifespan=lifespan)
app.add_middleware(LoopbackSecurityMiddleware)

from app.api import health, dataset, results, research, inspector, workspace, live, review, academic
for module in (health, dataset, results, research, inspector, workspace, live, review, academic):
    app.include_router(module.router)


@app.get("/api/ui-session")
def ui_session(request: Request):
    if request.headers.get("sec-fetch-site", "same-origin") not in {"same-origin", "none"}:
        raise HTTPException(403, "Open Lab directly to establish a local UI session.")
    response = JSONResponse({"contributor": "researcher"})
    response.set_cookie("lab_ui", UI_SESSION_TOKEN, httponly=True, samesite="strict")
    response.headers["Cache-Control"] = "no-store"
    return response


@app.websocket("/ws/live")
async def live_socket(ws: WebSocket):
    origin = ws.headers.get("origin", "")
    if origin != f"http://{ws.headers.get('host', '')}" or ws.cookies.get("lab_ui") != UI_SESSION_TOKEN:
        await ws.close(code=1008)
        return
    await live_hub.connect(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await live_hub.disconnect(ws)


if (settings.frontend_dist_dir / "assets").exists():
    app.mount("/assets", StaticFiles(directory=settings.frontend_dist_dir / "assets"), name="assets")


@app.get("/{path:path}")
def frontend(path: str):
    if path.startswith(("api/", "ws/")):
        raise HTTPException(404, "Unknown endpoint")
    index = settings.frontend_dist_dir / "index.html"
    if not index.exists():
        return JSONResponse({"detail": "Frontend build missing. Run Setup Lab.bat."}, status_code=503)
    return FileResponse(index)
