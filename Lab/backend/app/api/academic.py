import hashlib
import html
import json
import uuid
import shutil
import base64
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from app.api.workspace import decoded, now, require_row, check_revision
from app.core.config import settings
from app.database.db import db_manager
from app.schemas.workspace import PresentationCreateRequest, PresentationUpdateRequest, SnapshotCreateRequest, MeetingCreateRequest, MeetingUpdateRequest, PageRestoreRevisionRequest
from app.schemas.workspace import PDFExportRequest
from app.security.auth import resolve_contributor
from app.security.paths import resolve_relative_in_root

router = APIRouter(prefix="/api", tags=["academic"])


def evidence_bundle(conn):
    tables = ("experiments", "exp003_conditions", "review_findings", "review_claims", "dataset_collections", "methodology_stages", "research_journeys", "literature_entries", "artifacts", "agent_sessions")
    return {table: [decoded(r) for r in conn.execute(f"SELECT * FROM {table}")] for table in tables}


@router.get("/evidence")
def evidence():
    with db_manager.read() as conn:
        return evidence_bundle(conn)


def save_slides(conn, presentation_id, slides):
    if len(slides) > 150 or len(json.dumps(slides)) > 2_000_000:
        raise HTTPException(422, "Presentation exceeds 150 slides or 2 MB")
    old_ids={r["id"] for r in conn.execute("SELECT id FROM slides WHERE presentation_id=?",(presentation_id,))}
    used_ids=set()
    conn.execute("DELETE FROM slides WHERE presentation_id=?", (presentation_id,))
    for i, slide in enumerate(slides):
        if not isinstance(slide, dict) or not isinstance(slide.get("blocks", []), list):
            raise HTTPException(422, "Slides need an object and a block list")
        for block in slide.get("blocks", []):
            if not isinstance(block, dict):
                raise HTTPException(422, "Each slide block must be an object")
            if block.get("type") not in {"text", "metric_card", "finding_card", "claim_badge", "confusion_matrix", "interactive_exp003_chart", "image_comparison_block", "dataset_sample_grid", "equation", "literature_reference", "research_timeline", "session_summary", "anomaly_heatmap"}:
                raise HTTPException(422, "Unsupported slide block; only snapshot-compatible evidence blocks are accepted")
            for prop, table, key in (("imageId", "dataset_images", "image_id"), ("comparisonImageId", "dataset_images", "image_id"), ("findingId", "review_findings", "finding_id"), ("claimId", "review_claims", "claim_id"), ("literatureId", "literature_entries", "id"), ("sessionId", "agent_sessions", "session_id"), ("conditionId", "exp003_conditions", "condition_id")):
                if block.get(prop):
                    require_row(conn, table, key, block[prop])
            if block.get("type") == "metric_card":
                exp = require_row(conn, "experiments", "experiment_id", block.get("experimentId"))
                if not isinstance(json.loads(exp["metrics_summary_json"]).get(block.get("metricKey")), (int, float)):
                    raise HTTPException(422, "Metric key must reference a recorded numeric result")
        slide_id=slide.get("id") if slide.get("id") in old_ids and slide.get("id") not in used_ids else str(uuid.uuid4())
        used_ids.add(slide_id)
        conn.execute("INSERT INTO slides VALUES (?,?,?,?,?,?,?,?,?)", (slide_id, presentation_id, i + 1, str(slide.get("layout", "content")), str(slide.get("title", "Untitled")), str(slide.get("subtitle", "")), json.dumps(slide.get("blocks", [])), str(slide.get("speaker_notes", "")), now()))


def presentation_data(conn, presentation_id):
    result = decoded(require_row(conn, "presentations", "id", presentation_id))
    result["slides"] = [decoded(r) for r in conn.execute("SELECT * FROM slides WHERE presentation_id=? ORDER BY slide_order", (presentation_id,))]
    return result


@router.get("/presentations")
def presentations():
    with db_manager.read() as conn:
        return {"presentations": [decoded(r) for r in conn.execute("SELECT * FROM presentations ORDER BY updated_at DESC")]}


@router.post("/presentations")
def create_presentation(body: PresentationCreateRequest, identity=Depends(resolve_contributor)):
    pid = str(uuid.uuid4())
    with db_manager.write() as conn:
        conn.execute("INSERT INTO presentations (id,title,subtitle,description,created_by,updated_by,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?)", (pid, body.title, body.subtitle, body.description, identity.contributor_id, identity.contributor_id, now(), now()))
        save_slides(conn, pid, body.slides)
        result = presentation_data(conn, pid)
        conn.execute("INSERT INTO presentation_revisions VALUES (?,?,?,?,?,?,?,?)", (str(uuid.uuid4()), pid, 1, body.title, json.dumps(result["slides"]), identity.contributor_id, "Created", now()))
        db_manager.upsert_search_entry(conn, "presentation", pid, body.title, body.subtitle, body.description)
        return result


