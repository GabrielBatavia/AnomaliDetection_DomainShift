"""
Idempotent Scientific & Historical Migration Engine for Lab.

Imports verified artifacts from protected research directories (Phases A-E) into SQLite
without modifying any protected file and without overwriting human-edited pages/meetings.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.artifacts.adapters import (
    safe_file_sha256,
    safe_read_csv,
    safe_read_json,
    safe_read_text,
    safe_read_yaml,
    to_bool_int,
    to_float,
    to_int,
)
from app.core.config import LabSettings, settings
from app.database.db import DatabaseManager, db_manager, record_activity
from app.security.paths import resolve_relative_in_root
from app.services.seed_content import (
    get_initial_decisions,
    get_initial_draft_meeting,
    get_initial_research_pages,
    get_initial_supervisor_presentation,
    get_literature_entries,
    get_methodology_stages,
    get_research_journey_stages,
    get_review_insights,
    get_review_qa,
    get_theory_concepts,
)
from app.services.theory_content import supplemental_concepts
from app.services.scientific_validation import validate_import


def _blocks_plain_text(blocks: list[dict[str, Any]]) -> str:
    out: list[str] = []
    for b in blocks:
        if isinstance(b.get("content"), str):
            out.append(b["content"])
        elif isinstance(b.get("content"), list):
            for span in b["content"]:
                if isinstance(span, dict) and isinstance(span.get("text"), str):
                    out.append(span["text"])
        props = b.get("props")
        if isinstance(props, dict):
            for k in ("title", "caption", "label"):
                if isinstance(props.get(k), str):
                    out.append(props[k])
    return " ".join(out)


def _register_artifact(
    conn: sqlite3.Connection,
    artifact_id: str,
    logical_type: str,
    research_phase: str,
    experiment_id: Optional[str],
    root_id: str,
    rel_path: str,
    verification_status: str = "verified",
    warnings: Optional[List[str]] = None,
    compute_hash: bool = False,
    cfg: LabSettings = settings,
) -> bool:
    try:
        p = resolve_relative_in_root(root_id, rel_path, cfg)
        exists = p.exists() and p.is_file()
    except Exception as exc:
        exists = False
        warnings = (warnings or []) + [str(exc)]

    if not exists:
        conn.execute(
            """
            INSERT INTO artifacts (
                artifact_id, logical_type, research_phase, experiment_id, root_id, relative_path,
                file_format, file_size_bytes, modified_at, content_hash, source_status,
                verification_status, state, import_warnings_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, '', '', 'missing', 'missing', 'missing', ?)
            ON CONFLICT(root_id, relative_path) DO UPDATE SET
                state = 'missing', import_warnings_json = excluded.import_warnings_json
            """,
            (
                artifact_id,
                logical_type,
                research_phase,
                experiment_id,
                root_id,
                rel_path,
                Path(rel_path).suffix.lstrip(".") or "unknown",
                json.dumps(warnings or ["File not found at migration time"]),
            ),
        )
        return False

    st = p.stat()
    mtime_iso = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat()
    digest = safe_file_sha256(p) if (compute_hash and st.st_size <= 25 * 1024 * 1024) else ""
    conn.execute(
        """
        INSERT INTO artifacts (
            artifact_id, logical_type, research_phase, experiment_id, root_id, relative_path,
            file_format, file_size_bytes, modified_at, content_hash, source_status,
            verification_status, state, import_warnings_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'protected_read_only', ?, 'verified', ?)
        ON CONFLICT(root_id, relative_path) DO UPDATE SET
            logical_type = excluded.logical_type,
            research_phase = excluded.research_phase,
            experiment_id = excluded.experiment_id,
            file_size_bytes = excluded.file_size_bytes,
            modified_at = excluded.modified_at,
            content_hash = CASE WHEN excluded.content_hash != '' THEN excluded.content_hash ELSE artifacts.content_hash END,
            verification_status = excluded.verification_status,
            state = 'verified',
            import_warnings_json = excluded.import_warnings_json
        """,
        (
            artifact_id,
            logical_type,
            research_phase,
            experiment_id,
            root_id,
            rel_path,
            p.suffix.lstrip(".") or "bin",
            st.st_size,
            mtime_iso,
            digest,
            verification_status,
            json.dumps(warnings or []),
        ),
    )
    return True


def run_migration(
    db: DatabaseManager = db_manager,
    cfg: LabSettings = settings,
    force_refresh: bool = False,
) -> Dict[str, Any]:
    """
    Idempotently migrate all protected research data, experiments, review tables,
    historical Phase A-D records, and default English workspace content.
    """
    warnings: List[str] = []
    stats: Dict[str, Any] = {}
    now_iso = datetime.now(timezone.utc).isoformat()

    # Read primary source files up front (read-only)
    dl_manifest, err = safe_read_json("casting_active", "data/manifests/download_manifest.json", cfg)
    if err:
        warnings.append(err)
    kaggle_meta, err = safe_read_json("casting_active", "outputs/audit002/kaggle_metadata_evidence.json", cfg)
    if err:
        warnings.append(err)
    split_verif, err = safe_read_json("casting_active", "data/splits/split_verification.json", cfg)
    if err:
        warnings.append(err)
    exp001_metrics, err = safe_read_json("casting_active", "experiments/001_patchcore_baseline/metrics.json", cfg)
    if err:
        warnings.append(err)
    exp001_thresh, err = safe_read_json("casting_active", "experiments/001_patchcore_baseline/threshold.json", cfg)
    if err:
        warnings.append(err)
    exp001_cfg, err = safe_read_yaml("casting_active", "experiments/001_patchcore_baseline/config.yaml", cfg)
    if err:
        warnings.append(err)
    repro_a, err = safe_read_json("casting_active", "experiments/002_baseline_reproduction/reproduction_a/reproA_summary.json", cfg)
    if err:
        warnings.append(err)
    repro_b, err = safe_read_json("casting_active", "experiments/002_baseline_reproduction/reproduction_b/reproB_summary.json", cfg)
    if err:
        warnings.append(err)
    heatmap_cfg, err = safe_read_json("casting_active", "outputs/audit002/heatmap_scale_config.json", cfg)
    if err:
        warnings.append(err)
    near_dup_sum, err = safe_read_json("casting_active", "outputs/audit002/near_duplicate_summary.json", cfg)
    if err:
        warnings.append(err)
    exp003_cfg, err = safe_read_yaml("casting_active", "experiments/004_illumination_shift_stress_test/config.yaml", cfg)
    if err:
        warnings.append(err)
    exp003_prov, err = safe_read_json("casting_active", "experiments/004_illumination_shift_stress_test/checkpoint_provenance.json", cfg)
    if err:
        warnings.append(err)
    rev_summary, err = safe_read_json("casting_active", "independent_review/evidence/register_summary.json", cfg)
    if err:
        warnings.append(err)
    rev_baseline, err = safe_read_json("casting_active", "independent_review/evidence/baseline_independent_metrics.json", cfg)
    if err:
        warnings.append(err)

    manifest_rows, err = safe_read_csv(
        "casting_active",
        "data/manifests/dataset_manifest.csv",
        ["image_id", "original_filename", "relative_path", "dataset_collection", "ground_truth_class"],
        cfg,
    )
    if err:
        warnings.append(err)
    train_rows, err = safe_read_csv("casting_active", "data/splits/train.csv", ["image_id", "split"], cfg)
    if err:
        warnings.append(err)
    val_rows, err = safe_read_csv("casting_active", "data/splits/validation.csv", ["image_id", "split"], cfg)
    if err:
        warnings.append(err)
    test_rows, err = safe_read_csv("casting_active", "data/splits/test.csv", ["image_id", "split"], cfg)
    if err:
        warnings.append(err)
    photo_rows, err = safe_read_csv("casting_active", "experiments/003_photometric_bias_analysis/photometric_features.csv", ["image_id"], cfg)
    if err:
        warnings.append(err)
    pred001_rows, err = safe_read_csv("casting_active", "experiments/001_patchcore_baseline/predictions.csv", ["image_id", "anomaly_score", "predicted_label"], cfg)
    if err:
        warnings.append(err)
    val_score_rows, err = safe_read_csv("casting_active", "experiments/001_patchcore_baseline/validation_scores.csv", ["image_id", "anomaly_score"], cfg)
    if err:
        warnings.append(err)
    vuln_rows, err = safe_read_csv("casting_active", "independent_review/tables/individual_vulnerability.csv", ["image_id"], cfg)
    if err:
        warnings.append(err)
    sim_rows, err = safe_read_csv("casting_active", "outputs/audit002/near_duplicate_review.csv", ["pair_id", "image_id_1", "image_id_2"], cfg)
    if err:
        warnings.append(err)
    cond_rows, err = safe_read_csv("casting_active", "experiments/004_illumination_shift_stress_test/condition_metrics.csv", ["condition_id", "auroc", "fpr"], cfg)
    if err:
        warnings.append(err)
    recomp_cond_rows, err = safe_read_csv("casting_active", "independent_review/tables/recomputed_condition_metrics.csv", ["condition_id", "auroc"], cfg)
    if err:
        warnings.append(err)
    per_img_003_rows, err = safe_read_csv("casting_active", "experiments/004_illumination_shift_stress_test/per_image_predictions.csv", ["condition_id", "image_id", "shifted_score"], cfg)
    if err:
        warnings.append(err)
    findings_rows, err = safe_read_csv("casting_active", "independent_review/reports/FINDINGS_REGISTER.csv", ["finding_id", "title", "severity"], cfg)
    if err:
        warnings.append(err)
    claims_rows, err = safe_read_csv("casting_active", "independent_review/reports/CLAIM_VERIFICATION_MATRIX.csv", ["claim_id", "original_claim", "verification_status"], cfg)
    if err:
        warnings.append(err)

    primary_rows = [r for r in manifest_rows if r["dataset_collection"] == "casting_512x512"]
    excluded_rows = [r for r in manifest_rows if r["dataset_collection"] == "casting_data"]
    if not all((primary_rows, train_rows, val_rows, test_rows, pred001_rows, cond_rows, per_img_003_rows, findings_rows, claims_rows, exp001_metrics)):
        raise ValueError("Required research sources are missing or invalid; existing imported data was preserved. " + "; ".join(warnings))
    validate_import(primary_rows,train_rows,val_rows,test_rows,pred001_rows,val_score_rows,cond_rows,per_img_003_rows)

    with db.write() as conn:
        # Check whether full data tables already migrated unless force_refresh
        existing_img_count = conn.execute("SELECT COUNT(*) FROM dataset_images").fetchone()[0]
        if existing_img_count == len(primary_rows) and not force_refresh:
            stats["already_migrated"] = True
            return {"status": "skipped_already_migrated", "stats": stats, "warnings": warnings}

        # 0. Integration identities
        identities = [
            ("researcher", "Researcher", "human_owner", "Undergraduate thesis author with exclusive decision-approval authority", 1, 1),
            ("antigravity", "Antigravity", "agent", "Primary AI coding and research agent integrated via Lab Bridge", 0, 1),
            ("codex", "Codex", "agent", "Independent scientific reviewer and development agent integrated via Lab Bridge", 0, 1),
            ("system", "Lab Importer / System", "system", "Local telemetry, file watcher, and historical migration service", 0, 0),
        ]
        for cid, dname, role, desc, cap_app, cap_ed in identities:
            conn.execute(
                """
                INSERT OR REPLACE INTO integration_identities
                (contributor_id, display_name, role, description, can_approve_decisions, can_edit_workspace, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (cid, dname, role, desc, cap_app, cap_ed, now_iso),
            )

        # 1. Dataset Collections
        license_name = (kaggle_meta or {}).get("license_name", "Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0)")
        conn.execute(
            """
            INSERT OR REPLACE INTO dataset_collections
            (id, name, included_in_protocol, image_count, normal_count, defective_count, dimensions, image_format, license_name, source_url, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "casting_512x512",
                "casting_512x512 (Primary Unaugmented Collection)",
                1,
                len(primary_rows),
                sum(r["ground_truth_class"] == "normal" for r in primary_rows),
                sum(r["ground_truth_class"] == "defective" for r in primary_rows),
                "512x512 (3 identical R=G=B channels)",
                "JPEG",
                license_name,
                (dl_manifest or {}).get("kaggle_url", ""),
                "Selected exclusively for normal-only split (350 train / 80 val / 870 test). Zero internal exact duplicates; 15 strong repeated-capture candidates cross train-test; no physical serial IDs or pixel masks.",
            ),
        )
        conn.execute(
            """
            INSERT OR REPLACE INTO dataset_collections
            (id, name, included_in_protocol, image_count, normal_count, defective_count, dimensions, image_format, license_name, source_url, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "casting_data",
                "casting_data (Excluded Augmented Collection)",
                0,
                len(excluded_rows),
                sum(r["ground_truth_class"] == "normal" for r in excluded_rows),
                sum(r["ground_truth_class"] == "defective" for r in excluded_rows),
                "300x300",
                "JPEG",
                license_name,
                (dl_manifest or {}).get("kaggle_url", ""),
                "Excluded from main protocol: contains 64 exact duplicate groups across predefined train/test folders.",
            ),
        )

        # 2. Dataset Images (casting_512x512 = 1,300 images)
        split_map = {r["image_id"]: r["split"] for r in (train_rows + val_rows + test_rows)}
        photo_map = {r["image_id"]: r for r in photo_rows}
        pred001_map = {r["image_id"]: r for r in pred001_rows}
        vuln_map = {r["image_id"]: r for r in vuln_rows}

        conn.execute("DELETE FROM dataset_images")
        inserted_imgs = 0
        for r in manifest_rows:
            if r.get("dataset_collection") != "casting_512x512":
                continue
            iid = r["image_id"]
            ph = photo_map.get(iid, {})
            pr = pred001_map.get(iid, {})
            vu = vuln_map.get(iid, {})
            gt = r["ground_truth_class"]
            num_lbl = 0 if gt == "normal" else 1
            pred_lbl = to_int(pr.get("predicted_label"))
            outcome = None
            if pred_lbl is not None:
                if num_lbl == 0 and pred_lbl == 0:
                    outcome = "TN"
                elif num_lbl == 0 and pred_lbl == 1:
                    outcome = "FP"
                elif num_lbl == 1 and pred_lbl == 0:
                    outcome = "FN"
                elif num_lbl == 1 and pred_lbl == 1:
                    outcome = "TP"

            conn.execute(
                """
                INSERT INTO dataset_images (
                    image_id, original_filename, relative_path, dataset_collection,
                    ground_truth_class, numeric_label, split, width, height, num_channels,
                    image_format, file_size_bytes, sha256, decoded_pixel_hash, perceptual_hash,
                    mean_intensity, std_intensity, min_intensity, max_intensity,
                    fg_mean_intensity, fg_area_prop, dark_pixel_prop_lt50, bright_pixel_prop_gt200,
                    histogram_entropy, exp001_score, exp001_predicted_label, exp001_outcome,
                    rejection_count_11, rejection_count_all_15, max_abs_delta
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    iid,
                    r["original_filename"],
                    r["relative_path"],
                    "casting_512x512",
                    gt,
                    num_lbl,
                    split_map.get(iid, "unknown"),
                    to_int(r.get("image_width")) or 512,
                    to_int(r.get("image_height")) or 512,
                    to_int(r.get("num_channels")) or 3,
                    r.get("image_format", "JPEG"),
                    to_int(r.get("file_size_bytes")) or 0,
                    r.get("sha256", ""),
                    r.get("decoded_pixel_hash", ""),
                    r.get("perceptual_hash", ""),
                    to_float(ph.get("mean_intensity")) or to_float(r.get("mean_pixel_intensity")),
                    to_float(ph.get("std_intensity")) or to_float(r.get("std_pixel_intensity")),
                    to_float(ph.get("min_intensity")) or to_float(r.get("min_pixel_intensity")),
                    to_float(ph.get("max_intensity")) or to_float(r.get("max_pixel_intensity")),
                    to_float(ph.get("fg_mean_intensity")),
                    to_float(ph.get("fg_area_prop")),
                    to_float(ph.get("dark_pixel_prop_lt50")),
                    to_float(ph.get("bright_pixel_prop_gt200")),
                    to_float(ph.get("histogram_entropy")),
                    to_float(pr.get("anomaly_score")),
                    pred_lbl,
                    outcome,
                    to_float(vu.get("rejection_count_11_nonsaturated_conditions")),
                    to_float(vu.get("rejection_count_all_15")),
                    to_float(vu.get("max_abs_delta")),
                ),
            )
            db.upsert_search_entry(
                conn,
                "dataset_image",
                iid,
                r["original_filename"],
                f"{split_map.get(iid, 'unknown')} | {gt} | {outcome or 'unscored'}",
                f"{iid} {r['relative_path']}",
            )
            inserted_imgs += 1
        stats["dataset_images_imported"] = inserted_imgs

        # 3. Similarity pairs (772)
        conn.execute("DELETE FROM dataset_similarity_pairs")
        for r in sim_rows:
            conn.execute(
                """
                INSERT INTO dataset_similarity_pairs (
                    pair_id, image_id_1, split_1, class_1, image_id_2, split_2, class_2,
                    phash_hamming_dist, is_cross_split, is_train_test, is_cross_label,
                    pixel_mae_256, ssim_unaligned, best_rot_ssim, best_rot_deg, backbone_cosine_sim, classification
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    r["pair_id"],
                    r["image_id_1"],
                    r["split_1"],
                    r["class_1"],
                    r["image_id_2"],
                    r["split_2"],
                    r["class_2"],
                    to_int(r.get("phash_hamming_dist")) or 0,
                    to_bool_int(r.get("is_cross_split")),
                    to_bool_int(r.get("is_train_test")),
                    to_bool_int(r.get("is_cross_label")),
                    to_float(r.get("pixel_mae_256")),
                    to_float(r.get("ssim_unaligned")),
                    to_float(r.get("best_rot_ssim")),
                    to_int(r.get("best_rot_deg")),
                    to_float(r.get("backbone_cosine_sim")),
                    r["classification"],
                ),
            )
        stats["similarity_pairs_imported"] = len(sim_rows)

        # 4. EXP001 Validation scores
        conn.execute("DELETE FROM exp001_validation_scores")
        for r in val_score_rows:
            conn.execute(
                """
                INSERT INTO exp001_validation_scores (image_id, original_filename, ground_truth_class, anomaly_score, inference_time_ms)
                VALUES (?, ?, ?, ?, ?)
                """,
                (r["image_id"], r["original_filename"], r["ground_truth_class"], float(r["anomaly_score"]), to_float(r.get("inference_time_ms"))),
            )

        # 5. EXP003 Unique Conditions (15 unique, deduplicating the 3 reference_1.00 plotting rows)
        recomp_map = {r["condition_id"]: r for r in recomp_cond_rows}
        conn.execute("DELETE FROM exp003_conditions")
        seen_conds = set()
        for r in cond_rows:
            cid = r["condition_id"]
            if cid in seen_conds:
                continue
            seen_conds.add(cid)
            is_ref = 1 if cid == "reference_1.00" else 0
            rec = recomp_map.get(cid, {})
            notes = ""
            if cid == "reference_1.00":
                notes = "Identical unperturbed baseline; plotted across all 3 families (17 chart rows = 15 unique conditions)."
            elif cid == "contrast_0.70":
                notes = "Reviewer note (F27): table AUROC 0.99832 vs 6-dp CSV recomputed 0.998309571 due to single cross-class score tie from rounding."
            conn.execute(
                """
                INSERT INTO exp003_conditions (
                    condition_id, family, param, is_reference, flip_rate_vs_ref, auroc, ap, accuracy,
                    balanced_accuracy, precision_val, recall_val, specificity, f1_val, fpr, fnr, tn, fp, fn, tp,
                    recomputed_auroc, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cid,
                    "reference" if is_ref else r["family_plot"],
                    float(r["param"]),
                    is_ref,
                    float(r["flip_rate_vs_ref"]),
                    float(r["auroc"]),
                    float(r["ap"]),
                    float(r["accuracy"]),
                    float(r["balanced_accuracy"]),
                    float(r["precision"]),
                    float(r["recall"]),
                    float(r["specificity"]),
                    float(r["f1"]),
                    float(r["fpr"]),
                    float(r["fnr"]),
                    int(r["tn"]),
                    int(r["fp"]),
                    int(r["fn"]),
                    int(r["tp"]),
                    to_float(rec.get("auroc")),
                    notes,
                ),
            )
        stats["exp003_unique_conditions"] = len(seen_conds)

        # 6. EXP003 per-image predictions (13,050 rows)
        conn.execute("DELETE FROM exp003_per_image_predictions")
        conn.executemany(
            """
            INSERT INTO exp003_per_image_predictions (
                condition_id, image_id, family, param, numeric_label, original_score, shifted_score,
                signed_score_change, abs_score_change, rel_score_change, fixed_threshold,
                original_pred, shifted_pred, prediction_flipped, sh_mean_01, sh_std_01,
                clip_low, clip_high, ssim_vs_orig
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    r["condition_id"],
                    r["image_id"],
                    r["family"],
                    float(r["param"]),
                    int(r["numeric_label"]),
                    float(r["original_score"]),
                    float(r["shifted_score"]),
                    float(r["signed_score_change"]),
                    float(r["abs_score_change"]),
                    float(r["rel_score_change"]),
                    float(r["fixed_threshold"]),
                    int(r["original_pred"]),
                    int(r["shifted_pred"]),
                    to_bool_int(r["prediction_flipped"]),
                    to_float(r.get("sh_mean_01")),
                    to_float(r.get("sh_std_01")),
                    to_float(r.get("clip_low")),
                    to_float(r.get("clip_high")),
                    to_float(r.get("ssim_vs_orig")),
                )
                for r in per_img_003_rows
            ],
        )
        stats["exp003_per_image_rows"] = len(per_img_003_rows)

        # 7. Bundle CSV statistics for EXP002, EXP003, and Independent Review
        conn.execute("DELETE FROM exp002_statistics_bundle")
        for tbl_name, rel in [
            ("class_statistics", "experiments/003_photometric_bias_analysis/class_statistics.csv"),
            ("statistical_tests", "experiments/003_photometric_bias_analysis/statistical_tests.csv"),
            ("diagnostic_baseline_metrics", "experiments/003_photometric_bias_analysis/diagnostic_baseline_metrics.csv"),
            ("correlation_results", "experiments/003_photometric_bias_analysis/correlation_results.csv"),
            ("outcome_group_photometrics", "experiments/003_photometric_bias_analysis/outcome_group_photometrics.csv"),
        ]:
            rows, e = safe_read_csv("casting_active", rel, None, cfg)
            if e:
                warnings.append(e)
            for row in rows:
                conn.execute(
                    "INSERT INTO exp002_statistics_bundle (table_name, row_json) VALUES (?, ?)",
                    (tbl_name, json.dumps(row)),
                )

        conn.execute("DELETE FROM exp003_statistics_bundle")
        for tbl_name, rel in [
            ("image_quality_statistics", "experiments/004_illumination_shift_stress_test/image_quality_statistics.csv"),
            ("paired_score_changes", "experiments/004_illumination_shift_stress_test/paired_score_changes.csv"),
            ("prediction_transitions", "experiments/004_illumination_shift_stress_test/prediction_transitions.csv"),
            ("statistical_results", "experiments/004_illumination_shift_stress_test/statistical_results.csv"),
            ("confidence_intervals", "experiments/004_illumination_shift_stress_test/confidence_intervals.csv"),
            ("recomputed_condition_metrics", "independent_review/tables/recomputed_condition_metrics.csv"),
            ("paired_bootstrap_review", "independent_review/tables/paired_bootstrap_review.csv"),
            ("all_metric_differences_review", "independent_review/tables/all_metric_differences_review.csv"),
            ("bootstrap_point_estimate_discrepancies", "independent_review/tables/bootstrap_point_estimate_discrepancies.csv"),
            ("hypothetical_prevalence", "independent_review/tables/hypothetical_prevalence.csv"),
            ("candidate_graph_summary", "independent_review/tables/candidate_graph_summary.csv"),
            ("leakage_sensitivity", "independent_review/tables/leakage_sensitivity_existing_predictions.csv"),
        ]:
            rows, e = safe_read_csv("casting_active", rel, None, cfg)
            if e:
                warnings.append(e)
            for row in rows:
                conn.execute(
                    "INSERT INTO exp003_statistics_bundle (table_name, row_json) VALUES (?, ?)",
                    (tbl_name, json.dumps(row)),
                )

        # 8. Raw anomaly map refs (8 NPZ stored maps)
        conn.execute("DELETE FROM raw_anomaly_map_refs")
        panel_rows, _ = safe_read_csv("casting_active", "experiments/004_illumination_shift_stress_test/visual_panels/visual_panel_manifest.csv", None, cfg)
        diag_rows, _ = safe_read_csv("casting_active", "independent_review/tables/stored_map_diagnostics.csv", None, cfg)
        diag_by_name = {Path(d["file"].replace("\\", "/")).name: d for d in diag_rows}
        for p_row in panel_rows:
            tag = p_row["tag"]
            iid = p_row["image_id"]
            cid = p_row["condition"]
            npz_name = f"{tag}_{iid}_{cid}.npz"
            npz_rel = f"experiments/004_illumination_shift_stress_test/raw_anomaly_maps/{npz_name}"
            panel_rel = f"experiments/004_illumination_shift_stress_test/visual_panels/{p_row['panel_file']}"
            d = diag_by_name.get(npz_name, {})
            conn.execute(
                """
                INSERT INTO raw_anomaly_map_refs (
                    id, tag, image_id, condition_id, npz_relative_path, panel_relative_path,
                    orig_score, shifted_score, raw_patch_orig_max, raw_patch_shifted_max,
                    smoothed_orig_max, smoothed_shifted_max, patch_rank_spearman, top1_patch_changed
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    f"map_{tag}_{iid}_{cid}",
                    tag,
                    iid,
                    cid,
                    npz_rel,
                    panel_rel,
                    to_float(p_row.get("orig_score")),
                    to_float(p_row.get("shifted_score")),
                    to_float(d.get("raw_patch_orig_max")),
                    to_float(d.get("raw_patch_shifted_max")),
                    to_float(d.get("smoothed_orig_max")),
                    to_float(d.get("smoothed_shifted_max")),
                    to_float(d.get("patch_rank_spearman")),
                    to_bool_int(d.get("top1_patch_changed")) if d else None,
                ),
            )

        # 9. Independent Review Findings, Claims, Insights, Q&As
        for r in findings_rows:
            fid = r["finding_id"]
            conn.execute(
                """
                INSERT INTO review_findings (
                    finding_id, title, severity, issue_status, evidence, source_path, source_line,
                    source_statement, reproduction_procedure, affected_experiments, scientific_consequences,
                    confidence, recommended_corrective_action, necessary_before_professor_meeting,
                    necessary_before_final_thesis, resolution_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'open')
                ON CONFLICT(finding_id) DO NOTHING
                """,
                (
                    fid,
                    r["title"],
                    r["severity"],
                    r["issue_status"],
                    r["evidence"],
                    r["source_path"],
                    r.get("source_line", ""),
                    r.get("source_statement", ""),
                    r.get("reproduction_procedure", ""),
                    r.get("affected_experiments", ""),
                    r.get("scientific_consequences", ""),
                    r.get("confidence", ""),
                    r.get("recommended_corrective_action", ""),
                    r.get("necessary_before_professor_meeting", ""),
                    r.get("necessary_before_final_thesis", ""),
                ),
            )
            db.upsert_search_entry(
                conn, "finding", fid, f"{fid}: {r['title']}", f"{r['severity']} | {r['issue_status']}", f"{r['evidence']} {r['recommended_corrective_action']}"
            )
        stats["findings_imported"] = len(findings_rows)

        for r in claims_rows:
            cid = r["claim_id"]
            conn.execute(
                """
                INSERT INTO review_claims (
                    claim_id, original_claim, claim_origin, source_path, source_line,
                    evidence, evidence_files, verification_status, confidence, implications,
                    missing_evidence, severity, suggested_corrected_wording, human_acceptance_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_review')
                ON CONFLICT(claim_id) DO NOTHING
                """,
                (
                    cid,
                    r["original_claim"],
                    r.get("claim_origin", ""),
                    r.get("source_path", ""),
                    r.get("source_line", ""),
                    r.get("evidence", ""),
                    r.get("evidence_files", ""),
                    r["verification_status"],
                    r.get("confidence", ""),
                    r.get("implications", ""),
                    r.get("missing_evidence", ""),
                    r.get("severity", ""),
                    r.get("suggested_corrected_wording", ""),
                ),
            )
            db.upsert_search_entry(
                conn, "claim", cid, f"{cid}: {r['original_claim'][:120]}", f"{r['verification_status']} | {r.get('severity', '')}", f"{r.get('evidence', '')} {r.get('suggested_corrected_wording', '')}"
            )
        stats["claims_imported"] = len(claims_rows)

        conn.execute("DELETE FROM review_insights")
        for ins in get_review_insights():
            conn.execute(
                """
                INSERT INTO review_insights (
                    insight_id, title, observation, supporting_analysis, interpretation,
                    alternative_explanations, confidence, limitations, relevance_to_thesis, evidence_refs_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ins["insight_id"],
                    ins["title"],
                    ins["observation"],
                    ins["supporting_analysis"],
                    ins["interpretation"],
                    ins["alternative_explanations"],
                    ins["confidence"],
                    ins["limitations"],
                    ins["relevance_to_thesis"],
                    json.dumps(ins["evidence_refs_json"]),
                ),
            )

        conn.execute("DELETE FROM review_qa")
        for qa in get_review_qa():
            conn.execute(
                "INSERT INTO review_qa (qa_id, question, answer, category) VALUES (?, ?, ?, ?)",
                (qa["qa_id"], qa["question"], qa["answer"], qa["category"]),
            )

        # 10. Canonical Experiments + Historical Phase Benchmarks
        conn.execute("DELETE FROM experiments")
        experiments_data = [
            {
                "experiment_id": "EXP001",
                "canonical_code": "EXP001",
                "physical_dir": "experiments/001_patchcore_baseline",
                "research_phase": "Phase E",
                "title": "Simplified PatchCore Baseline on casting_512x512",
                "description": "Normal-only memory bank (350 train normal -> 5,000 anchors, 1,536-d, 1.395% effective ratio), validation P95 threshold tau=2.36771 (80 val normal), tested on 870 images (89 normal, 781 defective).",
                "objective": "Establish baseline anomaly ranking and threshold-calibrated performance on unperturbed casting_512x512 images.",
                "research_question": "What baseline image-level discrimination and operational metrics does Simplified PatchCore achieve on unperturbed casting impellers?",
                "hypotheses": ["Normal-only memory bank can separate casting defects from normal impellers without defective training labels."],
                "executed_at": "2026-11-30T14:05:00Z",
                "agent_attribution": "historical_reconstructed",
                "config": exp001_cfg or {},
                "dataset_split_ref": "casting_512x512 (350 train / 80 val / 870 test)",
                "model_ref": "experiments/001_patchcore_baseline/checkpoints/patchcore_model.pt",
                "evaluation_protocol": "Frozen WideResNet50-2 (IMAGENET1K_V1), 256x256 PIL bilinear, exact 1-NN L2, max patch score, Val P95 threshold.",
                "metrics_summary": {**(exp001_metrics or {}), "independent_recomputed": rev_baseline or {}, "threshold": exp001_thresh or {}},
                "interpretation": "High baseline separation (AUROC 0.997338, AP 0.999701, TN=79, FP=10, FN=6, TP=775). 10/89 FP gives wide Wilson 95% CI [6.22%, 19.46%].",
                "verification_status": "Verified numerically by Independent Review; model classified as Simplified PatchCore.",
                "lifecycle_state": "reviewed",
                "is_historical": 0,
                "is_authorized": 1,
                "limitations": ["No physical component IDs", "n=80 validation quantile uncertainty", "89.77% defective test prevalence", "No ground-truth pixel masks"],
                "related_findings": ["F02", "F08", "F09", "F15", "F22", "F25", "F26", "F35"],
                "related_decisions": ["DEC_HIST_01", "DEC_HIST_02", "DEC_HIST_03"],
            },
            {
                "experiment_id": "AUDIT002",
                "canonical_code": "AUDIT002",
                "physical_dir": "outputs/audit002 & experiments/002_baseline_reproduction",
                "research_phase": "Phase E",
                "title": "Technical Verification, Near-Duplicate Audit & Reproducibility",
                "description": "SHA-256 baseline locking, Reproduction A & B (bitwise memory bank match), 844,350-pair similarity scan (772 pHash<=4, 15 strong train-test normal candidates), frozen heatmap scale [1.17, 3.79], Kaggle CC BY-NC-ND 4.0 check.",
                "objective": "Verify EXP001 numerical/checkpoint reproducibility and audit data leakage and visualization scale.",
                "research_question": "Is EXP001 locally reproducible, free of exact duplicates, and free of per-image heatmap normalization artifacts?",
                "hypotheses": ["Local memory bank construction is deterministic under seed=42."],
                "executed_at": "2026-11-30T15:00:00Z",
                "agent_attribution": "historical_reconstructed",
                "config": {"heatmap_scale": heatmap_cfg or {}, "near_duplicate_summary": near_dup_sum or {}},
                "dataset_split_ref": "casting_512x512 (1,300 images / 844,350 pairs)",
                "model_ref": "experiments/002_baseline_reproduction/reproduction_b/checkpoints/patchcore_repro_b.pt",
                "evaluation_protocol": "SHA-256 manifest verification, fresh fit bitwise comparison, multi-metric pHash/SSIM/cosine scan.",
                "metrics_summary": {"reproduction_a": repro_a or {}, "reproduction_b": repro_b or {}, "near_duplicates": near_dup_sum or {}},
                "interpretation": "Confirmed bitwise memory bank identity (max_abs_diff=0.0) and 0 exact duplicates, while uncovering 15 strong train-test repeated-capture candidates.",
                "verification_status": "Reviewed with moderate caveats on provenance guard & pHash recall.",
                "lifecycle_state": "reviewed",
                "is_historical": 0,
                "is_authorized": 1,
                "limitations": ["Provenance check verified metadata rather than full tensor digest on load", "15 strong candidates remain unresolved without serial IDs"],
                "related_findings": ["F03", "F04", "F09", "F10", "F33", "F36", "F37", "F39"],
                "related_decisions": ["DEC_HIST_03"],
            },
            {
                "experiment_id": "EXP002",
                "canonical_code": "EXP002",
                "physical_dir": "experiments/003_photometric_bias_analysis",
                "research_phase": "Phase E",
                "title": "Photometric Characteristics & Confounder Investigation",
                "description": "Exploratory analysis of 26 global & high-intensity subset (I>=116) features across 1,300 images, 4 photometric baselines, and Simpson's pattern correlations with EXP001 scores.",
                "objective": "Determine whether normal and defective casting images differ systematically in brightness/contrast and how those statistics relate to PatchCore scores.",
                "research_question": "Are class photometric differences present in casting_512x512, and do they alone explain PatchCore's discrimination?",
                "hypotheses": ["Simple global brightness does not replicate PatchCore's detection performance."],
                "executed_at": "2026-11-30T16:15:00Z",
                "agent_attribution": "historical_reconstructed",
                "config": {"fg_threshold_train_otsu_median": 116.0},
                "dataset_split_ref": "casting_512x512 (519 normal / 781 defective)",
                "model_ref": "4 photometric diagnostic baselines + EXP001 scores",
                "evaluation_protocol": "Exploratory diagnostic on inspected test set; Holm-corrected Welch/MWU class tests; uncorrected within-class correlations.",
                "metrics_summary": {"normal_mean": 148.9534, "defective_mean": 138.5565, "cohens_d": 1.1856, "darkness_diag_auroc": 0.81925, "darkness_diag_fnr": 0.86684},
                "interpretation": "Photometric class differences exist, and contrast correlates positively within both classes (r~0.42). However, gray>=116 captures 99.57% corner background pixels and acquisition cause is NOT established.",
                "verification_status": "Verified numerically; causal acquisition & foreground claims corrected by Independent Review.",
                "lifecycle_state": "reviewed",
                "is_historical": 0,
                "is_authorized": 1,
                "limitations": ["Exploratory test-set analysis", "Mask gray>=116 does not isolate physical object", "No batch/camera metadata"],
                "related_findings": ["F01", "F11", "F12", "F13", "F14", "F21"],
                "related_decisions": [],
            },
            {
                "experiment_id": "EXP003",
                "canonical_code": "EXP003",
                "physical_dir": "experiments/004_illumination_shift_stress_test",
                "research_phase": "Phase E",
                "title": "Controlled Synthetic Photometric Stress Testing",
                "description": "Paired evaluation of 870 frozen test images across 15 unique synthetic photometric conditions (13,050 inferences) using frozen EXP001 memory bank and fixed tau=2.367706. Note: directory prefix 004_ maps to EXP003, NOT EXP004.",
                "objective": "Quantify ranking (AUROC) and fixed-threshold (FPR/FNR) stability under controlled brightness, gamma, and contrast perturbations.",
                "research_question": "How do Simplified PatchCore scores, ranking, and fixed P95 decisions change across synthetic brightness, gamma, and contrast shifts?",
                "hypotheses": ["H1: Scores shift significantly", "H2: Fixed-threshold FPR rises", "H3: FNR degrades (NOT SUPPORTED)", "H4: Ranking survives darkening while collapsing at high brightening", "H5: Normal and defective shifts are asymmetric"],
                "executed_at": "2026-11-30T17:30:00Z",
                "agent_attribution": "historical_reconstructed",
                "config": exp003_cfg or {},
                "dataset_split_ref": "EXP001 870 historical test images x 15 unique conditions (13,050 inferences)",
                "model_ref": json.dumps(exp003_prov or {}),
                "evaluation_protocol": "Frozen model + tau=2.367706, PIL Bilinear pipeline, 2,000 paired stratified bootstrap, Holm-adjusted Wilcoxon & McNemar.",
                "metrics_summary": {"unique_conditions": 15, "total_inferences": 13050, "ref_auroc": 0.99734, "b060_auroc": 0.99623, "b060_fpr": 0.4382, "b140_auroc": 0.42535, "b140_fpr": 1.0},
                "interpretation": "Clearly demonstrates divergence between continuous score ranking (AUROC) and fixed validation P95 threshold stability (FPR explosion). Synthetic transforms do not prove physical lighting generalization or isolate clipping causation.",
                "verification_status": "Verified numerically across all 13,050 rows; bootstrap point_estimate label & causal claims flagged by review.",
                "lifecycle_state": "reviewed",
                "is_historical": 0,
                "is_authorized": 1,
                "limitations": ["Previously inspected historical test set (exploratory)", "Transform families not severity-matched", "Digital JPEG transforms != physical factory illumination", "Only 8 raw .npz maps saved"],
                "related_findings": ["F05", "F06", "F07", "F11", "F16", "F17", "F18", "F19", "F27", "F34", "F38", "F40"],
                "related_decisions": ["DEC_HIST_03"],
            },
            {
                "experiment_id": "REVIEW001",
                "canonical_code": "REVIEW001",
                "physical_dir": "independent_review",
                "research_phase": "Phase E",
                "title": "Independent Scientific Review & Verification",
                "description": "Independent audit of all 1,300 images, code, checkpoints, 13,050 EXP003 rows, candidate graphs, secondary insights, and primary literature.",
                "objective": "Separate verified experimental measurements from unsupported causal, theoretical, and literature claims.",
                "research_question": "What claims from EXP001-EXP003 hold up under independent verification and what corrections are required?",
                "hypotheses": [],
                "executed_at": "2026-12-01T00:17:00Z",
                "agent_attribution": "codex",
                "config": rev_summary or {},
                "dataset_split_ref": "All 1,300 raw images + EXP001-EXP003 artifacts",
                "model_ref": "Bounded 6-image fixture check + independent metric/graph recomputation",
                "evaluation_protocol": "SHA-256 verification before/after, AST transform extraction, independent metric/graph/bootstrap checks.",
                "metrics_summary": rev_summary or {},
                "interpretation": "Supported with limitations as an exploratory characterization study; NOT established for causal mechanisms or industrial deployment.",
                "verification_status": "Completed & Immutable Source Evidence",
                "lifecycle_state": "reviewed",
                "is_historical": 0,
                "is_authorized": 1,
                "limitations": ["Did not re-fit 350-image memory bank from scratch (checked stored bank equality & 6-image inference)"],
                "related_findings": [f["finding_id"] for f in findings_rows],
                "related_decisions": ["DEC_PENDING_01", "DEC_PENDING_02", "DEC_PENDING_03"],
            },
            {
                "experiment_id": "EXP004",
                "canonical_code": "EXP004",
                "physical_dir": "(Unauthorized — None)",
                "research_phase": "Phase E (Future)",
                "title": "EXP004 — Proposed Photometric Stabilization / Mitigation (NOT AUTHORIZED)",
                "description": "Deferred mitigation stage awaiting supervisor consultation, non-leaky validation/confirmatory split design, and explicit human approval.",
                "objective": "Only if formally authorized: evaluate photometric stabilization without tuning parameters on the inspected 870-image test set.",
                "research_question": "Pending human & supervisor definition (DEC_PENDING_03).",
                "hypotheses": [],
                "executed_at": None,
                "agent_attribution": "none",
                "config": {},
                "dataset_split_ref": "Pending non-leaky validation/confirmatory protocol",
                "model_ref": "None",
                "evaluation_protocol": "Unauthorized",
                "metrics_summary": {},
                "interpretation": "EXP004 has NOT been authorized and MUST NOT be executed automatically.",
                "verification_status": "Not Authorized",
                "lifecycle_state": "proposed",
                "is_historical": 0,
                "is_authorized": 0,
                "limitations": ["Requires explicit researcher & supervisor authorization"],
                "related_findings": ["F11", "F38"],
                "related_decisions": ["DEC_PENDING_03"],
            },
        ]

        for exp in experiments_data:
            date_sources = {
                "EXP001": "experiments/001_patchcore_baseline/experiment_log.md",
                "AUDIT002": "docs/EXPERIMENT_LOG_02.md",
                "EXP002": "docs/EXPERIMENT_LOG_02.md",
                "EXP003": "experiments/004_illumination_shift_stress_test/experiment_log.md",
            }
            exp["executed_at"] = None
            if exp["experiment_id"] in date_sources:
                source_path = date_sources[exp["experiment_id"]]
                text, _, error = safe_read_text("casting_active", source_path, cfg=cfg)
                exact = re.search(r"\*\*Date \(UTC\):\*\*\s*([^\r\n]+)", text or "")
                day_only = re.search(r"\*\*Tanggal:\*\*\s*(\d{1,2}) November (\d{4})", text or "")
                if exact:
                    stamp = datetime.fromisoformat(exact.group(1).strip())
                    if stamp.tzinfo is None:
                        stamp = stamp.replace(tzinfo=timezone.utc)
                    exp["executed_at"] = stamp.isoformat()
                elif day_only:
                    exp["executed_at"] = f"{day_only.group(2)}-11-{int(day_only.group(1)):02d}"
                exp["config"]["lab_execution_date_source"] = source_path
            conn.execute(
                """
                INSERT INTO experiments (
                    experiment_id, canonical_code, physical_dir, research_phase, title, description,
                    objective, research_question, hypotheses_json, executed_at, agent_attribution,
                    config_json, dataset_split_ref, model_ref, evaluation_protocol, metrics_summary_json,
                    interpretation, verification_status, lifecycle_state, is_historical, is_authorized,
                    limitations_json, related_finding_ids_json, related_decision_ids_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    exp["experiment_id"],
                    exp["canonical_code"],
                    exp["physical_dir"],
                    exp["research_phase"],
                    exp["title"],
                    exp["description"],
                    exp["objective"],
                    exp["research_question"],
                    json.dumps(exp["hypotheses"]),
                    exp["executed_at"],
                    exp["agent_attribution"],
                    json.dumps(exp["config"]),
                    exp["dataset_split_ref"],
                    exp["model_ref"],
                    exp["evaluation_protocol"],
                    json.dumps(exp["metrics_summary"]),
                    exp["interpretation"],
                    exp["verification_status"],
                    exp["lifecycle_state"],
                    exp["is_historical"],
                    exp["is_authorized"],
                    json.dumps(exp["limitations"]),
                    json.dumps(exp["related_findings"]),
                    json.dumps(exp["related_decisions"]),
                ),
            )
            db.upsert_search_entry(
                conn,
                "experiment",
                exp["experiment_id"],
                f"{exp['experiment_id']}: {exp['title']}",
                f"{exp['research_phase']} | {exp['lifecycle_state']}",
                f"{exp['description']} {exp['interpretation']}",
            )

        # 11. Historical Phase A, B, D Benchmarks (read directly from CSVs)
        conn.execute("DELETE FROM historical_phase_benchmarks")
        ae_rows, _ = safe_read_csv("mimii_dl_repo", "experiment_results/reports/autoencoder_domain_shift_summary.csv", None, cfg)
        m1_m4_rows, _ = safe_read_csv("ai_research_classical", "classical_baselines/results/controlled_comparison/m1_m4_summary.csv", None, cfg)
        g6_rows, _ = safe_read_csv("ai_research_classical", "phase_g11_remediation/complete_g6_statistical_analysis.csv", None, cfg)
        mvtec_rows, _ = safe_read_csv("mvtec_docs", "results/VERIFIED_RESULTS_TABLE.csv", None, cfg)

        for idx, r in enumerate(ae_rows):
            conn.execute(
                "INSERT INTO historical_phase_benchmarks VALUES (?, ?, ?, ?, ?, ?, ?)",
                (f"hist_a_ae_{idx}", "Phase A", f"MIMII DUE Dense AE ({r.get('machine_type', idx)})", "MIMII DUE dev_data", json.dumps(r), r"F:\Skripsi\dcase2021_task2_baseline_ae\experiment_results\reports\autoencoder_domain_shift_summary.csv", "Historical Phase A baseline record"),
            )
        for idx, r in enumerate(m1_m4_rows):
            conn.execute(
                "INSERT INTO historical_phase_benchmarks VALUES (?, ?, ?, ?, ?, ?, ?)",
                (f"hist_b_m1m4_{idx}", "Phase B", f"Classical Mahalanobis Controlled ({r.get('config', idx)})", "MIMII DUE dev_data", json.dumps(r), r"C:\Users\GabrielBatavia\Documents\AI_Research\classical_baselines\results\controlled_comparison\m1_m4_summary.csv", "Confounder-controlled 2x2 factorial M1-M4"),
            )
        for idx, r in enumerate(g6_rows[:20]):
            conn.execute(
                "INSERT INTO historical_phase_benchmarks VALUES (?, ?, ?, ?, ?, ?, ?)",
                (f"hist_b_g11_{idx}", "Phase B (G11)", f"G11 Bootstrap Comparison ({r.get('comparison', idx)})", "MIMII DUE dev_data", json.dumps(r), r"C:\Users\GabrielBatavia\Documents\AI_Research\phase_g11_remediation\complete_g6_statistical_analysis.csv", "Phase G11 B=20,000 paired bootstrap reconciliation"),
            )
        for idx, r in enumerate(mvtec_rows):
            conn.execute(
                "INSERT INTO historical_phase_benchmarks VALUES (?, ?, ?, ?, ?, ?, ?)",
                (f"hist_d_mvtec_{idx}", "Phase D", f"MVTec AD 2 sheet_metal ({r.get('variant', r.get('resolution', idx))})", "MVTec AD 2 sheet_metal", json.dumps(r), r"F:\SkripsiIndo\docs\results\VERIFIED_RESULTS_TABLE.csv", "Exploratory Phase D pilot result (pre-casting pivot)"),
            )

        # 12. Research Journey, Theory, Methodology, Literature
        conn.execute("DELETE FROM research_journeys")
        for st in get_research_journey_stages():
            conn.execute(
                """
                INSERT INTO research_journeys (
                    id, sequence_order, phase_code, title, period_label, is_historical_reconstructed,
                    objective, scientific_question, work_performed, methods_investigated_json,
                    key_results_json, problems_encountered_json, decisions_made_json, decision_reasons,
                    supporting_evidence_json, related_documents_json, related_experiments_json,
                    remaining_limitations_json, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    st["id"],
                    st["sequence_order"],
                    st["phase_code"],
                    st["title"],
                    st["period_label"],
                    st["is_historical_reconstructed"],
                    st["objective"],
                    st["scientific_question"],
                    st["work_performed"],
                    json.dumps(st["methods_investigated"]),
                    json.dumps(st["key_results"]),
                    json.dumps(st["problems_encountered"]),
                    json.dumps(st["decisions_made"]),
                    st["decision_reasons"],
                    json.dumps(st["supporting_evidence"]),
                    json.dumps(st["related_documents"]),
                    json.dumps(st["related_experiments"]),
                    json.dumps(st["remaining_limitations"]),
                    st["status"],
                ),
            )

        for tc in get_theory_concepts() + supplemental_concepts():
            conn.execute(
                """
                INSERT OR IGNORE INTO theory_concepts (
                    id, slug, title, category, sort_order, level1_conceptual, level2_mathematical,
                    level3_implementation, equations_json, code_references_json, limitations_note,
                    updated_by, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'system', ?)
                """,
                (
                    tc["id"],
                    tc["slug"],
                    tc["title"],
                    tc["category"],
                    tc["sort_order"],
                    tc["level1_conceptual"],
                    tc["level2_mathematical"],
                    tc["level3_implementation"],
                    json.dumps(tc["equations_json"]),
                    json.dumps(tc["code_references_json"]),
                    tc["limitations_note"],
                    now_iso,
                ),
            )
            current = conn.execute("SELECT * FROM theory_concepts WHERE id=?", (tc["id"],)).fetchone()
            db.upsert_search_entry(conn, "theory", tc["id"], current["title"], current["category"], current["level1_conceptual"] + " " + current["level2_mathematical"] + " " + current["level3_implementation"])

        conn.execute("DELETE FROM methodology_stages")
        for ms in get_methodology_stages():
            conn.execute(
                """
                INSERT INTO methodology_stages (
                    id, stage_order, title, summary, tensor_shapes, source_files_json,
                    config_refs_json, artifacts_json, theory_concept_ids_json, finding_ids_json, limitations
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ms["id"],
                    ms["stage_order"],
                    ms["title"],
                    ms["summary"],
                    ms["tensor_shapes"],
                    json.dumps(ms["source_files_json"]),
                    json.dumps(ms["config_refs_json"]),
                    json.dumps(ms["artifacts_json"]),
                    json.dumps(ms["theory_concept_ids_json"]),
                    json.dumps(ms["finding_ids_json"]),
                    ms["limitations"],
                ),
            )

        conn.execute("DELETE FROM literature_entries")
        for lit in get_literature_entries():
            conn.execute(
                """
                INSERT INTO literature_entries (
                    id, title, authors, year, venue, doi, url, objective, dataset_used, method,
                    training_protocol, evaluation_protocol, reported_results, limitations,
                    relevance_to_thesis, review_status, claim_ids_json, local_reference_paths_json, is_code_repo
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lit["id"],
                    lit["title"],
                    lit["authors"],
                    lit["year"],
                    lit["venue"],
                    lit["doi"],
                    lit["url"],
                    lit["objective"],
                    lit["dataset_used"],
                    lit["method"],
                    lit["training_protocol"],
                    lit["evaluation_protocol"],
                    lit["reported_results"],
                    lit["limitations"],
                    lit["relevance_to_thesis"],
                    lit["review_status"],
                    json.dumps(lit["claim_ids_json"]),
                    json.dumps(lit["local_reference_paths_json"]),
                    lit["is_code_repo"],
                ),
            )
            db.upsert_search_entry(
                conn, "literature", lit["id"], lit["title"], f"{lit['authors']} ({lit['year']})", f"{lit['method']} {lit['limitations']}"
            )

        # 13. Decisions (preserve any human decisions already made!)
        for dec in get_initial_decisions():
            existing_dec = conn.execute("SELECT status, decided_by FROM research_decisions WHERE decision_id = ?", (dec["decision_id"],)).fetchone()
            if existing_dec and existing_dec["status"] != "proposed" and not dec["is_historical"]:
                continue
            conn.execute(
                """
                INSERT OR IGNORE INTO research_decisions (
                    decision_id, title, category, proposed_statement, existing_statement, reason,
                    supporting_evidence_json, affected_records_json, proposed_by, proposed_at,
                    status, decided_by, decided_at, decision_notes, is_historical
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    dec["decision_id"],
                    dec["title"],
                    dec["category"],
                    dec["proposed_statement"],
                    dec["existing_statement"],
                    dec["reason"],
                    json.dumps(dec["supporting_evidence"]),
                    json.dumps(dec["affected_records"]),
                    dec["proposed_by"],
                    dec["proposed_at"],
                    dec["status"],
                    dec["decided_by"],
                    dec["decided_at"],
                    dec["decision_notes"],
                    dec["is_historical"],
                ),
            )

        # 14. Seed Research Pages (DO NOT overwrite human-edited pages!)
        for page in get_initial_research_pages():
            existing_p = conn.execute("SELECT id, human_edited FROM research_pages WHERE id = ?", (page["id"],)).fetchone()
            if existing_p is not None and existing_p["human_edited"] == 1:
                continue
            if existing_p is None:
                bjson = json.dumps(page["blocks"])
                plain = _blocks_plain_text(page["blocks"])
                conn.execute(
                    """
                    INSERT INTO research_pages (
                        id, slug, parent_id, title, icon, category, sort_order, is_archived,
                        is_system_seeded, human_edited, import_source_key, import_source_hash,
                        current_revision, blocks_json, plain_text, created_by, updated_by, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 0, 1, 0, ?, '', 1, ?, ?, 'system', 'system', ?, ?)
                    """,
                    (
                        page["id"],
                        page["slug"],
                        page["parent_id"],
                        page["title"],
                        page["icon"],
                        page["category"],
                        page["sort_order"],
                        page["id"],
                        bjson,
                        plain,
                        now_iso,
                        now_iso,
                    ),
                )
                conn.execute(
                    """
                    INSERT INTO page_revisions (id, page_id, revision_number, parent_revision, title, blocks_json, contributor_id, change_summary, created_at)
                    VALUES (?, ?, 1, NULL, ?, ?, 'system', 'Initial research migration', ?)
                    """,
                    (str(uuid.uuid4()), page["id"], page["title"], bjson, now_iso),
                )
                db.upsert_search_entry(conn, "page", page["id"], page["title"], page["category"], plain)

        # 15. Seed Initial Presentation & Draft Supervisor Meeting (if missing)
        pres = get_initial_supervisor_presentation()
        if conn.execute("SELECT 1 FROM presentations WHERE id = ?", (pres["id"],)).fetchone() is None:
            conn.execute(
                """
                INSERT INTO presentations (id, title, subtitle, description, default_mode, current_revision, created_by, updated_by, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'live', 1, 'system', 'system', ?, ?)
                """,
                (pres["id"], pres["title"], pres["subtitle"], pres["description"], now_iso, now_iso),
            )
            for sl in pres["slides"]:
                conn.execute(
                    """
                    INSERT INTO slides (id, presentation_id, slide_order, layout, title, subtitle, blocks_json, speaker_notes, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        sl["id"],
                        pres["id"],
                        sl["slide_order"],
                        sl["layout"],
                        sl["title"],
                        sl["subtitle"],
                        json.dumps(sl["blocks"]),
                        sl["speaker_notes"],
                        now_iso,
                    ),
                )
            conn.execute(
                """
                INSERT INTO presentation_revisions (id, presentation_id, revision_number, title, slides_json, contributor_id, change_summary, created_at)
                VALUES (?, ?, 1, ?, ?, 'system', 'Initial presentation populated from verified research', ?)
                """,
                (str(uuid.uuid4()), pres["id"], pres["title"], json.dumps(pres["slides"]), now_iso),
            )
            db.upsert_search_entry(conn, "presentation", pres["id"], pres["title"], pres["subtitle"], pres["description"])

        mtg = get_initial_draft_meeting()
        if conn.execute("SELECT 1 FROM meetings WHERE id = ?", (mtg["id"],)).fetchone() is None:
            conn.execute(
                """
                INSERT INTO meetings (
                    id, title, meeting_date, supervisor_name, status, presentation_id, snapshot_id,
                    research_status_summary, agenda_json, discussion_notes, supervisor_feedback,
                    requested_revisions_json, decision_ids_json, action_items_json, evidence_refs_json,
                    current_revision, created_by, updated_by, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 'system', 'system', ?, ?)
                """,
                (
                    mtg["id"],
                    mtg["title"],
                    mtg["meeting_date"],
                    mtg["supervisor_name"],
                    mtg["status"],
                    mtg["presentation_id"],
                    mtg["snapshot_id"],
                    mtg["research_status_summary"],
                    json.dumps(mtg["agenda"]),
                    mtg["discussion_notes"],
                    mtg["supervisor_feedback"],
                    json.dumps(mtg["requested_revisions"]),
                    json.dumps(mtg["decision_ids"]),
                    json.dumps(mtg["action_items"]),
                    json.dumps(mtg["evidence_refs"]),
                    now_iso,
                    now_iso,
                ),
            )
            db.upsert_search_entry(conn, "meeting", mtg["id"], mtg["title"], "Draft supervisor agenda", mtg["discussion_notes"])

        # 16. Register Key Protected Artifacts Across Phases A-E
        key_artifacts = [
            ("art_dl_manifest", "manifest", "Phase E", None, "casting_active", "data/manifests/download_manifest.json", "verified", True),
            ("art_ds_manifest", "manifest", "Phase E", None, "casting_active", "data/manifests/dataset_manifest.csv", "verified", True),
            ("art_split_verif", "split_verification", "Phase E", "EXP001", "casting_active", "data/splits/split_verification.json", "verified", True),
            ("art_kaggle_meta", "license_evidence", "Phase E", "AUDIT002", "casting_active", "outputs/audit002/kaggle_metadata_evidence.json", "verified", True),
            ("art_exp001_metrics", "metrics", "Phase E", "EXP001", "casting_active", "experiments/001_patchcore_baseline/metrics.json", "verified", True),
            ("art_exp001_preds", "predictions", "Phase E", "EXP001", "casting_active", "experiments/001_patchcore_baseline/predictions.csv", "verified", True),
            ("art_exp001_ckpt", "checkpoint", "Phase E", "EXP001", "casting_active", "experiments/001_patchcore_baseline/checkpoints/patchcore_model.pt", "verified", False),
            ("art_patchcore_src", "source_code", "Phase E", "EXP001", "casting_active", "src/models/patchcore.py", "verified", True),
            ("art_audit002_rep", "report", "Phase E", "AUDIT002", "casting_active", "outputs/audit002/AUDIT002_FINAL_REPORT_ID.md", "verified", True),
            ("art_exp002_stats", "statistical_tests", "Phase E", "EXP002", "casting_active", "experiments/003_photometric_bias_analysis/statistical_tests.csv", "verified", True),
            ("art_exp003_cond", "condition_metrics", "Phase E", "EXP003", "casting_active", "experiments/004_illumination_shift_stress_test/condition_metrics.csv", "verified", True),
            ("art_exp003_preds", "predictions", "Phase E", "EXP003", "casting_active", "experiments/004_illumination_shift_stress_test/per_image_predictions.csv", "verified", True),
            ("art_rev_report", "independent_review", "Phase E", "REVIEW001", "casting_active", "independent_review/reports/INDEPENDENT_SCIENTIFIC_REVIEW_ID.md", "verified", True),
            ("art_rev_findings", "findings_register", "Phase E", "REVIEW001", "casting_active", "independent_review/reports/FINDINGS_REGISTER.csv", "verified", True),
            ("art_rev_claims", "claim_matrix", "Phase E", "REVIEW001", "casting_active", "independent_review/reports/CLAIM_VERIFICATION_MATRIX.csv", "verified", True),
            ("art_mvtec_table", "historical_metrics", "Phase D", None, "mvtec_docs", "results/VERIFIED_RESULTS_TABLE.csv", "verified", True),
            ("art_mvtec_review", "historical_report", "Phase D", None, "mvtec_docs", "reports/PRE_SUPERVISOR_RESEARCH_REVIEW_ID.md", "verified", True),
            ("art_mimii_dl", "historical_metrics", "Phase A", None, "mimii_dl_repo", "experiment_results/reports/autoencoder_domain_shift_summary.csv", "verified", True),
            ("art_classical_m1m4", "historical_metrics", "Phase B", None, "ai_research_classical", "classical_baselines/results/controlled_comparison/m1_m4_summary.csv", "verified", True),
            ("art_g11_report", "historical_report", "Phase B", None, "ai_research_classical", "phase_g11_remediation/G11_MASTER_REMEDIATION_REPORT.md", "verified", True),
        ]
        registered_count = 0
        for aid, ltype, rphase, eid, rid, rel, vstat, chash in key_artifacts:
            ok = _register_artifact(conn, aid, ltype, rphase, eid, rid, rel, vstat, None, chash, cfg)
            if ok:
                registered_count += 1
            else:
                warnings.append(f"Missing registered artifact: {rid}:{rel}")
        stats["artifacts_registered"] = registered_count

        import hashlib
        document_roots = {
            "casting_active": ["docs", "independent_review/reports", "independent_review/tables", "src", "scripts"],
            "mvtec_docs": ["."],
            "mimii_dl_repo": ["docs", "experiment_results/reports"],
            "ai_research_classical": ["phase_g11_remediation"],
        }
        formats = {".md", ".txt", ".csv", ".json", ".yaml", ".yml", ".py", ".bib"}
        for root_id, folders in document_roots.items():
            root_path = cfg.approved_roots[root_id].path
            for folder in folders:
                for path in sorted((root_path / folder).rglob("*")):
                    if not path.is_file() or path.suffix.lower() not in formats:
                        continue
                    if any(part in {".git", ".venv", "__pycache__", "node_modules"} for part in path.parts):
                        continue
                    rel = path.relative_to(root_path).as_posix()
                    aid = "doc_" + hashlib.sha256(f"{root_id}:{rel}".encode()).hexdigest()[:24]
                    _register_artifact(conn, aid, "source_document", cfg.approved_roots[root_id].phase, None, root_id, rel, compute_hash=True, cfg=cfg)
                    db.upsert_search_entry(conn, "artifact", aid, path.name, f"{root_id} · {rel}", rel)
        stats["registered_artifact_count"] = conn.execute("SELECT COUNT(*) FROM artifacts").fetchone()[0]

        # 17. Reconstructed Historical Sessions (explicitly tagged is_reconstructed=1; NEVER fake live sessions)
        hist_sessions = [
            ("hist_exp001", "system", "EXP001 — Historical Baseline Execution (Reconstructed)", "Reconstructed from experiments/001_patchcore_baseline/experiment_log.md and metrics.json; not captured live by Lab.", "EXP001", "2026-11-30T14:03:00Z", "2026-11-30T14:05:59Z", "completed"),
            ("hist_audit002", "system", "AUDIT002 — Historical Baseline Audit (Reconstructed)", "Reconstructed from docs/EXPERIMENT_LOG_02.md and outputs/audit002/; not captured live by Lab.", "AUDIT002", "2026-11-30T14:30:00Z", "2026-11-30T15:30:00Z", "completed"),
            ("hist_exp002", "system", "EXP002 — Historical Photometric Bias Analysis (Reconstructed)", "Reconstructed from experiments/003_photometric_bias_analysis/; not captured live by Lab.", "EXP002", "2026-11-30T15:45:00Z", "2026-11-30T16:20:00Z", "completed"),
            ("hist_exp003", "system", "EXP003 — Historical Stress-Test Run (Reconstructed)", "Reconstructed from experiments/004_illumination_shift_stress_test/ (805.8s documented execution); not captured live by Lab.", "EXP003", "2026-11-30T17:10:00Z", "2026-11-30T17:25:00Z", "completed"),
            ("hist_review001", "codex", "Independent Scientific Review (Reconstructed from REVIEW_EXECUTION_LOG.md)", "Reconstructed from casting_product_anomaly_detection/independent_review/REVIEW_EXECUTION_LOG.md; executed 2026-11-30 to 2026-12-01.", "REVIEW001", "2026-11-30T16:00:00Z", "2026-12-01T00:17:00Z", "completed"),
        ]
        for sid, aid, title, desc, eid, st_ts, en_ts, status_val in hist_sessions:
            # Source summaries establish order, not these previously guessed precise execution times.
            st_ts, en_ts = "", None
            conn.execute(
                """
                INSERT OR IGNORE INTO agent_sessions (
                    session_id, agent_id, title, description, objective, experiment_id,
                    session_kind, is_reconstructed, is_integration_test, status,
                    started_at, ended_at, last_heartbeat_at, last_event_at
                ) VALUES (?, ?, ?, ?, '', ?, 'historical_reconstructed', 1, 0, ?, ?, ?, ?, ?)
                """,
                (sid, aid, title, desc, eid, status_val, st_ts, en_ts, en_ts, en_ts),
            )
            conn.execute("UPDATE agent_sessions SET started_at='',ended_at=NULL,last_heartbeat_at=NULL,last_event_at=NULL WHERE session_id=? AND is_reconstructed=1", (sid,))
            db.upsert_search_entry(conn, "session", sid, title, f"{aid} | historical_reconstructed", desc)

        record_activity(
            conn,
            "migration.completed",
            "system",
            f"Migrated verified research evidence: {inserted_imgs} dataset images, {len(seen_conds)} EXP003 conditions, {len(findings_rows)} findings, {len(claims_rows)} claims.",
            "migration",
            "initial",
            stats,
            now_iso,
        )

    # Persist migration report inside runtime/logs (non-protected Lab directory)
    report = {
        "migrated_at_utc": now_iso,
        "status": "completed",
        "stats": stats,
        "warnings": warnings,
    }
    cfg.logs_dir.mkdir(parents=True, exist_ok=True)
    (cfg.logs_dir / "migration_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
