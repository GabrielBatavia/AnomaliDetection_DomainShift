from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from zipfile import BadZipFile
from app.services.backup import create_bundle, restore_bundle, archive_path
from app.security.auth import resolve_contributor, require_human_approval

router = APIRouter(prefix="/api/bundles", tags=["backup"])


@router.post("")
def create(identity=Depends(resolve_contributor)):
    require_human_approval(identity)
    try:
        path = create_bundle()
        return {"filename": path.name, "size_bytes": path.stat().st_size}
    except (ValueError, OSError, BadZipFile, KeyError) as exc:
        raise HTTPException(409, str(exc))


@router.get("/{filename}")
def download(filename: str, identity=Depends(resolve_contributor)):
    require_human_approval(identity)
    try:
        path = archive_path(filename)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    if not path.is_file():
        raise HTTPException(404, "Bundle not found")
    return FileResponse(path, media_type="application/zip", filename=filename)


@router.post("/{filename}/restore")
def restore(filename: str, identity=Depends(resolve_contributor)):
    require_human_approval(identity)
    try:
        return restore_bundle(filename)
    except FileNotFoundError:
        raise HTTPException(404, "Bundle not found")
    except (ValueError, OSError, BadZipFile, KeyError) as exc:
        raise HTTPException(409, str(exc))
