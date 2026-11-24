"""Master pilot orchestrator for PatchCore illumination experiments.

Executes complete pipeline:
- Environment and dataset audit
- Normal training and coreset subsampling
- Validation-only threshold calibration (95th percentile)
- Paired synthetic illumination stress tests (original, dark_075, bright_125, spatial_gradient)
- Matched-capacity variant training (patchcore_original, patchcore_global, patchcore_spatial)
- Metric evaluation and paired delta analysis
- Visual panel generation
- Supervisor meeting document generation (Bahasa Indonesia)
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import yaml
from PIL import Image

from audit_environment import run_audit
from evaluate import compute_paired_lighting_effects, evaluate_summary_metrics
from generate_lighting import transform_image
from inspect_mvtec_ad2 import MVTecAD2Auditor
from make_meeting_package import build_meeting_package
from run_patchcore import PatchCorePipeline
from train_variants import train_and_calibrate_variant
from visualize import plot_paired_sample_panel, plot_score_distributions


def create_synthetic_fixture_dataset(fixture_dir: Path, category: str = "sheet_metal"):
    """Creates a small synthetic fixture dataset for offline integration testing."""
    cat_dir = fixture_dir / category
    train_dir = cat_dir / "train" / "good"
    val_dir = cat_dir / "validation" / "good"
    test_good_dir = cat_dir / "test_public" / "good"
    test_defect_dir = cat_dir / "test_public" / "scratch"
    gt_dir = cat_dir / "ground_truth" / "scratch"

    for d in [train_dir, val_dir, test_good_dir, test_defect_dir, gt_dir]:
        d.mkdir(parents=True, exist_ok=True)

    np.random.seed(0)
    # 8 normal train images
    for i in range(8):
        base = np.full((128, 128, 3), 120, dtype=np.uint8)
        noise = np.random.randint(-10, 10, (128, 128, 3))
        img = Image.fromarray(np.clip(base.astype(int) + noise, 0, 255).astype(np.uint8))
        img.save(train_dir / f"train_{i:03d}.png")

    # 4 normal validation images
    for i in range(4):
        base = np.full((128, 128, 3), 120, dtype=np.uint8)
        noise = np.random.randint(-10, 10, (128, 128, 3))
        img = Image.fromarray(np.clip(base.astype(int) + noise, 0, 255).astype(np.uint8))
        img.save(val_dir / f"val_{i:03d}.png")

    # 4 test normal images
    for i in range(4):
        base = np.full((128, 128, 3), 120, dtype=np.uint8)
        noise = np.random.randint(-10, 10, (128, 128, 3))
        img = Image.fromarray(np.clip(base.astype(int) + noise, 0, 255).astype(np.uint8))
        img.save(test_good_dir / f"test_norm_{i:03d}.png")

    # 4 test defective images with scratch defect
    for i in range(4):
        base = np.full((128, 128, 3), 120, dtype=np.uint8)
        noise = np.random.randint(-10, 10, (128, 128, 3))
        img_arr = np.clip(base.astype(int) + noise, 0, 255).astype(np.uint8)
        mask_arr = np.zeros((128, 128), dtype=np.uint8)
        # Add scratch
        img_arr[50:55, 30:90, :] = 240
        mask_arr[50:55, 30:90] = 255
        Image.fromarray(img_arr).save(test_defect_dir / f"test_def_{i:03d}.png")
        Image.fromarray(mask_arr).save(gt_dir / f"test_def_{i:03d}_mask.png")


def run_pipeline(
    config_path: str | Path,
    override_dataset_root: Optional[str] = None,
    override_category: Optional[str] = None,
    run_variants: bool = True,
    allow_synthetic_fixture: bool = False,
) -> Dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    category = override_category or config["dataset"].get("category", "sheet_metal")
    dataset_root = override_dataset_root or config["dataset"].get("root_path")
    seed = config["experiment"].get("seed", 0)
    image_size = tuple(config["dataset"].get("image_size", [256, 256]))
    max_capacity = config["model"].get("max_memory_bank_capacity", 5000)
    backbone_name = config["model"].get("backbone", "wide_resnet50_2")
    layers = tuple(config["model"].get("layers", ["layer2", "layer3"]))
    thresh_pct = config["calibration"].get("threshold_percentile", 95.0)

    # 1. Dataset inspection first
    auditor = MVTecAD2Auditor(dataset_root, category) if dataset_root else None
    audit_report = auditor.audit() if auditor else {"status": "NOT_CONFIGURED"}
    is_real_data = (audit_report.get("status") == "VALID")

    if not is_real_data and not allow_synthetic_fixture:
        fail_dir = Path(__file__).resolve().parent.parent / "outputs" / "dataset_audit_unresolved"
        fail_dir.mkdir(parents=True, exist_ok=True)
        run_audit(dataset_root, str(fail_dir / "environment.json"))
        if auditor:
            auditor.audit(str(fail_dir / "data_audit.json"))
        raise FileNotFoundError(
            f"\n[DATASET UNAVAILABLE ERROR]\n"
            f"Official MVTec AD 2 dataset for category '{category}' was NOT found at '{dataset_root}'.\n"
            f"Research Rule & Task 2 mandate: 'Never substitute synthetic fixtures for missing real data. "
            f"Stop with a clear error if the real dataset is unavailable.'\n\n"
            f"Official download instructions:\n"
            f"1. Register/log in to official MVTec portal: https://www.mvtec.com/research-teaching/datasets/mvtec-ad-2\n"
            f"2. Download '{category}' archive.\n"
            f"3. Extract to: '{Path(dataset_root) / category}'\n"
            f"Expected counts for '{category}': 137 normal train, 19 normal validation, 114 public test (24 normal, 90 defect).\n"
        )

    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    sub_dir = "real_data_pilot" if is_real_data else "synthetic_fixture_verification"
    run_id = f"run_{category}_{timestamp}"
    output_base = Path(__file__).resolve().parent.parent / "outputs" / sub_dir / run_id
    output_base.mkdir(parents=True, exist_ok=True)

    # Environment audit
    env_json_path = output_base / "environment.json"
    env_info = run_audit(dataset_root, str(env_json_path))

    data_audit_path = output_base / "data_audit.json"
    exec_status = "RUN_ON_REAL_DATA" if is_real_data else "TESTED_WITH_SYNTHETIC_FIXTURES"

    # If allowed synthetic fixture (for testing code paths only)
    fixture_dir = None
    if not is_real_data and allow_synthetic_fixture:
        fixture_temp = tempfile.TemporaryDirectory()
        fixture_dir = Path(fixture_temp.name)
        create_synthetic_fixture_dataset(fixture_dir, category)
        auditor = MVTecAD2Auditor(fixture_dir, category)
        audit_report = auditor.audit()
        audit_report["fixture_note"] = "MVTec AD 2 not found at root path. Ran with deterministic synthetic test fixture."
        with open(data_audit_path, "w", encoding="utf-8") as f:
            json.dump(audit_report, f, indent=2)
    else:
        with open(data_audit_path, "w", encoding="utf-8") as f:
            json.dump(audit_report, f, indent=2)

    # Resolve splits
    splits = auditor.discover_splits()
    train_items = auditor.index_normal_split(splits["train"])
    val_items = auditor.index_normal_split(splits["validation"])
    test_items = auditor.index_test_public_split(splits["test_public"], splits.get("ground_truth"))

    train_paths = [Path(x["file_path"]) for x in train_items]
    val_tuples = [(x["image_id"], Path(x["file_path"])) for x in val_items]

    # Save resolved config
    resolved_config = dict(config)
    resolved_config["resolved"] = {
        "run_id": run_id,
        "execution_status": exec_status,
        "is_real_data": is_real_data,
        "train_count": len(train_items),
        "val_count": len(val_items),
        "test_count": len(test_items),
    }
    with open(output_base / "config_resolved.yaml", "w", encoding="utf-8") as f:
        yaml.safe_dump(resolved_config, f)

    # Output subdirectories
    ckpt_dir = output_base / "model_checkpoints"
    baseline_dir = output_base / "baseline"
    maps_dir = baseline_dir / "anomaly_maps"
    eval_dir = output_base / "evaluations"
    fig_dir = eval_dir / "figures"
    for d in [ckpt_dir, baseline_dir, maps_dir, eval_dir, fig_dir]:
        d.mkdir(parents=True, exist_ok=True)

    # 3. Baseline Model (patchcore_original)
    print(f"[{exec_status}] Training Baseline PatchCore (patchcore_original)...")
    baseline_pipe = PatchCorePipeline(
        backbone_name=backbone_name,
        layers=layers,
        max_capacity=max_capacity,
        image_size=image_size,
        seed=seed,
    )

    baseline_fit_meta = baseline_pipe.fit_from_images(train_paths, batch_size=16)
    val_thresh, val_scores_records = baseline_pipe.calibrate_threshold_from_validation(
        val_tuples, percentile=thresh_pct, batch_size=16
    )
    baseline_pipe.save_checkpoint(ckpt_dir / f"patchcore_original_seed{seed}.pt")

    # Save validation_scores.csv
    val_df_rows = []
    for r in val_scores_records:
        val_df_rows.append({
            "category": category,
            "model": "patchcore_original",
            "seed": seed,
            "image_id": r["image_id"],
            "score": r["score"],
        })
    val_df = pd.DataFrame(val_df_rows)
    val_df.to_csv(baseline_dir / "validation_scores.csv", index=False)

    # 4. Generate Paired Test Conditions & Predict Baseline
    print(f"[{exec_status}] Preparing paired test conditions (original, dark_075, bright_125, spatial_gradient)...", flush=True)
    conditions = ["original", "dark_075", "bright_125", "spatial_gradient"]
    all_test_predictions = []

    # Prepare temporary transformed test files once for baseline and all variants
    with tempfile.TemporaryDirectory() as test_tmp_str:
        test_tmp_dir = Path(test_tmp_str)
        transformed_test_items: Dict[str, List[Tuple[str, Path, str, int]]] = {c: [] for c in conditions}

        for item in test_items:
            img_id = item["image_id"]
            orig_p = Path(item["file_path"])
            label = item["label"]
            img = Image.open(orig_p).convert("RGB").resize(image_size, Image.BILINEAR)

            for cond in conditions:
                cond_path = test_tmp_dir / f"{cond}_{img_id}.png"
                if cond == "original":
                    img.save(cond_path)
                else:
                    trans_img = transform_image(img, cond)
                    trans_img.save(cond_path)
                transformed_test_items[cond].append((img_id, cond_path, cond, label))

        # Predict baseline under all 4 conditions
        print(f"[{exec_status}] Evaluating Baseline PatchCore on 4 test conditions...", flush=True)
        for cond in conditions:
            preds = baseline_pipe.predict_images(
                transformed_test_items[cond],
                batch_size=16,
                save_maps=True,
                maps_output_dir=maps_dir,
            )
            for p in preds:
                p["category"] = category
                p["model"] = "patchcore_original"
                p["seed"] = seed
                all_test_predictions.append(p)

        test_scores_df = pd.DataFrame(all_test_predictions)
        test_scores_df.to_csv(baseline_dir / "test_scores.csv", index=False)

        # 5. Variants Ablation (patchcore_global & patchcore_spatial)
        thresh_map = {(category, "patchcore_original", seed): val_thresh}

        if run_variants:
            for variant in ["patchcore_global", "patchcore_spatial"]:
                print(f"[{exec_status}] Training matched-capacity variant: {variant}...", flush=True)
                pipe_v, meta_v, val_scores_v = train_and_calibrate_variant(
                    variant=variant,
                    train_paths=train_paths,
                    val_items=val_tuples,
                    target_capacity=baseline_fit_meta["stored_memory_vectors"],
                    backbone_name=backbone_name,
                    layers=layers,
                    image_size=image_size,
                    seed=seed,
                    threshold_percentile=thresh_pct,
                )
                pipe_v.save_checkpoint(ckpt_dir / f"{variant}_seed{seed}.pt")
                thresh_map[(category, variant, seed)] = meta_v["calibrated_threshold"]

                variant_maps_dir = output_base / "variants_maps" / variant
                variant_maps_dir.mkdir(parents=True, exist_ok=True)
                print(f"[{exec_status}] Evaluating {variant} on 4 test conditions...", flush=True)
                for cond in conditions:
                    preds_v = pipe_v.predict_images(
                        transformed_test_items[cond],
                        batch_size=16,
                        save_maps=True,
                        maps_output_dir=variant_maps_dir,
                    )
                    for p in preds_v:
                        p["category"] = category
                        p["model"] = variant
                        p["seed"] = seed
                        all_test_predictions.append(p)

    # Combined test scores dataframe
    combined_test_df = pd.DataFrame(all_test_predictions)
    combined_test_df.to_csv(eval_dir / "combined_test_scores.csv", index=False)

    # Preload and resize GT masks to image_size preserving micro-defects
    from inspect_mvtec_ad2 import resize_mask_preserving_defects
    gt_masks_dict = {}
    for item in test_items:
        img_id = item["image_id"]
        if item["label"] == 0 or not item.get("mask_path"):
            gt_masks_dict[img_id] = np.zeros(image_size, dtype=np.uint8)
        else:
            raw_mask = np.array(Image.open(item["mask_path"]))
            gt_masks_dict[img_id] = resize_mask_preserving_defects(raw_mask, image_size)

    # 6. Evaluation metrics computation
    summary_df = evaluate_summary_metrics(combined_test_df, thresh_map, gt_masks_dict=gt_masks_dict)
    summary_df.to_csv(eval_dir / "summary_metrics.csv", index=False)

    paired_df = compute_paired_lighting_effects(combined_test_df, thresh_map)
    paired_df.to_csv(eval_dir / "paired_lighting_effects.csv", index=False)

    # 7. Visualizations
    print(f"[{exec_status}] Generating visual comparison figures...")
    # Representative normal sample
    normal_test_items = [x for x in test_items if x["label"] == 0]
    if normal_test_items:
        norm_id = normal_test_items[0]["image_id"]
        norm_records = []
        for cond in conditions:
            # Re-generate temp image path for plotting if needed
            orig_img = Image.open(normal_test_items[0]["file_path"]).convert("RGB").resize(image_size, Image.BILINEAR)
            cond_img_path = fig_dir / f"temp_{norm_id}_{cond}.png"
            transform_image(orig_img, cond).save(cond_img_path)

            match = [p for p in all_test_predictions if p["image_id"] == norm_id and p["condition"] == cond and p["model"] == "patchcore_original"]
            score = match[0]["score"] if match else 0.0
            map_path = maps_dir / f"{cond}_{norm_id}.npy"
            norm_records.append({
                "condition": cond,
                "image_path": str(cond_img_path),
                "score": score,
                "anomaly_map_path": str(map_path) if map_path.exists() else None,
            })
        plot_paired_sample_panel(norm_records, val_thresh, fig_dir / "normal_sample_paired_panel.png", title_prefix=f"Normal Sample ({norm_id})")

    # Representative defective sample
    defect_test_items = [x for x in test_items if x["label"] == 1]
    if defect_test_items:
        def_item = defect_test_items[0]
        def_id = def_item["image_id"]
        gt_mask = gt_masks_dict.get(def_id)
        def_records = []
        for cond in conditions:
            orig_img = Image.open(def_item["file_path"]).convert("RGB").resize(image_size, Image.BILINEAR)
            cond_img_path = fig_dir / f"temp_{def_id}_{cond}.png"
            transform_image(orig_img, cond).save(cond_img_path)

            match = [p for p in all_test_predictions if p["image_id"] == def_id and p["condition"] == cond and p["model"] == "patchcore_original"]
            score = match[0]["score"] if match else 0.0
            map_path = maps_dir / f"{cond}_{def_id}.npy"
            def_records.append({
                "condition": cond,
                "image_path": str(cond_img_path),
                "score": score,
                "anomaly_map_path": str(map_path) if map_path.exists() else None,
            })
        plot_paired_sample_panel(def_records, val_thresh, fig_dir / "defect_sample_paired_panel.png", title_prefix=f"Defect Sample ({def_id})", gt_mask=gt_mask)

    # Score distributions plot
    plot_score_distributions(
        combined_test_df[combined_test_df["model"] == "patchcore_original"],
        threshold=val_thresh,
        output_path=fig_dir / "score_distributions.png",
        category=category,
    )

    # 8. Meeting artifacts in Bahasa Indonesia
    print(f"[{exec_status}] Building supervisor meeting package (Bahasa Indonesia)...")
    meeting_files = build_meeting_package(
        run_dir=output_base,
        summary_csv=eval_dir / "summary_metrics.csv",
        paired_csv=eval_dir / "paired_lighting_effects.csv",
        category=category,
        execution_status=exec_status,
    )

    # Write run status
    run_status = {
        "run_id": run_id,
        "timestamp": timestamp,
        "execution_status": exec_status,
        "is_real_data": is_real_data,
        "category": category,
        "baseline_threshold": val_thresh,
        "memory_bank_capacity": baseline_fit_meta["stored_memory_vectors"],
        "summary_metrics_path": str(eval_dir / "summary_metrics.csv"),
        "paired_effects_path": str(eval_dir / "paired_lighting_effects.csv"),
        "meeting_artifacts": meeting_files,
    }
    with open(output_base / "run_status.json", "w", encoding="utf-8") as f:
        json.dump(run_status, f, indent=2)

    print(f"\nPipeline successfully completed! Run output directory:\n{output_base}")
    return run_status


def main():
    parser = argparse.ArgumentParser(description="Master PatchCore Pilot Pipeline Orchestrator")
    parser.add_argument("--config", type=str, default="configs/pilot.yaml", help="Config file path")
    parser.add_argument("--dataset-root", type=str, default=None, help="Override dataset root path")
    parser.add_argument("--category", type=str, default=None, help="Override category")
    parser.add_argument("--skip-variants", action="store_true", help="Skip Phase 2 variants ablation")
    parser.add_argument("--allow-synthetic-fixture", action="store_true", help="Allow synthetic fixture fallback if real data missing")
    args = parser.parse_args()

    cfg_p = Path(args.config)
    if not cfg_p.is_absolute():
        cfg_p = Path(__file__).resolve().parent.parent / cfg_p

    status = run_pipeline(
        config_path=cfg_p,
        override_dataset_root=args.dataset_root,
        override_category=args.category,
        run_variants=not args.skip_variants,
        allow_synthetic_fixture=args.allow_synthetic_fixture,
    )


if __name__ == "__main__":
    main()
