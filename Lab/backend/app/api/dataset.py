"""Dataset Explorer, Paginated Gallery, Image Detail, Similarity & Integrity APIs."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from app.artifacts.adapters import safe_read_json
from app.core.config import settings
from app.database.db import db_manager
from app.security.paths import PathSecurityError, resolve_relative_in_root

router = APIRouter(prefix="/api/dataset", tags=["dataset"])


@router.get("/summary")
def get_dataset_summary():
    with db_manager.read() as conn:
        collections = [dict(r) for r in conn.execute("SELECT * FROM dataset_collections").fetchall()]
        split_counts = [
            dict(r)
            for r in conn.execute(
                "SELECT split, ground_truth_class, COUNT(*) as count FROM dataset_images GROUP BY split, ground_truth_class"
            ).fetchall()
        ]
        outcome_counts = [
            dict(r)
            for r in conn.execute(
                "SELECT COALESCE(exp001_outcome, 'N/A') as outcome, COUNT(*) as count FROM dataset_images GROUP BY exp001_outcome"
            ).fetchall()
        ]
        sim_counts = [
            dict(r)
            for r in conn.execute(
                "SELECT classification, COUNT(*) as total, SUM(is_cross_split) as cross_split, SUM(is_train_test) as train_test, SUM(is_cross_label) as cross_label FROM dataset_similarity_pairs GROUP BY classification"
            ).fetchall()
        ]
        graph_sum = [
            json.loads(r["row_json"])
            for r in conn.execute("SELECT row_json FROM exp003_statistics_bundle WHERE table_name = 'candidate_graph_summary'").fetchall()
        ]
        leak_sens = [
            json.loads(r["row_json"])
            for r in conn.execute("SELECT row_json FROM exp003_statistics_bundle WHERE table_name = 'leakage_sensitivity'").fetchall()
        ]

    dl_manifest, _ = safe_read_json("casting_active", "data/manifests/download_manifest.json")
    kaggle_meta, _ = safe_read_json("casting_active", "outputs/audit002/kaggle_metadata_evidence.json")
    ds_int, _ = safe_read_json("casting_active", "outputs/audit002/dataset_integrity_verification.json")
    near_sum, _ = safe_read_json("casting_active", "outputs/audit002/near_duplicate_summary.json")

    return {
        "collections": collections,
        "split_counts": split_counts,
        "outcome_counts": outcome_counts,
        "similarity_counts": sim_counts,
        "candidate_graph_summary": graph_sum,
        "leakage_sensitivity": leak_sens,
        "download_manifest": dl_manifest,
        "kaggle_metadata": kaggle_meta,
        "integrity_verification": ds_int,
        "near_duplicate_summary": near_sum,
        "limitations": [
            "1,300 images represent total frames, not verified unique physical impellers (no serial IDs).",
            "No camera, exposure, lighting, or acquisition batch metadata exist.",
            "No ground-truth pixel defect segmentation masks exist.",
            "Absence of exact duplicates does NOT prove physical-component independence.",
            "Near-duplicate pHash candidates are similarity heuristics, not confirmed identical parts.",
        ],
    }


@router.get("/images")
def list_dataset_images(
    q: Optional[str] = None,
    split: Optional[str] = None,
    ground_truth_class: Optional[str] = None,
    outcome: Optional[str] = None,
    min_brightness: Optional[float] = None,
    max_brightness: Optional[float] = None,
    min_contrast: Optional[float] = None,
    max_contrast: Optional[float] = None,
    sort_by: str = Query(default="image_id", pattern="^(image_id|original_filename|mean_intensity|std_intensity|exp001_score|rejection_count_11)$"),
    sort_dir: str = Query(default="asc", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=36, ge=1, le=120),
):
    where = ["1=1"]
    params: list = []
    if q:
        like = f"%{q}%"
        where.append("(image_id LIKE ? OR original_filename LIKE ?)")
        params.extend([like, like])
    if split:
        where.append("split = ?")
        params.append(split)
    if ground_truth_class:
        where.append("ground_truth_class = ?")
        params.append(ground_truth_class)
    if outcome:
        where.append("exp001_outcome = ?")
        params.append(outcome)
    if min_brightness is not None:
        where.append("mean_intensity >= ?")
        params.append(min_brightness)
    if max_brightness is not None:
        where.append("mean_intensity <= ?")
        params.append(max_brightness)
    if min_contrast is not None:
        where.append("std_intensity >= ?")
        params.append(min_contrast)
    if max_contrast is not None:
        where.append("std_intensity <= ?")
        params.append(max_contrast)

    where_sql = " AND ".join(where)
    order_sql = f"{sort_by} {'ASC' if sort_dir == 'asc' else 'DESC'} NULLS LAST"
    offset = (page - 1) * page_size

    with db_manager.read() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM dataset_images WHERE {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM dataset_images WHERE {where_sql} ORDER BY {order_sql} LIMIT ? OFFSET ?",
            params + [page_size, offset],
        ).fetchall()

    items = []
    for r in rows:
        d = dict(r)
        d["image_url"] = f"/api/dataset/images/{d['image_id']}/file"
        items.append(d)

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
        "items": items,
    }


@router.get("/images/{image_id}")
def get_dataset_image_detail(image_id: str):
    with db_manager.read() as conn:
        img = conn.execute("SELECT * FROM dataset_images WHERE image_id = ?", (image_id,)).fetchone()
        if not img:
            raise HTTPException(status_code=404, detail=f"Image '{image_id}' not found")
        conds = conn.execute(
            "SELECT * FROM exp003_per_image_predictions WHERE image_id = ? ORDER BY family, param",
            (image_id,),
        ).fetchall()
        sim_pairs = conn.execute(
            "SELECT * FROM dataset_similarity_pairs WHERE image_id_1 = ? OR image_id_2 = ? ORDER BY phash_hamming_dist ASC, best_rot_ssim DESC",
            (image_id, image_id),
        ).fetchall()
        maps = conn.execute(
            "SELECT * FROM raw_anomaly_map_refs WHERE image_id = ?",
            (image_id,),
        ).fetchall()

    d = dict(img)
    d["image_url"] = f"/api/dataset/images/{image_id}/file"
    d["exp003_conditions"] = [dict(c) for c in conds]
    d["near_duplicate_pairs"] = [dict(s) for s in sim_pairs]
    d["stored_anomaly_maps"] = [dict(m) for m in maps]
    return d


@router.get("/images/{image_id}/file")
def get_dataset_image_file(image_id: str):
    with db_manager.read() as conn:
        row = conn.execute("SELECT relative_path FROM dataset_images WHERE image_id = ?", (image_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Image '{image_id}' not found")
    try:
        resolved = resolve_relative_in_root("casting_active", row["relative_path"])
    except PathSecurityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    if not resolved.exists() or not resolved.is_file():
        raise HTTPException(status_code=404, detail=f"Source image file missing on disk: {row['relative_path']}")
    return FileResponse(resolved, media_type="image/jpeg")


@router.get("/similarity")
def list_similarity_pairs(
    classification: Optional[str] = None,
    cross_split_only: bool = False,
    train_test_only: bool = False,
    cross_label_only: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=40, ge=1, le=200),
):
    where = ["1=1"]
    params: list = []
    if classification:
        where.append("classification = ?")
        params.append(classification)
    if cross_split_only:
        where.append("is_cross_split = 1")
    if train_test_only:
        where.append("is_train_test = 1")
    if cross_label_only:
        where.append("is_cross_label = 1")
    where_sql = " AND ".join(where)
    offset = (page - 1) * page_size
    with db_manager.read() as conn:
        total = conn.execute(f"SELECT COUNT(*) FROM dataset_similarity_pairs WHERE {where_sql}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM dataset_similarity_pairs WHERE {where_sql} ORDER BY best_rot_ssim DESC NULLS LAST, phash_hamming_dist ASC LIMIT ? OFFSET ?",
            params + [page_size, offset],
        ).fetchall()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [dict(r) for r in rows],
    }


@router.get("/candidate-graph")
def candidate_graph(min_ssim: float = Query(default=0.99, ge=0.0, le=1.0)):
    with db_manager.read() as conn:
        pairs = [dict(r) for r in conn.execute("SELECT * FROM dataset_similarity_pairs WHERE best_rot_ssim>=? ORDER BY pair_id", (min_ssim,))]
    parent = {}
    def find(node):
        parent.setdefault(node, node)
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node
    for pair in pairs:
        parent[find(pair["image_id_1"])] = find(pair["image_id_2"])
    groups = {}
    for node in list(parent):
        groups.setdefault(find(node), []).append(node)
    components = [{"nodes": sorted(nodes), "edges": [p for p in pairs if p["image_id_1"] in nodes]} for nodes in groups.values()]
    components.sort(key=lambda c: len(c["nodes"]), reverse=True)
    return {"min_ssim": min_ssim, "candidate_edge_count": len(pairs), "components": components, "interpretation": "Connected components of heuristic similarity candidates; not confirmed physical-component groups."}
