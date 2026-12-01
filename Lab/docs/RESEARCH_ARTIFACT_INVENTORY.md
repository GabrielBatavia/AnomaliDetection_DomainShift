# Research Artifact Inventory & Provenance Map

**Snapshot Timestamp (UTC):** `2026-12-01T05:49:43Z`  
**Manifest File:** [PROTECTED_SOURCE_MANIFEST.json](file:///F:/SkripsiIndo/Lab/docs/PROTECTED_SOURCE_MANIFEST.json)

All files listed below are **strictly read-only** to Lab. Lab stores its database, edits, attachments, logs, snapshots, and exports exclusively under `F:\SkripsiIndo\Lab`.

---

## 1. Protected Root Summary

| Root ID | Physical Path | Research Phase | File Count | Total Size | Integrity Hashing Mode |
|---|---|---|---:|---:|---|
| `casting_active` | `F:\SkripsiIndo\casting_product_anomaly_detection` | Phase E (Active) | 17,597 | 573,219,569 B | Full SHA-256 for 1,625 active files (incl. all 1,300 `casting_512x512` images, manifests, splits, code, logs, checkpoints, outputs, independent review, and archive zip); bounded count/bytes + 25 samples for excluded `casting_data` / `archives/datasets` |
| `mvtec_docs` | `F:\SkripsiIndo\docs` | Phase D (MVTec AD 2) | 18 | 1,366,177 B | Full SHA-256 (18/18 files) |
| `mvtec_experiments` | `F:\SkripsiIndo\experiments\visual_patchcore_illumination` | Phase D (MVTec AD 2) | 1,774 | 1,276,997,717 B | Full SHA-256 (1,774/1,774 files) |
| `skripsi_root_meta` | `F:\SkripsiIndo` | Phase D Meta | 3 | 19,557 B | Full SHA-256 (3/3 top-level files) |
| `mimii_dl_repo` | `F:\Skripsi\dcase2021_task2_baseline_ae` | Phase A (Acoustic DL) | 525 | 651,619,888 B | Full SHA-256 (525/525 files) |
| `ai_research_classical` | `C:\Users\GabrielBatavia\Documents\AI_Research` | Phase B (FFT & Mahalanobis + G/G11) | 673 | 108,647,406 B | Full SHA-256 (673/673 files) |
| `dataset_mimii_due` | `F:\Datasets\MIMII_DUE` | Phase A Bulk Audio | 21,283 | 6,811,496,452 B | Bounded census + 25 sampled SHA-256s |
| `dataset_mvtec_ad2` | `F:\Datasets\mvtec_ad2` | Phase D Bulk Images | 646 | 1,652,117,329 B | Bounded census + 25 sampled SHA-256s |

---

## 2. Active Phase E Artifact Map (`casting_product_anomaly_detection`)

### Dataset & Splits
- **Primary Archive:** `data/archives/casting_product_dataset_v2.zip` (`104,618,478 B`, SHA-256 `46c89ab0ce21191a8996de86e1ec64b9ea1a13b4a6ebc25e479020eef010a217`).
- **Primary Collection (`casting_512x512`):** 1,300 JPEG images (`519 ok_front`, `781 def_front`; 512×512, 3 identical R=G=B channels).
- **Excluded Collection (`casting_data`):** 7,348 images (`2,875` train ok, `3,758` train def, `262` test ok, `453` test def; 64 exact duplicate groups).
- **Manifests & Splits:** `data/manifests/dataset_manifest.csv`, `data/manifests/download_manifest.json`, `data/splits/{train,validation,test}.csv` (`350 / 80 / 870 [89 normal + 781 defective]`), `split_config.json`, `split_verification.json`.
- **Dataset Audit & Near-Duplicates:** `outputs/data_audit/{dataset_statistics.json,exact_duplicates.csv,near_duplicate_candidates.csv,cross_label_duplicates.csv,DATASET_AUDIT_REPORT.md}`, `outputs/audit002/{near_duplicate_review.csv,near_duplicate_summary.json,dataset_integrity_verification.json,kaggle_metadata_evidence.json}`.

### Canonical Experiment ID to Physical Directory Mapping
| Canonical ID | Physical Directory | Verified Scope |
|---|---|---|
| `EXP001` | `experiments/001_patchcore_baseline/` | Simplified PatchCore baseline (`WideResNet50-2`, `layer2+layer3`, `256x256`, `K=5000`, `1-NN L2`, `tau=2.36771`, AUROC `0.99734`, AP `0.99970`, TN=79, FP=10, FN=6, TP=775) |
| `AUDIT002` | `outputs/audit002/` & `experiments/002_baseline_reproduction/` | Preservation SHA-256 manifest, Reproduction A & B (bitwise memory bank match), 772 pHash candidates (`15` strong train–test normal candidates), frozen heatmap scale `[1.17, 3.79]`, 28 corrected heatmap panels, official license verification (`CC BY-NC-ND 4.0`) |
| `EXP002` | `experiments/003_photometric_bias_analysis/` | Photometric feature extraction on 1,300 images (`fg_thresh=116.0`), Welch/MWU class comparison (`148.953` vs `138.557`, `d=1.186`), 4 diagnostic baselines (`-mean_intensity` AUROC `0.81925`), per-class correlations (Simpson pattern) |
| `EXP003` | `experiments/004_illumination_shift_stress_test/` | **Note: directory prefix `004_` maps to canonical `EXP003`, NOT EXP004.** 15 unique conditions (`17` plotting rows because `reference_1.00` repeats across 3 families) × 870 images = `13,050` inferences, paired bootstrap CIs, Wilcoxon/McNemar Holm-adjusted tests, 8 `.npz` raw patch/smoothed anomaly maps, 8 visual panels |
| `REVIEW001` | `independent_review/` | Independent Scientific Review: 40 findings (`14 MAJOR, 16 MODERATE, 3 MINOR, 2 INFORMATIONAL, 5 POSITIVE FINDING`), 60 reviewed claims, 8 insights (`I1–I8`), 25 defense Q&As, 24 recomputed CSV tables, 4 diagnostic figures, primary literature archive |
| `EXP004+` | *(None — Unauthorized)* | Not started, not authorized |

---

## 3. Historical Research Artifacts (Phases A–D)

- **Phase A (MIMII DUE Deep Learning):** `F:\Skripsi\dcase2021_task2_baseline_ae` (`README.md`, `ADVISOR_WEEKLY_RESEARCH_PROGRESS.txt`, `docs/week2.txt..week4.txt`, `experiment_logs/`, `experiment_results/`, `result/`, `result_conv_vae/`, `result_lenet/`, `result_mobilenetv2/`, `result_threshold_audit/`).
- **Phase B (Fourier & Spectral Classical Baselines + Audits):** `C:\Users\GabrielBatavia\Documents\AI_Research` (`DOKUMENTASI_LENGKAP_RISET.md`, `classical_baselines/`, `figures/`, `phase_g_scientific_audit/`, `phase_g11_remediation/`).
- **Phase C (Topic Transition):** Captured in `casting_product_anomaly_detection/docs/{RESEARCH_MASTER_DOCUMENT_ID.md,RESEARCH_DECISION_LOG.md}` and `F:\SkripsiIndo\docs\reports\PRE_SUPERVISOR_RESEARCH_REVIEW_ID.md`.
- **Phase D (MVTec AD 2 Pilot):** `F:\SkripsiIndo\README.md`, `F:\SkripsiIndo\docs/{reports,results,dataset_audit}`, `F:\SkripsiIndo\experiments\visual_patchcore_illumination/` (`VERIFIED_RESULTS_TABLE.csv`, `ablation_metrics_all.csv`, `factorial_metrics_all.csv`, `paired_illumination_stress_summary.csv`, `PRE_SUPERVISOR_RESEARCH_REVIEW_ID.md`, `ASPECT_RATIO_ILLUMINATION_ABLATION_ID.md`, `CONTROLLED_GEOMETRY_ILLUMINATION_AUDIT_ID.md`).

---

## 4. Observed Discrepancies & Gaps Noted for Migration

1. **Empty Folders in Active Repo:** `casting_product_anomaly_detection/tests/`, `configs/`, and `notebooks/` are empty (smoke test scripts reside in `scripts/`).
2. **License Documentation Drift:** `docs/DATASET_LICENSE.md` states `CC BY-NC 4.0`, whereas `outputs/audit002/kaggle_metadata_evidence.json` (`kagglesdk`) establishes `Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0)`. Lab preserves both and displays the authoritative Kaggle `CC BY-NC-ND 4.0` restriction.
3. **EXP003 Rounding / Point-Estimate Discrepancies:** Documented by Independent Review: `contrast_0.70` table AUROC `0.99832` vs recomputed 6-dp CSV `0.998309571` (single cross-class tie); `confidence_intervals.csv` `point_estimate` stores bootstrap mean (`0.32520` on `brightness_0.60` `delta_fpr`) rather than observed delta (`0.3258427`).
4. **Partial Anomaly Map Coverage:** Only 8 `.npz` maps (`32×32` raw patch + `256×256` smoothed) and 28 `AUDIT002` PNGs exist. Remaining combinations show an explicit unavailable state rather than fabricated maps or live inference.
5. **Phase A/B Historical G11 Unmount Note:** `G11_MASTER_REMEDIATION_REPORT.md` records that `F:\` was temporarily unmounted on 2026-11-29 leaving `Task 4` partial and `Tasks 7–8` blocked at that time; currently `F:\` is mounted and readable.
