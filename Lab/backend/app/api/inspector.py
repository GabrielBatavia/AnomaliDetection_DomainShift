"""
Image Inspector APIs: detailed single-image inspection, deterministic reconstructed
photometric preview (clearly labeled, never live inference), and precomputed NPZ
raw/smoothed anomaly map extraction with shared validation scale [1.17, 3.79].
"""

from __future__ import annotations

import io
import json
from typing import Any, Dict, Optional

import numpy as np
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response
from PIL import Image

from app.artifacts.adapters import safe_read_json
from app.database.db import db_manager
from app.security.paths import resolve_relative_in_root

router = APIRouter(prefix="/api/inspector", tags=["inspector"])


def _apply_deterministic_transform(img_rgb_u8: np.ndarray, family: str, param: float) -> np.ndarray:
    """
    Reproduce exact EXP003 deterministic photometric visualization formula from
    scripts/run_exp003_illumination_shift.py (for visual display only; NO model inference).
    """
    img_f32 = img_rgb_u8.astype(np.float32) / 255.0
    if family == "reference" or abs(param - 1.0) < 1e-9:
        raw = img_f32
    elif family == "brightness":
        raw = param * img_f32
    elif family == "gamma":
        raw = np.power(np.clip(img_f32, 0.0, 1.0), param)
    elif family == "contrast":
        mu = float(np.mean(img_f32))
        raw = mu + param * (img_f32 - mu)
    else:
        raise ValueError(f"Unsupported condition family: {family}")
    shifted = np.clip(raw, 0.0, 1.0)
    return np.round(shifted * 255.0).astype(np.uint8)


@router.get("/images/{image_id}")
def inspect_image(
    image_id: str,
    condition_id: str = Query(default="reference_1.00"),
):
    with db_manager.read() as conn:
        img = conn.execute("SELECT * FROM dataset_images WHERE image_id = ?", (image_id,)).fetchone()
        if not img:
            raise HTTPException(status_code=404, detail=f"Image '{image_id}' not found")

        cond_pred = conn.execute(
            "SELECT * FROM exp003_per_image_predictions WHERE image_id = ? AND condition_id = ?",
            (image_id, condition_id),
        ).fetchone()
        cond_meta = conn.execute(
            "SELECT * FROM exp003_conditions WHERE condition_id = ?",
            (condition_id,),
        ).fetchone()
        all_conds = conn.execute(
            "SELECT * FROM exp003_per_image_predictions WHERE image_id = ? ORDER BY family, param",
            (image_id,),
        ).fetchall()
        npz_row = conn.execute(
            "SELECT * FROM raw_anomaly_map_refs WHERE image_id = ? AND condition_id = ?",
            (image_id, condition_id),
        ).fetchone()
        any_npz_rows = conn.execute(
            "SELECT id, tag, condition_id, panel_relative_path FROM raw_anomaly_map_refs WHERE image_id = ?",
            (image_id,),
        ).fetchall()
        sim_pairs = conn.execute(
            "SELECT * FROM dataset_similarity_pairs WHERE image_id_1 = ? OR image_id_2 = ?",
            (image_id, image_id),
        ).fetchall()

    if cond_meta is None:
        raise HTTPException(404, "Unknown photometric condition")

    heatmap_scale, _ = safe_read_json("casting_active", "outputs/audit002/heatmap_scale_config.json")

    # Check if AUDIT002 corrected baseline panel exists for this image
    audit002_panel_rel: Optional[str] = None
    for sub in ("TP_all", "TP_rep", "TN_rep", "FP_all", "FN_all", "Near_Thresh"):
        prefix = sub.split("_")[0]
        candidate = f"outputs/audit002/corrected_heatmaps/{sub}/{prefix}_{image_id}.png"
        try:
            p = resolve_relative_in_root("casting_active", candidate)
            if p.exists():
                audit002_panel_rel = candidate
                break
        except Exception:
            pass

    npz_payload: Dict[str, Any] = {
        "available": False,
        "reason": (
            f"No precomputed raw anomaly map (.npz) was saved for ({image_id}, {condition_id}). "
            "Historical EXP003 stored raw patch/smoothed arrays only for 8 selected diagnostic cases. "
            "Lab does NOT run live model inference or fabricate missing heatmaps."
        ),
        "available_conditions_for_image": [dict(r) for r in any_npz_rows],
    }

    if npz_row is not None:
        try:
            npz_path = resolve_relative_in_root("casting_active", npz_row["npz_relative_path"])
            if npz_path.exists():
                z = np.load(npz_path, allow_pickle=False)
                npz_payload = {
                    "available": True,
                    "tag": npz_row["tag"],
                    "npz_relative_path": npz_row["npz_relative_path"],
                    "panel_relative_path": npz_row["panel_relative_path"],
                    "raw_patch_orig": np.round(z["raw_patch_orig"].astype(float), 5).tolist(),
                    "raw_patch_shifted": np.round(z["raw_patch_shifted"].astype(float), 5).tolist(),
                    "smoothed_orig": np.round(z["smoothed_orig"].astype(float), 4).tolist(),
                    "smoothed_shifted": np.round(z["smoothed_shifted"].astype(float), 4).tolist(),
                    "diagnostics": {
                        "raw_patch_orig_max": npz_row["raw_patch_orig_max"],
                        "raw_patch_shifted_max": npz_row["raw_patch_shifted_max"],
                        "smoothed_orig_max": npz_row["smoothed_orig_max"],
                        "smoothed_shifted_max": npz_row["smoothed_shifted_max"],
                        "patch_rank_spearman": npz_row["patch_rank_spearman"],
                        "top1_patch_changed": bool(npz_row["top1_patch_changed"]),
                    },
                    "localization_disclaimer": "Heatmaps show uncalibrated feature-distance responses (frozen validation scale [1.17, 3.79]), NOT calibrated pixel probabilities or validated defect localization.",
                }
        except Exception as exc:
            npz_payload["reason"] = f"Error loading stored NPZ map: {exc}"

    return {
        "image": dict(img),
        "original_image_url": f"/api/dataset/images/{image_id}/file",
        "model_input_preview_url": f"/api/inspector/images/{image_id}/render?condition_id=reference_1.00&size=256",
        "transformed_preview_url": f"/api/inspector/images/{image_id}/render?condition_id={condition_id}&size=256",
        "transformed_preview_is_reconstructed": True,
        "transformed_preview_note": "Deterministic local PIL Bilinear / photometric transform visualization matching EXP003 formula; NOT a live model inference run.",
        "selected_condition": dict(cond_meta) if cond_meta else None,
        "condition_prediction": dict(cond_pred) if cond_pred else None,
        "all_condition_predictions": [dict(c) for c in all_conds],
        "audit002_corrected_panel_url": f"/api/artifacts/image?root_id=casting_active&path={audit002_panel_rel}" if audit002_panel_rel else None,
        "heatmap_scale": heatmap_scale,
        "stored_map": npz_payload,
        "near_duplicate_pairs": [dict(s) for s in sim_pairs],
    }


