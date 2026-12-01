import json
import re
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, UploadFile

from app.core.config import settings
from app.database.db import db_manager, record_activity
from app.schemas.workspace import PageCreateRequest, PageUpdateRequest, PageRestoreRevisionRequest, PageReorderRequest
from app.security.auth import resolve_contributor
from app.services.event_processor import _blocks_to_plain_text

router = APIRouter(prefix="/api/pages", tags=["workspace"])


def now():
    return datetime.now(timezone.utc).isoformat()


def decoded(row):
    d = dict(row)
    for key in list(d):
        if key.endswith("_json"):
            d[key[:-5]] = json.loads(d.pop(key))
    return d


def require_row(conn, table, key, value):
    row = conn.execute(f"SELECT * FROM {table} WHERE {key} = ?", (value,)).fetchone()
    if row is None:
        raise HTTPException(404, "Record not found")
    return row


def check_revision(row, expected):
    if row["current_revision"] != expected:
        raise HTTPException(409, {"message": "Revision conflict. Your local changes are preserved; reload or save them as a separate page.", "current": decoded(row)})


def validate_blocks(blocks, conn, depth=0):
    if not isinstance(blocks, list):
        raise HTTPException(422, "Blocks and children must be lists")
    if depth > 12 or len(blocks) > 2000:
        raise HTTPException(422, "Document exceeds nesting or block limit")
    if len(json.dumps(blocks)) > 2_000_000:
        raise HTTPException(413, "Document exceeds 2 MB")
    def validate_links(value):
        if isinstance(value, dict):
            for key, item in value.items():
                if key in {"url", "href"} and isinstance(item, str) and item:
                    url = item.strip().lower()
                    if not (url.startswith(("https://", "http://", "mailto:", "#")) or url.startswith("/") and not url.startswith("//")):
                        raise HTTPException(422, "Unsafe URL scheme")
                validate_links(item)
        elif isinstance(value, list):
            for item in value:
                validate_links(item)
    validate_links(blocks)
    for b in blocks:
        if not isinstance(b, dict) or not isinstance(b.get("type"), str):
            raise HTTPException(422, "Each block needs a type")
        props = b.get("props", {})
        if not isinstance(props, dict):
            raise HTTPException(422, "Block properties must be an object")
        if b["type"] == "scientific":
            kind = props.get("kind", "metric")
            refs = {"metric": ("experiments", "experiment_id", "experimentId"), "chart": ("experiments", "experiment_id", "experimentId"), "finding": ("review_findings", "finding_id", "referenceId"), "claim": ("review_claims", "claim_id", "referenceId"), "literature": ("literature_entries", "id", "referenceId"), "image": ("dataset_images", "image_id", "referenceId"), "heatmap": ("dataset_images", "image_id", "referenceId"), "artifact": ("artifacts", "artifact_id", "referenceId")}
            if kind in refs:
                table, key, prop = refs[kind]
                require_row(conn, table, key, props.get(prop))
            if kind == "metric":
                from app.api.research import get_experiment_detail
                exp = get_experiment_detail(props.get("experimentId", ""))
                if type(exp.get("metrics_summary", {}).get(props.get("metricKey"))) not in (int,float):
                    raise HTTPException(422, "Metric reference does not exist")
            if kind in {"image", "heatmap", "confusion"} and props.get("conditionId"):
                require_row(conn, "exp003_conditions", "condition_id", props["conditionId"])
        validate_blocks(b.get("children", []), conn, depth + 1)


def check_parent(conn, page_id, parent_id):
    seen = {page_id}
    while parent_id:
        if parent_id in seen:
            raise HTTPException(422, "Page hierarchy cannot contain a cycle")
        seen.add(parent_id)
        parent = require_row(conn, "research_pages", "id", parent_id)
        parent_id = parent["parent_id"]


def revision(conn, page_id, identity, summary):
    row = require_row(conn, "research_pages", "id", page_id)
    conn.execute("INSERT INTO page_revisions (id,page_id,revision_number,parent_revision,title,blocks_json,contributor_id,change_summary,created_at) VALUES (?,?,?,?,?,?,?,?,?)", (str(uuid.uuid4()), page_id, row["current_revision"], row["current_revision"] - 1 or None, row["title"], row["blocks_json"], identity.contributor_id, summary, now()))
    db_manager.upsert_search_entry(conn, "page", page_id, row["title"], row["category"], row["plain_text"])
    record_activity(conn, "page.updated", identity.contributor_id, row["title"], "page", page_id)
    return decoded(row)


@router.get("")
def pages(archived: bool = False):
    with db_manager.read() as conn:
        return {"pages": [decoded(r) for r in conn.execute("SELECT * FROM research_pages WHERE is_archived=? ORDER BY sort_order,title", (int(archived),))]}