@router.post("/presentations/{pid}/duplicate")
def duplicate_presentation(pid: str, identity=Depends(resolve_contributor)):
    with db_manager.read() as conn:
        original = presentation_data(conn, pid)
    return create_presentation(PresentationCreateRequest(title=original["title"] + " (copy)", subtitle=original["subtitle"], description=original["description"], slides=original["slides"]), identity)


@router.get("/presentations/{pid}")
def presentation(pid: str):
    with db_manager.read() as conn:
        result = presentation_data(conn, pid)
        result["evidence"] = evidence_bundle(conn)
        return result


@router.patch("/presentations/{pid}")
def update_presentation(pid: str, body: PresentationUpdateRequest, identity=Depends(resolve_contributor)):
    with db_manager.write() as conn:
        row = require_row(conn, "presentations", "id", pid)
        check_revision(row, body.expected_revision)
        updates = body.model_dump(exclude_unset=True, exclude={"slides", "expected_revision", "change_summary"})
        updates.update(current_revision=row["current_revision"] + 1, updated_by=identity.contributor_id, updated_at=now())
        conn.execute("UPDATE presentations SET " + ",".join(f"{k}=?" for k in updates) + " WHERE id=?", (*updates.values(), pid))
        if body.slides is not None:
            save_slides(conn, pid, body.slides)
        result = presentation_data(conn, pid)
        conn.execute("INSERT INTO presentation_revisions VALUES (?,?,?,?,?,?,?,?)", (str(uuid.uuid4()), pid, result["current_revision"], result["title"], json.dumps(result["slides"]), identity.contributor_id, body.change_summary, now()))
        db_manager.upsert_search_entry(conn, "presentation", pid, result["title"], result["subtitle"], result["description"])
        return result


@router.get("/presentations/{pid}/snapshots")
def snapshots(pid: str):
    with db_manager.read() as conn:
        return {"snapshots": [decoded(r) for r in conn.execute("SELECT * FROM snapshots WHERE presentation_id=? ORDER BY created_at DESC", (pid,))]}


@router.get("/presentations/{pid}/revisions")
def presentation_revisions(pid: str):
    with db_manager.read() as conn:
        return {"revisions": [decoded(r) for r in conn.execute("SELECT * FROM presentation_revisions WHERE presentation_id=? ORDER BY revision_number DESC", (pid,))]}


@router.post("/presentations/{pid}/restore")
def restore_presentation(pid: str, body: PageRestoreRevisionRequest, identity=Depends(resolve_contributor)):
    with db_manager.read() as conn:
        row=conn.execute("SELECT * FROM presentation_revisions WHERE presentation_id=? AND revision_number=?", (pid,body.revision_number)).fetchone()
        if row is None:
            raise HTTPException(404,"Presentation revision not found")
    return update_presentation(pid,PresentationUpdateRequest(expected_revision=body.expected_revision,title=row["title"],slides=json.loads(row["slides_json"]),change_summary=f"Restored revision {body.revision_number}"),identity)


