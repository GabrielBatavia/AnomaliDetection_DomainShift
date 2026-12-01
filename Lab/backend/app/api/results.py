"""Scientific Results Explorer APIs (EXP001, EXP002, EXP003) using validated source artifacts."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

import numpy as np
from fastapi import APIRouter, HTTPException, Query

from app.artifacts.adapters import safe_read_json
from app.database.db import db_manager

router = APIRouter(prefix="/api/results", tags=["results"])


def _compute_roc_pr_curves(scores: np.ndarray, labels: np.ndarray) -> Dict[str, Any]:
    """Compute exact step ROC and PR curves from precomputed scores without ML dependencies."""
    if len(scores) == 0 or len(np.unique(labels)) < 2:
        return {"roc": None, "pr": None, "unavailable_reason": "Single-class subset; ROC/PR undefined."}

    order = np.argsort(-scores, kind="mergesort")
    y = labels[order]
    s = scores[order]

    pos_total = int(np.sum(y == 1))
    neg_total = int(np.sum(y == 0))
    tps = np.cumsum(y == 1)
    fps = np.cumsum(y == 0)

    # Distinct score thresholds
    distinct_idx = np.where(np.diff(s))[0]
    thresh_idx = np.r_[distinct_idx, y.size - 1]
    tps_d = tps[thresh_idx]
    fps_d = fps[thresh_idx]
    thresholds = s[thresh_idx]

    fpr = np.r_[0.0, fps_d / neg_total]
    tpr = np.r_[0.0, tps_d / pos_total]

    precision = tps_d / (tps_d + fps_d)
    recall = tps_d / pos_total
    # Prepend recall=0, precision=1 for standard PR curve visualization
    pr_recall = np.r_[0.0, recall]
    pr_precision = np.r_[1.0, precision]

    # Downsample gracefully for compact chart JSON while preserving endpoints
    def _thin(arr_x: np.ndarray, arr_y: np.ndarray, max_pts: int = 220) -> tuple[list[float], list[float]]:
        if len(arr_x) <= max_pts:
            return [round(float(v), 6) for v in arr_x], [round(float(v), 6) for v in arr_y]
        idx = np.unique(np.linspace(0, len(arr_x) - 1, max_pts, dtype=int))
        return [round(float(arr_x[i]), 6) for i in idx], [round(float(arr_y[i]), 6) for i in idx]

    roc_x, roc_y = _thin(fpr, tpr)
    pr_x, pr_y = _thin(pr_recall, pr_precision)
    return {
        "roc": {"fpr": roc_x, "tpr": roc_y},
        "pr": {"recall": pr_x, "precision": pr_y},
        "n_pos": pos_total,
        "n_neg": neg_total,
        "min_threshold": float(thresholds.min()),
        "max_threshold": float(thresholds.max()),
    }


@router.get("/exp001")
def get_exp001_results():
    metrics_json, _ = safe_read_json("casting_active", "experiments/001_patchcore_baseline/metrics.json")
    thresh_json, _ = safe_read_json("casting_active", "experiments/001_patchcore_baseline/threshold.json")
    indep_json, _ = safe_read_json("casting_active", "independent_review/evidence/baseline_independent_metrics.json")
    if not isinstance(metrics_json,dict) or not isinstance(thresh_json,dict):
        raise HTTPException(409,"Baseline source metrics or calibration file is missing, invalid or still being written. No substitute values were generated.")

    with db_manager.read() as conn:
        val_rows = conn.execute("SELECT * FROM exp001_validation_scores ORDER BY anomaly_score ASC").fetchall()
        test_rows = conn.execute(
            "SELECT image_id, original_filename, ground_truth_class, numeric_label, exp001_score, exp001_predicted_label, exp001_outcome FROM dataset_images WHERE split = 'test' ORDER BY exp001_score DESC"
        ).fetchall()
        prev_rows = [
            json.loads(r["row_json"])
            for r in conn.execute("SELECT row_json FROM exp003_statistics_bundle WHERE table_name = 'hypothetical_prevalence'").fetchall()
        ]

    scores = np.array([float(r["exp001_score"]) for r in test_rows], dtype=np.float64)
    labels = np.array([int(r["numeric_label"]) for r in test_rows], dtype=np.int32)
    curves = _compute_roc_pr_curves(scores, labels)

    normal_scores = [float(r["exp001_score"]) for r in test_rows if r["numeric_label"] == 0]
    defective_scores = [float(r["exp001_score"]) for r in test_rows if r["numeric_label"] == 1]
    val_scores = [float(r["anomaly_score"]) for r in val_rows]

    return {
        "metrics": metrics_json,
        "independent_metrics": indep_json,
        "threshold": thresh_json,
        "validation_scores": [dict(r) for r in val_rows],
        "curves": curves,
        "score_distributions": {
            "validation_normal": val_scores,
            "test_normal": normal_scores,
            "test_defective": defective_scores,
        },
        "hypothetical_prevalence": prev_rows,
        "misclassified": [dict(r) for r in test_rows if r["exp001_outcome"] in {"FP", "FN"}],
    }


@router.get("/exp002")
def get_exp002_results():
    with db_manager.read() as conn:
        bundle_rows = conn.execute("SELECT table_name, row_json FROM exp002_statistics_bundle").fetchall()
        img_rows = conn.execute(
            "SELECT image_id, original_filename, split, ground_truth_class, mean_intensity, std_intensity, fg_mean_intensity, bright_pixel_prop_gt200, dark_pixel_prop_lt50, exp001_score, exp001_outcome FROM dataset_images"
        ).fetchall()

    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for r in bundle_rows:
        grouped.setdefault(r["table_name"], []).append(json.loads(r["row_json"]))

    return {
        "tables": grouped,
        "image_photometrics": [dict(r) for r in img_rows],
        "foreground_correction_note": "Reviewer Finding F01 / Insight I8: gray >= 116 (training Otsu median) selects 99.57% of four 32x32 corner background boxes and drops dark impeller regions. Treat fg_mean strictly as a high-intensity pixel subset, not isolated physical foreground.",
    }


@router.get("/exp003")
def get_exp003_results():
    with db_manager.read() as conn:
        conds = [dict(r) for r in conn.execute("SELECT * FROM exp003_conditions ORDER BY family, param").fetchall()]
        bundle_rows = conn.execute("SELECT table_name, row_json FROM exp003_statistics_bundle").fetchall()
        vuln_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT image_id, original_filename, ground_truth_class, exp001_score, exp001_outcome, rejection_count_11, rejection_count_all_15, max_abs_delta FROM dataset_images WHERE split = 'test' ORDER BY rejection_count_11 DESC, max_abs_delta DESC"
            ).fetchall()
        ]
        counts = conn.execute("SELECT COUNT(DISTINCT image_id),COUNT(*),MIN(fixed_threshold) FROM exp003_per_image_predictions").fetchone()

    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for r in bundle_rows:
        grouped.setdefault(r["table_name"], []).append(json.loads(r["row_json"]))

    return {
        "unique_condition_count": len(conds),
        "source_test_image_count": counts[0],
        "total_inferences": counts[1],
        "fixed_threshold_tau": counts[2],
        "conditions": conds,
        "tables": grouped,
        "individual_vulnerability": vuln_rows,
        "scientific_disclosures": [
            "15 unique conditions across 870 identical source test images = 13,050 paired inferences (not 13,050 independent samples).",
            "Plotting charts duplicate reference_1.00 across Brightness, Gamma, and Contrast series for visual baseline anchoring.",
            "Contrast 0.70 rounding discrepancy: table AUROC 0.99832 vs 6-decimal CSV recomputation 0.998309571 (one cross-class score tie).",
            "confidence_intervals.csv point_estimate reports bootstrap mean rather than observed delta (e.g., brightness_0.60 observed delta FPR +0.32584 vs bootstrap mean +0.32520).",
            "Brightness, Gamma, and Contrast parameter levels are NOT severity-matched.",
        ],
    }


@router.get("/exp003/condition/{condition_id}")
def get_exp003_condition_detail(
    condition_id: str,
    class_filter: Optional[str] = Query(default=None, pattern="^(normal|defective)$"),
    flipped_only: bool = False,
):
    with db_manager.read() as conn:
        cond = conn.execute("SELECT * FROM exp003_conditions WHERE condition_id = ?", (condition_id,)).fetchone()
        if not cond:
            raise HTTPException(status_code=404, detail=f"Condition '{condition_id}' not found")

        sql = """
            SELECT p.*, d.original_filename, d.ground_truth_class, d.exp001_outcome
            FROM exp003_per_image_predictions p
            JOIN dataset_images d ON d.image_id = p.image_id
            WHERE p.condition_id = ?
        """
        params: list = [condition_id]
        if class_filter == "normal":
            sql += " AND p.numeric_label = 0"
        elif class_filter == "defective":
            sql += " AND p.numeric_label = 1"
        if flipped_only:
            sql += " AND p.prediction_flipped = 1"
        sql += " ORDER BY p.abs_score_change DESC"
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]

        # Also fetch full score distribution & curve for this condition
        all_rows = conn.execute(
            "SELECT numeric_label, shifted_score, original_score FROM exp003_per_image_predictions WHERE condition_id = ?",
            (condition_id,),
        ).fetchall()

    scores = np.array([float(r["shifted_score"]) for r in all_rows], dtype=np.float64)
    labels = np.array([int(r["numeric_label"]) for r in all_rows], dtype=np.int32)
    curves = _compute_roc_pr_curves(scores, labels)

    return {
        "condition": dict(cond),
        "curves": curves,
        "normal_shifted_scores": [float(r["shifted_score"]) for r in all_rows if r["numeric_label"] == 0],
        "defective_shifted_scores": [float(r["shifted_score"]) for r in all_rows if r["numeric_label"] == 1],
        "normal_orig_scores": [float(r["original_score"]) for r in all_rows if r["numeric_label"] == 0],
        "defective_orig_scores": [float(r["original_score"]) for r in all_rows if r["numeric_label"] == 1],
        "predictions": rows,
    }