@router.post("")
def create_page(body: PageCreateRequest, identity=Depends(resolve_contributor)):
    page_id = str(uuid.uuid4())
    with db_manager.write() as conn:
        validate_blocks(body.blocks, conn)
        check_parent(conn, page_id, body.parent_id)
        slug = (body.slug or re.sub(r"[^a-z0-9]+", "-", body.title.lower()).strip("-"))[:100] + "-" + page_id[:8]
        conn.execute("INSERT INTO research_pages (id,slug,parent_id,title,icon,category,blocks_json,plain_text,created_by,updated_by,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", (page_id, slug, body.parent_id, body.title, body.icon, body.category, json.dumps(body.blocks), _blocks_to_plain_text(body.blocks), identity.contributor_id, identity.contributor_id, now(), now()))
        return revision(conn, page_id, identity, body.change_summary)


@router.post("/reorder")
def reorder(body: PageReorderRequest, identity=Depends(resolve_contributor)):
    with db_manager.write() as conn:
        for item in body.items:
            row=require_row(conn, "research_pages", "id", item.id)
            check_revision(row,item.expected_revision)
            conn.execute("UPDATE research_pages SET parent_id=?,sort_order=?,current_revision=current_revision+1,updated_by=?,updated_at=? WHERE id=?", (item.parent_id, item.sort_order,identity.contributor_id,now(), item.id))
        for item in body.items:
            check_parent(conn, item.id, item.parent_id)
            revision(conn,item.id,identity,"Reordered page hierarchy")
    return {"status": "saved"}


@router.post("/attachments")
async def upload(file: UploadFile, identity=Depends(resolve_contributor)):
    suffix = __import__("pathlib").Path(file.filename or "").suffix.lower()
    allowed = {".png", ".jpg", ".jpeg", ".webp", ".pdf", ".txt", ".csv", ".md"}
    if suffix not in allowed:
        raise HTTPException(422, "Supported attachments: images, PDF, text, CSV and Markdown")
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(413, "Attachment exceeds 20 MiB")
    name = str(uuid.uuid4()) + suffix
    (settings.attachments_dir / name).write_bytes(content)
    return {"url": f"/api/artifacts/{name}/attachment"}


@router.get("/{page_id}")
def page(page_id: str):
    with db_manager.read() as conn:
        return decoded(require_row(conn, "research_pages", "id", page_id))


@router.patch("/{page_id}")
def update_page(page_id: str, body: PageUpdateRequest, identity=Depends(resolve_contributor)):
    with db_manager.write() as conn:
        row = require_row(conn, "research_pages", "id", page_id)
        check_revision(row, body.expected_revision)
        updates = body.model_dump(exclude_unset=True, exclude={"expected_revision", "force_overwrite", "change_summary"})
        if "parent_id" in updates:
            check_parent(conn, page_id, updates["parent_id"])
        if updates.get("blocks") is not None:
            validate_blocks(updates["blocks"], conn)
            updates["plain_text"] = _blocks_to_plain_text(updates["blocks"])
            updates["blocks_json"] = json.dumps(updates.pop("blocks"))
        updates.update(current_revision=row["current_revision"] + 1, updated_by=identity.contributor_id, updated_at=now(), human_edited=1)
        conn.execute("UPDATE research_pages SET " + ",".join(f"{k}=?" for k in updates) + " WHERE id=?", (*updates.values(), page_id))
        return revision(conn, page_id, identity, body.change_summary)


@router.post("/{page_id}/archive")
def archive_page(page_id: str, archived: bool = True, identity=Depends(resolve_contributor)):
    with db_manager.write() as conn:
        require_row(conn, "research_pages", "id", page_id)
        conn.execute("UPDATE research_pages SET is_archived=?,updated_at=? WHERE id=?", (int(archived), now(), page_id))
    return {"archived": archived}


@router.post("/{page_id}/duplicate")
def duplicate_page(page_id: str, identity=Depends(resolve_contributor)):
    old = page(page_id)
    return create_page(PageCreateRequest(title=old["title"] + " (copy)", blocks=old["blocks"], parent_id=old["parent_id"]), identity)


@router.get("/{page_id}/revisions")
def revisions(page_id: str):
    with db_manager.read() as conn:
        return {"revisions": [decoded(r) for r in conn.execute("SELECT * FROM page_revisions WHERE page_id=? ORDER BY revision_number DESC", (page_id,))]}


@router.post("/{page_id}/restore")
def restore_revision(page_id: str, body: PageRestoreRevisionRequest, identity=Depends(resolve_contributor)):
    with db_manager.read() as conn:
        row = conn.execute("SELECT * FROM page_revisions WHERE page_id=? AND revision_number=?", (page_id, body.revision_number)).fetchone()
        if row is None:
            raise HTTPException(404, "Revision not found")
    return update_page(page_id, PageUpdateRequest(expected_revision=body.expected_revision, title=row["title"], blocks=json.loads(row["blocks_json"]), change_summary=f"Restored revision {body.revision_number}"), identity)