@router.post("/presentations/{pid}/snapshots")
def create_snapshot(pid: str, body: SnapshotCreateRequest, identity=Depends(resolve_contributor)):
    if len(json.dumps(body.visualization_state))>100000:
        raise HTTPException(422,"Visualization state exceeds 100 KB")
    prefixes=(f'lab-pres-{pid}-',f'plot-lab-pres-{pid}-')
    if any(not key.startswith(prefixes) or not isinstance(value,dict) for key,value in body.visualization_state.items()):
        raise HTTPException(422,"Visualization state may only contain this presentation's chart settings")
    sid = str(uuid.uuid4())
    with db_manager.read() as conn:
        payload = presentation_data(conn, pid)
        payload["evidence"] = evidence_bundle(conn)
    payload.update(snapshot_id=sid, frozen_at=now())
    payload['visualization_state']=body.visualization_state
    directory = settings.snapshots_dir / sid
    directory.mkdir(parents=True)
    image_ids = set()
    gallery_ids = []
    galleries = {}
    panels = {}
    for slide in payload["slides"]:
        for block in slide["blocks"]:
            props = block.get("props", block)
            if props.get("imageId"):
                image_ids.add(props["imageId"])
            if props.get("comparisonImageId"):
                image_ids.add(props["comparisonImageId"])
            if block.get("type") == "anomaly_heatmap":
                image_id, condition = props.get("imageId"), props.get("conditionId", "reference_1.00")
                key = f"{image_id}|{condition}"
                with db_manager.read() as conn:
                    panel = conn.execute("SELECT panel_relative_path FROM raw_anomaly_map_refs WHERE image_id=? AND condition_id=?", (image_id, condition)).fetchone()
                if panel:
                    source = resolve_relative_in_root("casting_active", panel["panel_relative_path"])
                    filename = "panel-" + hashlib.sha256(key.encode()).hexdigest()[:24] + source.suffix
                    shutil.copyfile(source, directory / filename)
                    panels[key] = {"filename": filename, "sha256": hashlib.sha256((directory / filename).read_bytes()).hexdigest(), "url": f"/api/snapshots/{sid}/images/{filename}", "source": panel["panel_relative_path"]}
                else:
                    panels[key] = {"reason": "No stored anomaly map exists for this image and condition; no inference was performed."}
            if block.get("type") in {"dataset_sample_grid", "dataset_gallery"}:
                split, outcome = str(props.get('split', '')), str(props.get('outcome', ''))
                try:
                    limit = min(max(int(props.get('limit', 6)), 1), 12)
                except (ValueError, TypeError):
                    raise HTTPException(422, "Gallery limit must be an integer")
                with db_manager.read() as conn:
                    selected = conn.execute("SELECT image_id FROM dataset_images WHERE (?='' OR split=?) AND (?='' OR exp001_outcome=?) ORDER BY image_id LIMIT ?", (split,split,outcome,outcome,limit)).fetchall()
                gallery_ids = [row["image_id"] for row in selected]
                galleries[f'{split}|{outcome}|{limit}'] = gallery_ids
                image_ids.update(gallery_ids)
    images = {}
    with db_manager.read() as conn:
        for image_id in image_ids:
            row = conn.execute("SELECT relative_path FROM dataset_images WHERE image_id=?", (image_id,)).fetchone()
            if not row:
                continue
            source = resolve_relative_in_root("casting_active", row["relative_path"])
            filename = hashlib.sha256(image_id.encode()).hexdigest()[:24] + source.suffix
            shutil.copyfile(source, directory / filename)
            digest = hashlib.sha256((directory / filename).read_bytes()).hexdigest()
            images[image_id] = {"filename": filename, "sha256": digest, "url": f"/api/snapshots/{sid}/images/{filename}"}
    payload["evidence"]["snapshot_images"] = images
    payload["evidence"]["snapshot_gallery"] = gallery_ids
    payload["evidence"]["snapshot_galleries"] = galleries
    payload["evidence"]["snapshot_panels"] = panels
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    (directory / "presentation.json").write_bytes(raw)
    manifest = {"sha256": hashlib.sha256(raw).hexdigest(), "file": "presentation.json", "size_bytes": len(raw), "image_policy": "Copies only images used by the slides; never the complete dataset.", "images": images}
    with db_manager.write() as conn:
        conn.execute("INSERT INTO snapshots VALUES (?,?,?,?,?,?,?,?)", (sid, pid, body.title, body.notes, str(directory), json.dumps(manifest), identity.contributor_id, now()))
    return {"id": sid, "manifest": manifest}


@router.get("/snapshots/{sid}")
def snapshot(sid: str):
    with db_manager.read() as conn:
        row = require_row(conn, "snapshots", "id", sid)
    path = settings.snapshots_dir / row["id"] / "presentation.json"
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != json.loads(row["manifest_json"])["sha256"]:
        raise HTTPException(409, "Snapshot integrity mismatch")
    return json.loads(raw)


