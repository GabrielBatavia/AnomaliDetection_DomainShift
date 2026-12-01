import shutil
from app.core.config import settings
from app.database.db import db_manager


def storage_status(db=db_manager):
    size = db.db_size_bytes()
    free = shutil.disk_usage(db.db_path.parent).free
    reason = ""
    if size >= settings.event_database_budget_bytes:
        reason = "Event database budget reached. Create a verified archive and follow the retention procedure before increasing the budget."
    elif free < settings.minimum_free_disk_bytes:
        reason = "Low free disk space. New events remain in the durable outbox."
    return {"db_bytes": size, "event_database_budget_bytes": settings.event_database_budget_bytes, "free_disk_bytes": free, "minimum_free_disk_bytes": settings.minimum_free_disk_bytes, "event_ingestion_paused": bool(reason), "reason": reason, "policy": "No automatic deletion of scientific or session events. Telemetry keeps the latest 7200 rows. Acknowledged spool keeps at most 2000 files/64 MiB; pending, conflict and quarantine events require explicit resolution."}
