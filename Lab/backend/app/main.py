from contextlib import asynccontextmanager
import asyncio
import logging
import html
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse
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


app = FastAPI(title="Lab", version="0.2.0", lifespan=lifespan, docs_url=None, redoc_url=None)
app.add_middleware(LoopbackSecurityMiddleware)

from app.api import health, dataset, results, research, inspector, workspace, live, review, academic, proposals, bundles
for module in (health, dataset, results, research, inspector, workspace, live, review, academic, proposals, bundles):
    app.include_router(module.router)


@app.get("/docs", include_in_schema=False, response_class=HTMLResponse)
def local_api_reference():
    rows = []
    for path, operations in app.openapi()["paths"].items():
        for method, operation in operations.items():
            summary = operation.get("summary", "")
            params = ", ".join(p["name"] for p in operation.get("parameters", []))
            rows.append("<tr><td>" + html.escape(method.upper()) + "</td><td><code>" + html.escape(path) + "</code></td><td>" + html.escape(summary) + "</td><td>" + html.escape(params) + "</td></tr>")
    return "<!doctype html><html lang='en'><meta charset='utf-8'><title>Lab API reference</title><style>body{font:16px Segoe UI;color:#37352f;margin:32px}td,th{padding:8px;border-bottom:1px solid #ddd;text-align:left}code{font-size:14px}a{color:#276b92}</style><h1>Lab local API reference</h1><p>Read-only endpoint inventory. Request/response models are in the <a href='/openapi.json'>OpenAPI schema</a>. Browser writes require the UI cookie/header; agent writes require a scoped token. No browser scientific execution endpoint exists.</p><table><thead><tr><th>Method</th><th>Path</th><th>Operation</th><th>Parameters</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table></html>"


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