@router.get("/snapshots/{sid}/images/{filename}")
def snapshot_image(sid: str, filename: str):
    data = snapshot(sid)
    images = list(data["evidence"].get("snapshot_images", {}).values()) + list(data["evidence"].get("snapshot_panels", {}).values())
    matched = next((r for r in images if r.get("filename") == filename), None)
    if matched is None:
        raise HTTPException(404, "Image not part of snapshot")
    path = settings.snapshots_dir / data["snapshot_id"] / matched["filename"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != matched["sha256"]:
        raise HTTPException(409, "Snapshot image integrity mismatch")
    return FileResponse(path)


def export_html(data):
    evidence = data.get("evidence", {})
    def resolve(block):
        kind = block.get("type")
        if kind == "text":
            return str(block.get("content", ""))
        if kind == "equation":
            return "Equation (LaTeX): " + block.get("latex", "")
        if kind == "literature_reference":
            r = next((r for r in evidence.get("literature_entries", []) if r["id"] == block.get("literatureId")), {})
            return f"{r.get('title', 'Unavailable literature')} · {r.get('authors', '')} · {r.get('year', '')} · {r.get('url', r.get('doi', ''))}"
        if kind == "research_timeline":
            return "\n".join(f"{r['phase_code']} · {r['title']} · {r['period_label']}" for r in evidence.get("research_journeys", []))
        if kind == "session_summary":
            r = next((r for r in evidence.get("agent_sessions", []) if r['session_id'] == block.get('sessionId')), {})
            return f"Captured session: {r.get('title', 'Unavailable')} · {r.get('status', '')} · {r.get('current_stage', '')} (reported, not scientific verification)"
        if kind == "metric_card":
            exp = next((e for e in evidence.get("experiments", []) if e["experiment_id"] == block.get("experimentId")), {})
            value=exp.get('metrics_summary', {}).get(block.get('metricKey'), 'Unavailable')
            if isinstance(value,(float,int)) and block.get('metricKey') in {'auroc','average_precision','ap','accuracy','balanced_accuracy','precision','recall','recall_sensitivity','specificity','f1','f1_score','fpr','fnr','false_positive_rate','false_negative_rate'}:
                value=f"{value*100:.2f}%"
            return f"{block.get('label', block.get('metricKey'))}: {value} (source: {block.get('experimentId')})"
        if kind == "confusion_matrix":
            if block.get('conditionId'):
                condition = next((c for c in evidence.get('exp003_conditions',[]) if c['condition_id']==block['conditionId']), {})
                return 'Confusion matrix '+block['conditionId']+' (actual rows, predicted columns): '+json.dumps({k:condition.get(k) for k in ('tn','fp','fn','tp')})
            exp=next((e for e in evidence.get('experiments',[]) if e['experiment_id']==block.get('experimentId')), {})
            matrix=exp.get('metrics_summary',{}).get('confusion_matrix',{})
            return 'Confusion matrix (actual rows, predicted columns): '+json.dumps(matrix)
        if kind == "interactive_exp003_chart":
            return "EXP003 measured conditions (proportions):\n" + "\n".join(f"{c['condition_id']}: AUROC={c['auroc']}, FPR={c['fpr']}, FNR={c['fnr']}" for c in evidence.get("exp003_conditions", []))
        if block.get("findingId"):
            r = next((r for r in evidence.get("review_findings", []) if r["finding_id"] == block["findingId"]), {})
            return f"{block['findingId']}: {r.get('title', 'Unavailable')}\n{r.get('evidence', '')}"
        if block.get("claimId"):
            r = next((r for r in evidence.get("review_claims", []) if r["claim_id"] == block["claimId"]), {})
            return f"{block['claimId']}: {r.get('suggested_corrected_wording', 'Unavailable')}"
        return "Evidence reference: " + json.dumps(block)
    def render_block(block,slide_id,block_index):
        if block.get("type") == "anomaly_heatmap":
            key = f"{block.get('imageId')}|{block.get('conditionId', 'reference_1.00')}"
            frozen = evidence.get("snapshot_panels", {}).get(key)
            if frozen and frozen.get('filename'):
                path = settings.snapshots_dir / data["snapshot_id"] / frozen["filename"]
                encoded = base64.b64encode(path.read_bytes()).decode()
                return f'<div style="margin:10px 0;break-inside:avoid"><img width="680" height="165" style="display:block;object-fit:contain" src="data:image/png;base64,{encoded}" alt="Stored diagnostic panel"><p style="font-size:11px;margin:3px 0">{html.escape(key)} · saved uncalibrated feature-distance map; no validated pixel localization</p></div>'
            return '<p>' + html.escape((frozen or {}).get('reason', 'Freeze a snapshot to export a stored diagnostic panel.')) + '</p>'
        if block.get("type") in {"image_comparison_block", "dataset_sample_grid"}:
            gallery_key = f"{block.get('split', '')}|{block.get('outcome', '')}|{min(max(int(block.get('limit', 6)), 1),12)}"
            ids = [block["imageId"]] if block.get("imageId") else evidence.get("snapshot_galleries", {}).get(gallery_key, evidence.get("snapshot_gallery", []))
            if block.get("comparisonImageId"):
                ids = ids + [block["comparisonImageId"]]
            rendered = []
            for image_id in ids:
                frozen = evidence.get("snapshot_images", {}).get(image_id)
                if frozen:
                    path = settings.snapshots_dir / data["snapshot_id"] / frozen["filename"]
                else:
                    with db_manager.read() as conn:
                        row = conn.execute("SELECT relative_path FROM dataset_images WHERE image_id=?", (image_id,)).fetchone()
                    if not row:
                        continue
                    path = resolve_relative_in_root("casting_active", row["relative_path"])
                encoded = base64.b64encode(path.read_bytes()).decode()
                size=140 if block.get('type')=='dataset_sample_grid' else 200
                rendered.append(f'<figure style="max-width:{size}px"><img width="{size}" height="{size}" src="data:image/jpeg;base64,{encoded}" alt="{html.escape(image_id)}"><figcaption>{html.escape(image_id)}</figcaption></figure>')
            return "".join(rendered)
        if block.get("type") == "interactive_exp003_chart":
            chart_key=f"lab-pres-{data['id']}-{slide_id}-{block_index}"
            state=data.get('visualization_state',{}).get(chart_key,{})
            family = state.get('family',block.get("defaultFamily", "brightness"))
            metric=state.get('metric','auroc')
            if family not in {'brightness','gamma','contrast'} or metric not in {'auroc','fpr','fnr','balanced_accuracy'}:
                raise HTTPException(422,"Unsupported frozen chart selection")
            conditions = sorted((c for c in evidence.get("exp003_conditions", []) if c["family"] == family or c["is_reference"]), key=lambda c:c["param"])
            if conditions:
                low, high = conditions[0]["param"], conditions[-1]["param"]
                points = " ".join(f"{60+(c['param']-low)/(high-low or 1)*650:.1f},{240-c[metric]*200:.1f}" for c in conditions)
                svg = f'<svg width="660" height="260" viewBox="0 0 760 290"><text x="60" y="20">{html.escape(metric.upper())} (0–100%) under {html.escape(family)}</text><path d="M60 40V240H710" fill="none" stroke="#555"/><text x="16" y="45">100</text><text x="25" y="145">50</text><text x="32" y="240">0</text><polyline points="{points}" fill="none" stroke="#276b92" stroke-width="3"/><text x="60" y="265">Parameter {low} to {high}, same paired source images</text></svg>'
                table = "<table><tr><th>Condition</th><th>AUROC</th><th>FPR</th><th>FNR</th></tr>" + "".join(f"<tr><td>{html.escape(c['condition_id'])}</td><td>{c['auroc']*100:.2f}%</td><td>{c['fpr']*100:.2f}%</td><td>{c['fnr']*100:.2f}%</td></tr>" for c in conditions) + "</table>"
                return '<div style="display:flex;align-items:center;gap:18px">'+svg+table+'</div>'
        return f"<p>{html.escape(resolve(block))}</p>"
    sections = []
    for slide in data["slides"]:
        content = "".join(render_block(b,slide['id'],i) for i,b in enumerate(slide["blocks"]))
        sections.append(f"<section><h1>{html.escape(slide['title'])}</h1><h2>{html.escape(slide['subtitle'])}</h2>{content}<footer>Lab | {html.escape(data.get('frozen_at', 'Live evidence at export time'))}</footer></section>")
    return "<!doctype html><html lang='en'><meta charset='utf-8'><title>Lab presentation</title><style>@page{size:320mm 180mm;margin:12mm}body{font:14px Segoe UI;color:#37352f}section{break-after:page}h1{font-size:28px;margin:12px 0}h2{font-size:18px;font-weight:400}p{white-space:pre-wrap;line-height:1.5}footer{margin-top:20px;font-size:11px}figure{display:inline-block;max-width:220px;margin:10px}figcaption{font-size:11px;overflow-wrap:anywhere}th,td{padding:3px 12px;text-align:left}</style><body>" + "".join(sections) + "</body></html>"


@router.post("/presentations/{pid}/pdf")
def pdf(pid: str, snapshot_id: str | None = None, body: PDFExportRequest | None = None, identity=Depends(resolve_contributor)):
    from playwright.sync_api import sync_playwright
    if snapshot_id:
        data = snapshot(snapshot_id)
    else:
        frozen = create_snapshot(pid, body or SnapshotCreateRequest(title="PDF export evidence"), identity)
        data = snapshot(frozen["id"])
    if data["id"] != pid:
        raise HTTPException(422, "Snapshot belongs to another presentation")
    dest = settings.exports_dir / f"presentation-{uuid.uuid4()}.pdf"
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        page = browser.new_page()
        page.set_content(export_html(data))
        page.pdf(path=str(dest), prefer_css_page_size=True, print_background=True)
        browser.close()
    return {"url": f"/api/exports/{dest.name}", "filename": dest.name}


@router.get("/exports/{filename}")
def export_file(filename: str):
    if Path(filename).name != filename or not filename.endswith(".pdf"):
        raise HTTPException(403, "Invalid export")
    path = settings.exports_dir / filename
    if not path.is_file():
        raise HTTPException(404, "Export not found")
    return FileResponse(path, filename=filename)


@router.get("/artifacts/{filename}/attachment")
def attachment(filename: str):
    if Path(filename).name != filename:
        raise HTTPException(403, "Invalid attachment")
    path = settings.attachments_dir / filename
    if not path.is_file():
        raise HTTPException(404, "Attachment not found")
    return FileResponse(path, headers={"Content-Disposition": "inline" if path.suffix in {".png", ".jpg", ".jpeg", ".webp"} else "attachment"})


@router.get("/meetings")
def meetings():
    with db_manager.read() as conn:
        return {"meetings": [decoded(r) for r in conn.execute("SELECT * FROM meetings ORDER BY updated_at DESC")]}


def save_meeting(conn, mid, values, identity, revision_number, summary):
    if values.get("presentation_id"):
        require_row(conn,"presentations","id",values["presentation_id"])
    if values.get("snapshot_id"):
        frozen=require_row(conn,"snapshots","id",values["snapshot_id"])
        if values.get("presentation_id") and frozen["presentation_id"]!=values["presentation_id"]:
            raise HTTPException(422,"Snapshot belongs to another presentation")
    for decision_id in values.get("decision_ids",[]):
        require_row(conn,"research_decisions","decision_id",decision_id)
    for key in ("agenda", "requested_revisions", "decision_ids", "action_items", "evidence_refs"):
        if key in values:
            values[key + "_json"] = json.dumps(values.pop(key))
    values.update(updated_by=identity.contributor_id, updated_at=now(), current_revision=revision_number)
    conn.execute("UPDATE meetings SET " + ",".join(f"{k}=?" for k in values) + " WHERE id=?", (*values.values(), mid))
    result = decoded(require_row(conn, "meetings", "id", mid))
    conn.execute("INSERT INTO meeting_revisions VALUES (?,?,?,?,?,?,?)", (str(uuid.uuid4()), mid, revision_number, json.dumps(result), identity.contributor_id, summary, now()))
    db_manager.upsert_search_entry(conn, "meeting", mid, result["title"], result["status"], result["discussion_notes"] + " " + result["supervisor_feedback"])
    return result


@router.post("/meetings")
def create_meeting(body: MeetingCreateRequest, identity=Depends(resolve_contributor)):
    mid = str(uuid.uuid4())
    with db_manager.write() as conn:
        conn.execute("INSERT INTO meetings (id,title,status,agenda_json,created_by,updated_by,created_at,updated_at) VALUES (?,?,?,'[]',?,?,?,?)", (mid, body.title, body.status, identity.contributor_id, identity.contributor_id, now(), now()))
        return save_meeting(conn, mid, body.model_dump(), identity, 1, "Created")


@router.patch("/meetings/{mid}")
def update_meeting(mid: str, body: MeetingUpdateRequest, identity=Depends(resolve_contributor)):
    with db_manager.write() as conn:
        row = require_row(conn, "meetings", "id", mid)
        check_revision(row, body.expected_revision)
        conn.execute("INSERT OR IGNORE INTO meeting_revisions VALUES (?,?,?,?,?,?,?)",(str(uuid.uuid4()),mid,row["current_revision"],json.dumps(decoded(row)),row["updated_by"],"Previous meeting state",row["updated_at"]))
        return save_meeting(conn, mid, body.model_dump(exclude_unset=True, exclude={"expected_revision", "change_summary"}), identity, row["current_revision"] + 1, body.change_summary)


@router.get("/meetings/{mid}/revisions")
def meeting_revisions(mid: str):
    with db_manager.read() as conn:
        return {"revisions": [decoded(r) for r in conn.execute("SELECT * FROM meeting_revisions WHERE meeting_id=? ORDER BY revision_number DESC", (mid,))]}
