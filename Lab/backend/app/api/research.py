"""Research Journey, Theory, Methodology, Literature, Experiments, and Global FTS5 Search APIs."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Depends
from pydantic import BaseModel, Field, ConfigDict
from app.security.auth import resolve_contributor
from app.api.workspace import decoded, now, require_row, check_revision
import uuid

from app.database.db import db_manager

router = APIRouter(prefix="/api", tags=["research"])


@router.get("/journey")
def get_journey():
    with db_manager.read() as conn:
        rows = conn.execute("SELECT * FROM research_journeys ORDER BY sequence_order ASC").fetchall()
    out = []
    for r in rows:
        d = dict(r)
        for k in (
            "methods_investigated_json",
            "key_results_json",
            "problems_encountered_json",
            "decisions_made_json",
            "supporting_evidence_json",
            "related_documents_json",
            "related_experiments_json",
            "remaining_limitations_json",
        ):
            d[k.replace("_json", "")] = json.loads(d.pop(k))
        out.append(d)
    return {"stages": out}


@router.get("/theory")
def get_theory(category: Optional[str] = None):
    query = "SELECT * FROM theory_concepts"
    params: list[str] = []
    if category:
        query += " WHERE category = ?"
        params.append(category)
    query += " ORDER BY sort_order ASC"
    with db_manager.read() as conn:
        rows = conn.execute(query, params).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["equations"] = json.loads(d.pop("equations_json"))
        d["code_references"] = json.loads(d.pop("code_references_json"))
        out.append(d)
    return {"concepts": out}


class TheoryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1)
    level1_conceptual: Optional[str] = Field(default=None, max_length=20000)
    level2_mathematical: Optional[str] = Field(default=None, max_length=20000)
    level3_implementation: Optional[str] = Field(default=None, max_length=20000)
    limitations_note: Optional[str] = Field(default=None, max_length=4000)


@router.patch("/theory/{concept_id}")
def edit_theory(concept_id: str, body: TheoryUpdate, identity=Depends(resolve_contributor)):
    with db_manager.write() as conn:
        row = require_row(conn, "theory_concepts", "id", concept_id)
        check_revision(row, body.expected_revision)
        conn.execute("INSERT OR IGNORE INTO theory_revisions VALUES (?,?,?,?,?,?)", (str(uuid.uuid4()),concept_id,row["current_revision"],json.dumps(decoded(row)),row["updated_by"],row["updated_at"]))
        updates=body.model_dump(exclude_unset=True,exclude={"expected_revision"})
        if any(value is None for value in updates.values()):
            raise HTTPException(422,"Explanations must be strings")
        updates.update(current_revision=row["current_revision"]+1,human_edited=1,updated_by=identity.contributor_id,updated_at=now())
        conn.execute("UPDATE theory_concepts SET "+",".join(f"{key}=?" for key in updates)+" WHERE id=?",(*updates.values(),concept_id))
        result=decoded(require_row(conn,"theory_concepts","id",concept_id))
        conn.execute("INSERT INTO theory_revisions VALUES (?,?,?,?,?,?)",(str(uuid.uuid4()),concept_id,result["current_revision"],json.dumps(result),identity.contributor_id,now()))
        db_manager.upsert_search_entry(conn,"theory",concept_id,result["title"],result["category"],result["level1_conceptual"]+" "+result["level2_mathematical"]+" "+result["level3_implementation"])
        return result


@router.get("/theory/{concept_id}/revisions")
def theory_revisions(concept_id: str):
    with db_manager.read() as conn:
        return {"revisions":[decoded(r) for r in conn.execute("SELECT * FROM theory_revisions WHERE concept_id=? ORDER BY revision_number DESC",(concept_id,))]}


@router.get("/methodology")
def get_methodology():
    with db_manager.read() as conn:
        rows = conn.execute("SELECT * FROM methodology_stages ORDER BY stage_order ASC").fetchall()
    stages = []
    for r in rows:
        d = dict(r)
        for k in ("source_files_json", "config_refs_json", "artifacts_json", "theory_concept_ids_json", "finding_ids_json"):
            d[k.replace("_json", "")] = json.loads(d.pop(k))
        stages.append(d)

    comparison = [
        {
            "aspect": "Backbone & Frozen Weights",
            "official_paper": "WideResNet50-2 (or ResNet-50 / ensemble), ImageNet-1K pretrained",
            "official_repo": "WideResNet50-2 (IMAGENET1K_V1), eval mode",
            "local_simplified": "WideResNet50-2 (IMAGENET1K_V1), eval mode, requires_grad=False",
            "material_difference": False,
        },
        {
            "aspect": "Input Preprocessing",
            "official_paper": "Resize 256 -> CenterCrop 224 (MVTec AD default)",
            "official_repo": "Resize + CenterCrop (configurable)",
            "local_simplified": "PIL Bilinear Resize 512 -> 256 (NO CenterCrop)",
            "material_difference": True,
        },
        {
            "aspect": "Multi-Scale Feature Construction",
            "official_paper": "Locally aware patch-level features from layer2 + layer3",
            "official_repo": "Per-layer unfold patchification + spatial alignment + MeanMapper / Aggregator (adaptive_avg_pool1d)",
            "local_simplified": "Bilinear upsample layer3 (16x16 -> 32x32) + concat(layer2) + nn.AvgPool2d(3x3, stride=1, padding=1, count_include_pad=True)",
            "material_difference": True,
        },
        {
            "aspect": "Coreset Subsampling",
            "official_paper": "10% or 1% minimax greedy coreset with JL 128-d random projection",
            "official_repo": "GreedyCoresetSampler / ApproximateGreedyCoresetSampler",
            "local_simplified": "target_capacity=5000 overrides coreset_ratio=0.1 -> 5,000 / 358,400 = 1.395% effective ratio (JL 128-d)",
            "material_difference": True,
        },
        {
            "aspect": "Nearest-Neighbor Scoring",
            "official_paper": "Eq. (7) softmax local density reweighting across b=9 neighbors",
            "official_repo": "Default scoring path uses exact FAISS IndexFlatL2 (squared L2) without softmax reweighting",
            "local_simplified": "Exact chunked torch.cdist(p=2) 1-NN Euclidean L2 distance, max across 32x32 grid",
            "material_difference": True,
        },
        {
            "aspect": "Threshold Calibration",
            "official_paper": "AUROC + F1-optimal / PRO evaluation",
            "official_repo": "AUROC / PRO evaluation",
            "local_simplified": "Frozen 95th percentile (linear interpolation) on 80 normal validation images (tau = 2.367706)",
            "material_difference": True,
        },
    ]
    return {"stages": stages, "patchcore_comparison": comparison}


@router.get("/literature")
def get_literature(q: Optional[str] = None, review_status: Optional[str] = None):
    query = "SELECT * FROM literature_entries WHERE 1=1"
    params: list[str] = []
    if q:
        like = f"%{q}%"
        query += " AND (title LIKE ? OR authors LIKE ? OR method LIKE ? OR limitations LIKE ?)"
        params.extend([like, like, like, like])
    if review_status:
        query += " AND review_status LIKE ?"
        params.append(f"%{review_status}%")
    query += " ORDER BY year ASC, id ASC"
    with db_manager.read() as conn:
        rows = conn.execute(query, params).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["claim_ids"] = json.loads(d.pop("claim_ids_json"))
        d["local_reference_paths"] = json.loads(d.pop("local_reference_paths_json"))
        out.append(d)
    return {"entries": out}


@router.get("/experiments")
def list_experiments():
    with db_manager.read() as conn:
        rows = conn.execute("SELECT * FROM experiments ORDER BY executed_at IS NULL, executed_at ASC, experiment_id ASC").fetchall()
        hist = conn.execute("SELECT * FROM historical_phase_benchmarks ORDER BY phase_code, id").fetchall()
    exps = []
    for r in rows:
        d = dict(r)
        d["hypotheses"] = json.loads(d.pop("hypotheses_json"))
        d["config"] = json.loads(d.pop("config_json"))
        d["metrics_summary"] = json.loads(d.pop("metrics_summary_json"))
        d["limitations"] = json.loads(d.pop("limitations_json"))
        d["related_finding_ids"] = json.loads(d.pop("related_finding_ids_json"))
        d["related_decision_ids"] = json.loads(d.pop("related_decision_ids_json"))
        exps.append(d)
    hist_out = []
    for h in hist:
        hd = dict(h)
        hd["summary_metrics"] = json.loads(hd.pop("summary_metrics_json"))
        hist_out.append(hd)
    return {"experiments": exps, "historical_benchmarks": hist_out}


@router.get("/experiments/{experiment_id}")
def get_experiment_detail(experiment_id: str):
    with db_manager.read() as conn:
        r = conn.execute("SELECT * FROM experiments WHERE experiment_id = ?", (experiment_id,)).fetchone()
        if not r:
            raise HTTPException(status_code=404, detail=f"Experiment '{experiment_id}' not found")
        arts = conn.execute("SELECT * FROM artifacts WHERE experiment_id = ?", (experiment_id,)).fetchall()
    d = dict(r)
    d["hypotheses"] = json.loads(d.pop("hypotheses_json"))
    d["config"] = json.loads(d.pop("config_json"))
    d["metrics_summary"] = json.loads(d.pop("metrics_summary_json"))
    d["limitations"] = json.loads(d.pop("limitations_json"))
    d["related_finding_ids"] = json.loads(d.pop("related_finding_ids_json"))
    d["related_decision_ids"] = json.loads(d.pop("related_decision_ids_json"))
    d["artifacts"] = [dict(a) for a in arts]
    return d


@router.get("/search")
def global_search(
    q: str = Query(min_length=1, max_length=120),
    entity_type: Optional[str] = None,
    limit: int = Query(default=40, ge=1, le=100),
):
    # Clean FTS5 query safely (escape quotes)
    terms = [t.strip().replace('"', "") for t in q.split() if t.strip()]
    if not terms:
        return {"query": q, "results": []}
    fts_expr = " ".join(f'"{t}"*' for t in terms)

    sql = """
        SELECT entity_type, entity_id, title, subtitle,
               snippet(search_index, 4, '<mark>', '</mark>', '...', 24) as snippet,
               bm25(search_index) as rank
        FROM search_index
        WHERE search_index MATCH ?
    """
    params: list = [fts_expr]
    if entity_type:
        sql += " AND entity_type = ?"
        params.append(entity_type)
    sql += " ORDER BY rank LIMIT ?"
    params.append(limit)

    with db_manager.read() as conn:
        try:
            rows = conn.execute(sql, params).fetchall()
        except Exception:
            # Fallback safe LIKE search if special syntax causes FTS error
            like = f"%{q}%"
            rows = conn.execute(
                """
                SELECT entity_type, entity_id, title, subtitle, substr(body, 1, 180) as snippet, 0.0 as rank
                FROM search_index
                WHERE title LIKE ? OR body LIKE ? OR entity_id LIKE ?
                LIMIT ?
                """,
                (like, like, like, limit),
            ).fetchall()

    return {"query": q, "results": [dict(r) for r in rows]}