@router.get("/images/{image_id}/render")
def render_deterministic_preview(
    image_id: str,
    condition_id: str = Query(default="reference_1.00"),
    size: int = Query(default=256, ge=64, le=512),
):
    """
    Deterministic reconstructed visual rendering of EXP003 photometric condition + PIL Bilinear resize.
    Clearly labeled as reconstructed visualization; performs zero model inference.
    """
    with db_manager.read() as conn:
        img = conn.execute("SELECT relative_path FROM dataset_images WHERE image_id = ?", (image_id,)).fetchone()
        cond = conn.execute("SELECT family, param FROM exp003_conditions WHERE condition_id = ?", (condition_id,)).fetchone()
    if not img:
        raise HTTPException(status_code=404, detail="Image not found")
    if not cond:
        raise HTTPException(404, "Unknown photometric condition")
    family = cond["family"] if cond else "reference"
    param = float(cond["param"]) if cond else 1.0

    src_path = resolve_relative_in_root("casting_active", img["relative_path"])
    with Image.open(src_path) as im:
        arr = np.asarray(im.convert("RGB"), dtype=np.uint8)
    shifted_u8 = _apply_deterministic_transform(arr, family, param)
    pil_out = Image.fromarray(shifted_u8, mode="RGB")
    if size != pil_out.width:
        pil_out = pil_out.resize((size, size), resample=Image.Resampling.BILINEAR)
    buf = io.BytesIO()
    pil_out.save(buf, format="PNG")
    return Response(
        content=buf.getvalue(),
        media_type="image/png",
        headers={"X-Lab-Visualization-Mode": "reconstructed_deterministic_preview"},
    )
