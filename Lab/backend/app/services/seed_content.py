"""
Structured English research knowledge base, journey timeline, theory concepts,
methodology pipeline, literature entries, insights, Q&As, initial workspace pages,
supervisor presentation (18 slides), and draft meeting agenda.

All claims are strictly aligned with the Independent Scientific Review (REVIEW001)
and verified local source artifacts across Phases A-E.
"""

from __future__ import annotations

from typing import Any, Dict, List


def get_research_journey_stages() -> List[Dict[str, Any]]:
    return [
        {
            "id": "stage_01_acoustic_dl",
            "sequence_order": 1,
            "phase_code": "Phase A",
            "title": "Initial Acoustic Anomaly Detection Research (MIMII DUE)",
            "period_label": "Historical phase A (exact date not established)",
            "is_historical_reconstructed": 1,
            "objective": "Investigate unsupervised anomalous sound detection under domain shift using DCASE 2021 Task 2 (MIMII DUE).",
            "scientific_question": "How effectively do deep autoencoder architectures detect anomalous machine sounds when target operating/environmental conditions shift with only 3 target normal clips?",
            "work_performed": "Evaluated four neural architectures across 5 industrial machines (fan, gearbox, pump, slider, valve; 15 sections; 21,283 WAV recordings at 16 kHz / 10s): Dense Autoencoder (Phase 9, 269,992 params), Conv-VAE (Phase 6, 880,001 params), MobileNetV2 Conv-AE (Phase 10, 3,569,745 params), and LeNet Conv-AE (Phase 11, 748,865 params). Built 6-stage signal visualization diagnostics (generate_visualizations.py).",
            "methods_investigated": ["1D Frame-Stacked Dense Autoencoder", "2D LeNet Conv-AE", "2D MobileNetV2 Conv-AE", "2D Convolutional VAE", "Gamma-fitted Q0.90 thresholding"],
            "key_results": [
                "Dense AE achieved grand mean Source AUC 0.6650 / Target AUC 0.6031 (DCASE Harmonic Mean 0.5727)",
                "MobileNetV2 achieved Source AUC 0.6410 / Target AUC 0.5698 (delta +0.0712)",
                "LeNet achieved Source AUC 0.6248 / Target AUC 0.5712; Conv-VAE 0.6297 / 0.5711",
                "Pump section 01 exhibited 100% target FPR across models due to full-spectrum domain shift"
            ],
            "problems_encountered": [
                "Severe domain-shift degradation on target recordings with scarce adaptation samples (n=3)",
                "Later Phase G11 audit revealed unstratified validation splits in intermediate G5/G6 runs and Gamma MLE threshold instability on patch vs clip scores",
                "F:\\ drive was temporarily unmounted during Phase G11 remediation on 2026-11-29 (now remounted and readable)"
            ],
            "decisions_made": ["Freeze the 20 baseline DL checkpoints and preserve ADVISOR_WEEKLY_RESEARCH_PROGRESS.txt", "Compare DL models against non-neural Fourier and spectral baselines"],
            "decision_reasons": "Before proposing deeper neural architectures, it was necessary to test whether signal-processing features could match or outperform deep models under domain shift.",
            "supporting_evidence": [
                "F:\\Skripsi\\dcase2021_task2_baseline_ae\\README.md",
                "F:\\Skripsi\\dcase2021_task2_baseline_ae\\ADVISOR_WEEKLY_RESEARCH_PROGRESS.txt",
                "F:\\Skripsi\\dcase2021_task2_baseline_ae\\experiment_results\\reports\\autoencoder_domain_shift_summary.csv"
            ],
            "related_documents": ["classical_baselines_audit.md", "G11_MASTER_REMEDIATION_REPORT.md"],
            "related_experiments": ["HIST_PHASE_A_MIMII_DL"],
            "remaining_limitations": ["Phase G11 Task 4 post-threshold evaluation & Tasks 7-8 remained unfinished after the earlier unmount event", "Threshold sensitivity to overall audio RMS amplitude"],
            "status": "historical_archived"
        },
        {
            "id": "stage_02_fourier_spectral",
            "sequence_order": 2,
            "phase_code": "Phase B",
            "title": "Fourier Transform & Spectral Mahalanobis Investigation",
            "period_label": "Historical phase B (exact date not established)",
            "is_historical_reconstructed": 1,
            "objective": "Determine whether classical FFT band-energy and spectral covariance features outperform or match deep autoencoders on MIMII DUE.",
            "scientific_question": "Are complex multi-million-parameter neural networks strictly necessary for acoustic domain-shift anomaly detection, or do classical Fourier/Mahalanobis methods achieve competitive performance?",
            "work_performed": "Implemented isolated classical_baselines module: Baseline A1 (FFT 16 log band energies + max Z-score) and Baseline A2 (34 spectral features + Ledoit-Wolf regularized Mahalanobis distance). Conducted 2x2 factorial confounder study (M1-M4: per-section vs pooled, source_only vs source+target3), fixed a 4-element composite-key hash collision in bootstrap testing, and ran Phase G11 RMS/gain ablation controls.",
            "methods_investigated": ["FFT Band-Energy Detector (16 log bands, Hann PSD)", "34-dim Spectral Features + Ledoit-Wolf Mahalanobis", "Controlled M1-M4 Factorial Protocol", "Unit-RMS Normalization Controls"],
            "key_results": [
                "Per-section Mahalanobis (M1) reached Target AUC 0.6244 vs pooled M4 Target AUC 0.5675 (training granularity confounder accounted for -0.0569 drop)",
                "In the historical pooled comparison, no significant target-AUC difference was detected between Mahalanobis and MobileNetV2/LeNet/Conv-VAE (raw p > 0.60); this does not establish equivalence. Dense AE outperformed M4 (+0.0357, Holm p < 0.0001). Temporal resolution was a proposed explanation, not an isolated causal result. Mahalanobis fits distribution parameters despite having no neural-network weights.",
                "Phase G11 amplitude controls revealed a 2-feature (rms_mean, rms_std) detector reached hmean60 0.6230, and unit-RMS normalization reduced Pump 01 target FPR from 1.000 to 0.13-0.21"
            ],
            "problems_encountered": [
                "Initial apparent superiority of Mahalanobis was confounded by per-section vs per-machine training pooling",
                "Filename-only dictionary indexing caused a bootstrap hash collision (1,413 vs 6,221 files) prior to composite-key correction",
                "Unnormalized band energies retained global RMS gain sensitivity"
            ],
            "decisions_made": ["Decompose performance differences into granularity, temporal resolution, and amplitude confounders", "Document all 9 audit discrepancies transparently in validation_audit_final.md and G11_MASTER_REMEDIATION_REPORT.md"],
            "decision_reasons": "Scientific rigor required falsifying inflated claims via confounder-matched experiments and amplitude controls.",
            "supporting_evidence": [
                "C:\\Users\\GabrielBatavia\\Documents\\AI_Research\\DOKUMENTASI_LENGKAP_RISET.md",
                "C:\\Users\\GabrielBatavia\\Documents\\AI_Research\\classical_baselines\\results\\validation_audit_final.md",
                "C:\\Users\\GabrielBatavia\\Documents\\AI_Research\\phase_g11_remediation\\G11_MASTER_REMEDIATION_REPORT.md"
            ],
            "related_documents": ["DOKUMENTASI_LENGKAP_RISET.md", "scientific_validation_report.md"],
            "related_experiments": ["HIST_PHASE_B_CLASSICAL_AUDIO"],
            "remaining_limitations": ["Recording-session acquisition gain metadata unavailable in MIMII DUE dev_data", "Evaluation sections 03-05 remained blinded"],
            "status": "historical_archived"
        },
        {
            "id": "stage_03_supervisor_transition",
            "sequence_order": 3,
            "phase_code": "Phase C",
            "title": "Supervisor Guidance & Transition to Industrial Computer Vision",
            "period_label": "Historical transition (ordering established; exact date not established)",
            "is_historical_reconstructed": 1,
            "objective": "Realign thesis modality with university laboratory roadmap and establish feasible undergraduate scope.",
            "scientific_question": "How should the domain-shift anomaly detection research be framed within industrial computer vision to satisfy laboratory direction and S1 thesis feasibility?",
            "work_performed": "Following supervisor evaluation, the research transitioned from acoustic anomaly detection (MIMII DUE) to visual industrial anomaly detection under domain shift. Supervisor requirements mandated: visual alignment with lab roadmap, bounded S1 scope (1-3 object categories), visually distinguishable defects, and reproducible baseline evidence.",
            "methods_investigated": ["PatchCore (Roth et al., CVPR 2022)", "Visual domain-shift inspection (illumination & geometry)"],
            "key_results": [
                "Formal decision to pivot modality from 1D industrial audio to 2D industrial visual inspection",
                "Preserved complete acoustic research archive untouched for longitudinal thesis provenance"
            ],
            "problems_encountered": ["Need to match laboratory computer vision focus without losing scientific insights on domain shift and threshold calibration"],
            "decisions_made": ["Transition active thesis direction to visual industrial anomaly detection using memory-bank methods (PatchCore)"],
            "decision_reasons": "Aligns thesis with laboratory computer vision roadmap while carrying forward strict zero-leakage and calibration discipline learned in Phases A-B.",
            "supporting_evidence": [
                "F:\\SkripsiIndo\\casting_product_anomaly_detection\\docs\\RESEARCH_MASTER_DOCUMENT_ID.md",
                "F:\\SkripsiIndo\\casting_product_anomaly_detection\\docs\\RESEARCH_DECISION_LOG.md"
            ],
            "related_documents": ["RESEARCH_MASTER_DOCUMENT_ID.md", "RESEARCH_DECISION_LOG.md"],
            "related_experiments": [],
            "remaining_limitations": ["Initial visual pilot scope still needed narrowing after MVTec AD 2 exploration"],
            "status": "historical_archived"
        },
        {
            "id": "stage_04_mvtec_ad2_pilot",
            "sequence_order": 4,
            "phase_code": "Phase D",
            "title": "Preliminary Visual Anomaly Detection on MVTec AD 2 (sheet_metal)",
            "period_label": "Historical phase D (see dated source reports)",
            "is_historical_reconstructed": 1,
            "objective": "Investigate aspect-ratio geometry distortion and synthetic illumination shifts on high-resolution MVTec AD 2 sheet_metal.",
            "scientific_question": "How do square resizing distortion (4:1 to 1:1) and synthetic lighting shifts interact with PatchCore image/pixel anomaly detection?",
            "work_performed": "Built visual_patchcore_illumination pipeline with 18 passing unit tests, AU-PRO validation, and executed a 2x2 matched-pixel-budget factorial experiment (Aspect Ratio 1:1 vs 4:1 x Pixel Budget 65,536 vs 262,144 across 3 seeds on 114 sheet_metal test images: 24 normal, 90 anomalous) with Two-Way ANOVA and Spatial Illumination Augmentation comparison.",
            "methods_investigated": ["PatchCore (WideResNet50-2, b=9 density reweighting)", "Matched-pixel-budget 2x2 Factorial Design", "Two-Way ANOVA decomposition", "Spatial gradient illumination augmentation", "AU-PRO@0.05 localization metric"],
            "key_results": [
                "Preserving 4:1 aspect ratio at 1024x256 achieved Image AUROC 0.8869 +/- 0.0119 and AU-PRO@0.05 0.3068 +/- 0.0059 vs squashed 256x256 AUROC 0.7863 / AU-PRO 0.0779",
                "Two-Way ANOVA showed Aspect Ratio explained 92.31% of Pixel AUROC variance, while Interaction (A x B) explained 51.19% of Image AUROC variance",
                "Spatial gradient augmentation reduced inter-seed Recall SD from +/-8.63% to +/-0.64% at 1024x256, though it did not raise mean Image AUROC (0.8812 vs 0.8869)",
                "Corrected prior verbal claim that aspect ratio alone explained >90% of overall improvement"
            ],
            "problems_encountered": [
                "Scope assessed as too broad/complex for an S1 undergraduate timeline (multi-factor geometry + illumination + localization + augmentation)",
                "test_public evaluations classified as exploratory pilot evidence requiring an untouched confirmatory category",
                "Digital PIL/gradient shifts did not establish real physical illumination robustness"
            ],
            "decisions_made": ["Freeze MVTec AD 2 exploratory pilot outputs in F:\\SkripsiIndo\\experiments\\visual_patchcore_illumination and docs/", "Narrow S1 thesis scope per supervisor feedback to a single, visually clear industrial object category"],
            "decision_reasons": "Supervisor advised simplifying the undergraduate scope to one isolated object category where defects are visually obvious and baseline experiments can be rigorously verified.",
            "supporting_evidence": [
                "F:\\SkripsiIndo\\README.md",
                "F:\\SkripsiIndo\\docs\\reports\\PRE_SUPERVISOR_RESEARCH_REVIEW_ID.md",
                "F:\\SkripsiIndo\\docs\\results\\VERIFIED_RESULTS_TABLE.csv"
            ],
            "related_documents": ["PRE_SUPERVISOR_RESEARCH_REVIEW_ID.md", "ASPECT_RATIO_ILLUMINATION_ABLATION_ID.md"],
            "related_experiments": ["HIST_PHASE_D_MVTEC_FACTORIAL"],
            "remaining_limitations": ["Exploratory test_public status", "High aspect ratio (4:1) confounded simultaneous resolution and lighting hypotheses"],
            "status": "historical_archived"
        },
        {
            "id": "stage_05_casting_selection",
            "sequence_order": 5,
            "phase_code": "Phase E",
            "title": "Dataset Selection: Casting Product Image Data (casting_512x512)",
            "period_label": "30 November 2026",
            "is_historical_reconstructed": 1,
            "objective": "Select a single-category industrial dataset meeting supervisor criteria for visual inspection and normal-only modeling.",
            "scientific_question": "Does the Kaggle Casting Product dataset satisfy single-category focus, visual defect clarity, and split integrity?",
            "work_performed": "Evaluated candidates (KolektorSDD2, AeBAD-S, MVTec Metal Nut, Casting Product). Acquired Ravirajsinh Dabhi's Casting Product dataset v2 via kagglehub (99.77 MB archive). Excluded casting_data (7,348 augmented 300x300 images) and selected unaugmented casting_512x512 (1,300 images: 519 ok_front, 781 def_front).",
            "methods_investigated": ["Collection audit (casting_512x512 vs casting_data)", "License inspection"],
            "key_results": [
                "1,300 valid 512x512 RGB images (verified R=G=B identical channels, zero decoding failures)",
                "Excluded casting_data due to 64 exact duplicate groups across predefined train/test folders"
            ],
            "problems_encountered": [
                "No physical component serial IDs, camera/batch metadata, or pixel-level defect segmentation masks in Kaggle source",
                "Initial docs listed CC BY-NC 4.0 while Kaggle API established CC BY-NC-ND 4.0 (NoDerivatives)"
            ],
            "decisions_made": ["Use casting_512x512 exclusively and isolate casting_data", "Adopt strict CC BY-NC-ND 4.0 local-only non-redistribution compliance"],
            "decision_reasons": "Prevents augmented train-test duplicate leakage while preserving 512x512 resolution.",
            "supporting_evidence": ["data/manifests/download_manifest.json", "outputs/audit002/kaggle_metadata_evidence.json"],
            "related_documents": ["DATASET_SOURCE.md", "DATASET_LICENSE.md", "RESEARCH_DECISION_LOG.md"],
            "related_experiments": [],
            "remaining_limitations": ["1,300 images != 1,300 confirmed unique physical impellers", "No ground-truth pixel defect masks"],
            "status": "completed_verified_with_limitations"
        },
        {
            "id": "stage_06_dataset_integrity_split",
            "sequence_order": 6,
            "phase_code": "Phase E",
            "title": "Dataset Audit & Deterministic Normal-Only Splitting",
            "period_label": "30 November 2026",
            "is_historical_reconstructed": 1,
            "objective": "Verify image integrity, check duplicate hashes across 8,648 raw images, and build a deterministic normal-only split.",
            "scientific_question": "Are there exact duplicates or split overlaps inside casting_512x512, and how can normal calibration be separated cleanly from testing?",
            "work_performed": "Ran audit_dataset.py across 8,648 images and create_splits.py with seed 42: Train = 350 normal, Validation = 80 normal, Test = 89 normal + 781 defective (870 total). Verified zero exact SHA-256 or decoded-pixel duplicates in casting_512x512.",
            "methods_investigated": ["SHA-256 & decoded pixel hash deduplication", "pHash screening (dH <= 4)", "Deterministic seed=42 splitting"],
            "key_results": [
                "0 exact file or pixel duplicates within casting_512x512",
                "0 cross-split overlap between train (350), validation (80), and test (870)",
                "350/80/89 allocation chosen practically to retain an independent normal validation set"
            ],
            "problems_encountered": ["Practical 350/80/89 allocation leaves only 89 normal test images (wide FPR binomial uncertainty) and lacks statistical power justification"],
            "decisions_made": ["Separate 80 validation normal images strictly for P95 threshold calibration; prohibit test-label threshold tuning"],
            "decision_reasons": "Reflects open-world industrial inspection where defective test examples cannot tune operational thresholds.",
            "supporting_evidence": ["data/splits/split_verification.json", "outputs/data_audit/dataset_statistics.json"],
            "related_documents": ["DATASET_AUDIT_REPORT.md", "RESEARCH_DECISION_LOG.md"],
            "related_experiments": ["EXP001"],
            "remaining_limitations": ["pHash screening later revealed 772 near-duplicate candidate pairs (addressed in AUDIT002)"],
            "status": "completed_verified_with_limitations"
        },
        {
            "id": "stage_07_exp001",
            "sequence_order": 7,
            "phase_code": "Phase E",
            "title": "EXP001 — Simplified PatchCore Baseline Execution",
            "period_label": "30 November 2026",
            "is_historical_reconstructed": 1,
            "objective": "Establish and verify a clean baseline detector on unperturbed casting_512x512 images.",
            "scientific_question": "What baseline discrimination and threshold-calibrated performance does Simplified PatchCore achieve on unperturbed casting impeller images?",
            "work_performed": "Built memory bank from 350 training normal images (WideResNet50-2 IMAGENET1K_V1, layer2+layer3, 256x256 input, 32x32 grid, 358,400 raw 1536-d descriptors -> 5,000 coreset vectors via 128-d JL projection). Calibrated P95 threshold on 80 validation normals (tau = 2.36771 / 2.3677060485) and evaluated all 870 test images.",
            "methods_investigated": ["Simplified PatchCore (3x3 AvgPool2d on concatenated layer2+layer3, K=5000, exact 1-NN L2, max patch score)"],
            "key_results": [
                "Image AUROC: 0.997338 (saved 0.99734), Average Precision: 0.999701 (saved 0.99970)",
                "Confusion matrix at tau=2.36771: TN=79, FP=10, FN=6, TP=775 (Accuracy 98.16%, Balanced Accuracy 94.00%, FPR 11.24%, FNR 0.77%)"
            ],
            "problems_encountered": [
                "Early EXP001 report normalized heatmaps per-image, overstated coreset ratio as 10% (actual 1.395%), and claimed P95 guaranteed ~5% unseen FPR",
                "Test set contains 89.77% defective images, inflating precision/F1/AP relative to low-prevalence factory scenarios"
            ],
            "decisions_made": ["Freeze EXP001 artifacts and verify independently in AUDIT002 before advancing"],
            "decision_reasons": "Preserve unmodified historical baseline while auditing code, data, and reproducibility.",
            "supporting_evidence": ["experiments/001_patchcore_baseline/metrics.json", "experiments/001_patchcore_baseline/predictions.csv"],
            "related_documents": ["EXPERIMENT_LOG.md", "EVIDENCE_MANIFEST.md"],
            "related_experiments": ["EXP001"],
            "remaining_limitations": ["10/89 normal FP yields wide Wilson 95% CI [6.22%, 19.46%]", "Prevalence bias (89.77% defective)"],
            "status": "reviewed"
        },
        {
            "id": "stage_08_audit002",
            "sequence_order": 8,
            "phase_code": "Phase E",
            "title": "AUDIT002 — Reproducibility, Near-Duplicate Screening & Heatmap Scale Audit",
            "period_label": "30 November 2026",
            "is_historical_reconstructed": 1,
            "objective": "Verify EXP001 numerical correctness, checkpoint reproducibility, candidate similarity pairs, license, and heatmap normalization.",
            "scientific_question": "Are EXP001 metrics bitwise reproducible, free of exact leakage, and accurately described in methodology documentation?",
            "work_performed": "Locked 21 EXP001 hashes; verified 1,300 RGB images have max_interchannel_pixel_diff=0; ran Reproduction A (0 flips, max diff 4.997e-6) and Reproduction B (fresh memory bank bitwise identical, max diff 0.0); screened 844,350 image pairs finding 772 pHash<=4 candidates (15 strong train-test normal candidates); froze shared validation heatmap scale [1.17, 3.79]; queried Kaggle API for CC BY-NC-ND 4.0.",
            "methods_investigated": ["Bitwise memory bank re-fit", "Multi-metric similarity review (pHash, rotated SSIM, MAE, cosine)", "Frozen validation heatmap scaling"],
            "key_results": [
                "Memory bank [5000, 1536] reproduced bitwise (digest aeeb755b...881cc31)",
                "Retracted 'guaranteed zero leakage' claim; replaced with 'no detected exact-duplicate leakage'",
                "Reclassified implementation formally as Simplified PatchCore (K=5000 -> 1.395% effective ratio, pure 1-NN L2)"
            ],
            "problems_encountered": [
                "Independent review later noted AUDIT002 provenance guard only checked 5 metadata fields rather than full tensor digest, and official PatchCore uses patchification + adaptive_avg_pool1d rather than interpolate+AvgPool2d"
            ],
            "decisions_made": ["Adopt Simplified PatchCore terminology", "Freeze shared heatmap scale [1.17, 3.79]", "Prohibit dataset image redistribution per CC BY-NC-ND 4.0"],
            "decision_reasons": "Ensures methodological honesty and fair cross-image visual comparison.",
            "supporting_evidence": ["outputs/audit002/AUDIT002_FINAL_REPORT_ID.md", "experiments/002_baseline_reproduction/reproduction_b/reproB_summary.json"],
            "related_documents": ["DATA_LEAKAGE_REVIEW_ID.md", "PATCHCORE_IMPLEMENTATION_AUDIT_ID.md", "HEATMAP_VISUALIZATION_REPORT_ID.md"],
            "related_experiments": ["AUDIT002"],
            "remaining_limitations": ["15 strong train-test normal candidates remain unresolved without physical serial IDs", "pHash<=4 gate limits rotation recall"],
            "status": "reviewed"
        },
        {
            "id": "stage_09_exp002",
            "sequence_order": 9,
            "phase_code": "Phase E",
            "title": "EXP002 — Photometric Characteristics & Confounder Investigation",
            "period_label": "30 November 2026",
            "is_historical_reconstructed": 1,
            "objective": "Investigate class-wise brightness/contrast differences and their association with Simplified PatchCore scores.",
            "scientific_question": "Do normal and defective casting images differ photometrically, and do intensity/contrast statistics correlate with anomaly scores?",
            "work_performed": "Extracted 26 photometric features across all 1,300 images using training-normal median Otsu threshold (116.0/255). Evaluated 4 simple photometric diagnostic baselines and computed pooled vs within-class Pearson/Spearman correlations.",
            "methods_investigated": ["Welch t-tests & Mann-Whitney U (Holm-corrected)", "4 photometric diagnostic baselines", "Within-class Simpson's paradox correlation analysis"],
            "key_results": [
                "Normal images are brighter on average (148.953 +/- 9.064) than defective images (138.557 +/- 8.568; Cohen's d = 1.186)",
                "Exploratory -mean_intensity diagnostic achieved AUROC 0.81925 but failed operationally at Val P95 (FNR 86.68%, Balanced Accuracy 56.10%)",
                "Within both strata separately, contrast (std_intensity) correlated positively with PatchCore score (r=+0.4256 normal, r=+0.4139 defective), reversing the pooled negative correlation (-0.1242)"
            ],
            "problems_encountered": [
                "Reviewer proved fg_mask (gray >= 116) captured 99.57% of corner background pixels and excluded dark impeller cavities",
                "Cannot isolate acquisition-batch bias from defect morphology/surface properties without camera metadata",
                "Correlations in EXP002 were not multiple-testing corrected"
            ],
            "decisions_made": ["Treat EXP002 as exploratory diagnostic motivation for paired photometric intervention (EXP003)", "Reinterpret fg_mean strictly as high-intensity pixel subset >= 116"],
            "decision_reasons": "Observational correlations cannot prove causal sensitivity; paired transformations on identical source images are required.",
            "supporting_evidence": ["experiments/003_photometric_bias_analysis/EXP002_REPORT_ID.md", "experiments/003_photometric_bias_analysis/statistical_tests.csv"],
            "related_documents": ["EXP002_REPORT_ID.md", "RESEARCH_DECISION_LOG_02.md"],
            "related_experiments": ["EXP002"],
            "remaining_limitations": ["Exploratory status on previously inspected test set", "No physical object ROI segmentation or batch metadata"],
            "status": "reviewed"
        },
        {
            "id": "stage_10_exp003",
            "sequence_order": 10,
            "phase_code": "Phase E",
            "title": "EXP003 — Controlled Synthetic Photometric Stress Testing",
            "period_label": "30 November 2026",
            "is_historical_reconstructed": 1,
            "objective": "Measure ranking stability, fixed-threshold decision transfer, and paired score shifts across controlled synthetic brightness, gamma, and contrast perturbations.",
            "scientific_question": "How do Simplified PatchCore anomaly scores, AUROC, and fixed P95 FPR/FNR respond when identical source images undergo synthetic photometric transformations?",
            "work_performed": "Verified preprocessing identity via smoke_test_exp003.py (PIL Bilinear path chosen; 0.0 diff on reference_1.00). Evaluated 870 frozen test images across 15 unique conditions (13,050 inferences) with frozen EXP001 memory bank and tau=2.367706. Computed 2,000 paired bootstrap CIs, Wilcoxon/McNemar Holm-adjusted tests, and saved 8 .npz raw/smoothed anomaly maps.",
            "methods_investigated": ["Paired synthetic photometric transforms (Brightness 0.60..1.40, Gamma 0.70..1.40, Contrast 0.70..1.30)", "Paired stratified bootstrap", "Wilcoxon signed-rank & exact McNemar tests"],
            "key_results": [
                "Brightness 0.60 preserved AUROC (0.99623) while FPR jumped from 11.24% (10/89) to 43.82% (39/89; +32.58 pp)",
                "Brightness 1.10 / 1.25 / 1.40 degraded AUROC to 0.87357 / 0.49320 / 0.42535 with FPR 49.44% / 100.00% / 100.00%",
                "Contrast 1.15 / 1.30 yielded AUROC 0.95098 / 0.86799 while FPR jumped to 80.90% / 100.00%",
                "Contrast 0.85 yielded AUROC 0.99842 and FPR 3.37% (exploratory; Holm McNemar p=0.125)",
                "FNR remained <= 0.90% across all 15 conditions, including 0.00% during all-positive collapse (balanced accuracy 50%)"
            ],
            "problems_encountered": [
                "Directory prefix '004_' caused potential confusion with EXP004 (strictly canonical EXP003)",
                "Bootstrap CSV point_estimate stored bootstrap mean rather than observed delta (e.g. 0.32520 vs 0.3258427)",
                "Transform families were not severity-matched, and synthetic JPEG transforms do not model physical factory illumination"
            ],
            "decisions_made": ["Defer any mitigation experiments (EXP004) until supervisor review and strict non-leaky validation design"],
            "decision_reasons": "Prevent test-driven overfitting on the already-inspected 870-image test set.",
            "supporting_evidence": ["experiments/004_illumination_shift_stress_test/condition_metrics.csv", "experiments/004_illumination_shift_stress_test/per_image_predictions.csv"],
            "related_documents": ["EXP003_REPORT_ID.md", "EXPERIMENT_LOG_02.md"],
            "related_experiments": ["EXP003"],
            "remaining_limitations": ["Exploratory test set", "Unseparated clipping vs mean vs contrast vs quantization effects", "Only 8 raw .npz maps stored"],
            "status": "reviewed"
        },
        {
            "id": "stage_11_independent_review",
            "sequence_order": 11,
            "phase_code": "Phase E",
            "title": "Independent Scientific Review & Claim Verification",
            "period_label": "30 November – 1 December 2026",
            "is_historical_reconstructed": 1,
            "objective": "Independently audit code, raw images, CSVs, checkpoints, statistics, and primary literature from EXP001 through EXP003.",
            "scientific_question": "Which quantitative findings, causal explanations, and methodological claims are supported by the evidence, and what must be corrected before supervisor meetings and final defense?",
            "work_performed": "Decoded and hashed all 1,300 raw images; ran 6-image pipeline fixture checks; recomputed baseline and condition metrics across 13,050 rows; reconstructed candidate similarity graphs; produced 40 findings, 60 claim verdicts, 8 secondary insights (I1-I8), 25 defense Q&As, and a literature gap review.",
            "methods_investigated": ["Independent recomputation", "Connected-component graph sensitivity", "Fixture provenance & operator-order tests", "Primary literature verification"],
            "key_results": [
                "0 critical findings invalidating main experimental numbers (AUROC 0.997338, 13,050 EXP003 rows verified)",
                "40 findings: 14 MAJOR, 16 MODERATE, 3 MINOR, 2 INFORMATIONAL, 5 POSITIVE FINDING",
                "Established 8 key secondary insights (e.g. candidate exclusion mainly affects FPR 11.24% -> 13.51%; 83/89 normals rejected at least once; all-positive collapse hides behind F1=94.61%)",
                "Refined research framing: empirical characterization of score & fixed-threshold stability under synthetic photometric perturbations"
            ],
            "problems_encountered": [
                "Several central causal narratives ('two distinct underlying mechanisms', 'clipping as primary cause', 'acquisition bias', 'foreground isolation', 'factory domain generalization') rated NOT ESTABLISHED"
            ],
            "decisions_made": ["Incorporate all reviewer corrections into Lab knowledge base while preserving immutable reviewer verdicts"],
            "decision_reasons": "Scientific integrity requires separating established measurements from unisolated hypotheses.",
            "supporting_evidence": ["independent_review/reports/INDEPENDENT_SCIENTIFIC_REVIEW_ID.md", "independent_review/reports/FINDINGS_REGISTER.csv", "independent_review/reports/CLAIM_VERIFICATION_MATRIX.csv"],
            "related_documents": ["THESIS_READINESS_ASSESSMENT_ID.md", "SCIENTIFIC_INSIGHTS_ID.md", "RESEARCH_GAP_REVIEW_ID.md"],
            "related_experiments": ["REVIEW001"],
            "remaining_limitations": ["Missing component serial IDs, acquisition metadata, expert defect-label validation, and untouched confirmatory evaluation"],
            "status": "reviewed"
        },
        {
            "id": "stage_12_current_status",
            "sequence_order": 12,
            "phase_code": "Phase E (Current)",
            "title": "Research Status at Migration & Pre-Supervisor Readiness",
            "period_label": "Source synthesis as of 1 December 2026",
            "is_historical_reconstructed": 1,
            "objective": "Consolidate verified evidence, corrected claims, and open governance decisions in Lab ahead of formal supervisor consultation.",
            "scientific_question": "Should the thesis proceed as a tightly bounded empirical characterization study, or what controls/confirmatory design are required if EXP004 mitigation is pursued?",
            "work_performed": "Consolidated source-backed research history, verified metric records and reviewer corrections for a draft supervisor briefing. Software delivery evidence is tracked separately in Lab's implementation and test reports.",
            "methods_investigated": ["Interactive evidence verification", "Human-in-the-loop scientific decision governance"],
            "key_results": [
                "Preliminary supervisor presentation ready with corrected framing",
                "Formal proposal conditionally viable upon scope narrowing and literature corrections",
                "EXP004 remains strictly unauthorized pending human researcher and supervisor decision"
            ],
            "problems_encountered": ["Pending decisions on thesis framing, confirmatory holdout strategy, and whether EXP004 is needed for S1 completion"],
            "decisions_made": ["Awaiting human researcher and supervisor sign-off via Lab Research Decisions & Supervisor Meeting modules"],
            "decision_reasons": "Research direction and future experiments require explicit human authorization.",
            "supporting_evidence": ["independent_review/reports/THESIS_READINESS_ASSESSMENT_ID.md"],
            "related_documents": ["THESIS_READINESS_ASSESSMENT_ID.md", "REVIEWER_QUESTIONS_AND_ANSWERS_ID.md"],
            "related_experiments": ["EXP001", "AUDIT002", "EXP002", "EXP003", "REVIEW001"],
            "remaining_limitations": ["EXP004 not authorized", "Final thesis conclusions require claim revisions"],
            "status": "active_awaiting_decision"
        },
    ]


def get_theory_concepts() -> List[Dict[str, Any]]:
    return [
        {
            "id": "theory_normal_only",
            "slug": "normal-only-learning",
            "title": "Normal-Only (One-Class) Anomaly Detection",
            "category": "Foundations",
            "sort_order": 1,
            "level1_conceptual": "Industrial inspection rarely has balanced examples of every possible manufacturing defect. Under normal-only learning, the detector builds its reference model exclusively from defect-free ('ok_front') images so it can flag unexpected deviations at test time without prior defect supervision. Note: in this project, the feature extractor backbone itself was pretrained with supervised ImageNet-1K labels; 'normal-only' applies specifically to memory-bank fitting (350 normal images) and threshold calibration (80 normal images).",
            "level2_mathematical": "Let $\\mathcal{D}_{\\text{train}} = \\{x_i \\mid y_i = 0\\}_{i=1}^{350}$ and $\\mathcal{D}_{\\text{val}} = \\{x_v \\mid y_v = 0\\}_{v=1}^{80}$. The reference memory bank $\\mathcal{M}$ and operational threshold $\\tau$ are estimated strictly without defective samples ($y=1$) and without accessing $\\mathcal{D}_{\\text{test}}$.",
            "level3_implementation": "Enforced via `data/splits/train.csv` (350 normal, 0 defective) and `validation.csv` (80 normal, 0 defective), verified in `data/splits/split_verification.json` (`train_is_strictly_normal_only: true`, `val_is_strictly_normal_only: true`) and consumed by `scripts/run_baseline_experiment.py`.",
            "equations_json": ["\\mathcal{D}_{\\text{train}} = \\{x_i \\in \\mathcal{X} \\mid y_i = 0\\}_{i=1}^{350}"],
            "code_references_json": [
                {"root_id": "casting_active", "path": "scripts/create_splits.py", "symbol": "create_splits"},
                {"root_id": "casting_active", "path": "scripts/run_baseline_experiment.py", "symbol": "run_baseline"}
            ],
            "limitations_note": "Reviewer clarification (C02/Q05): Pretrained ImageNet-1K backbone weights encode supervised natural-image features; normal-only refers to target dataset fitting and calibration."
        },
        {
            "id": "theory_simplified_patchcore",
            "slug": "simplified-patchcore-feature-construction",
            "title": "Simplified PatchCore vs. Official Paper & Repository",
            "category": "Architecture",
            "sort_order": 2,
            "level1_conceptual": "PatchCore combines mid-level CNN feature maps (capturing fine edges/textures and broader local structure) into patch descriptors, subsamples them into a compact memory bank, and scores new images by distance to the nearest stored normal patches. Crucially, the local implementation in this thesis is 'Simplified PatchCore' and is NOT functionally identical to Roth et al. (CVPR 2022) or amazon-science/patchcore-inspection.",
            "level2_mathematical": "On input $x \\in \\mathbb{R}^{3 \\times 256 \\times 256}$, frozen WideResNet50-2 extracts $\\phi_2(x) \\in \\mathbb{R}^{512 \\times 32 \\times 32}$ (total stride 8) and $\\phi_3(x) \\in \\mathbb{R}^{1024 \\times 16 \\times 16}$ (total stride 16). Locally, $\\phi_3$ is bilinearly upsampled to $32 \\times 32$, concatenated with $\\phi_2$ into $[1536, 32, 32]$, and pooled via `nn.AvgPool2d(3, stride=1, padding=1)` (`count_include_pad=True`). Note: earlier Indonesian docs wrote $H_l = H/2^l$, which is inaccurate when $l$ denotes PyTorch `layer2`/`layer3`.",
            "level3_implementation": "Implemented in `src/models/patchcore.py:73-98` (`extract_patch_features`). Differs materially from official `amazon-science/patchcore-inspection` (`independent_review/literature/patchcore_official.py`, `patchcore_common.py`), which performs per-layer `unfold` patchification, spatial alignment, and `MeanMapper`/`Aggregator` via `adaptive_avg_pool1d` rather than spatial interpolation followed by `AvgPool2d`.",
            "equations_json": [
                "\\Phi_{\\text{local}}(x) = \\text{AvgPool}_{3\\times 3}\\big([\\phi_2(x) \\mathbin{\\|} \\text{Bilinear}_{32\\times 32}(\\phi_3(x))]\\big) \\in \\mathbb{R}^{1536 \\times 32 \\times 32}"
            ],
            "code_references_json": [
                {"root_id": "casting_active", "path": "src/models/patchcore.py", "symbol": "PatchCore.extract_patch_features (lines 73-98)"},
                {"root_id": "casting_active", "path": "independent_review/literature/patchcore_official.py", "symbol": "Official PatchCore"},
                {"root_id": "casting_active", "path": "independent_review/literature/patchcore_common.py", "symbol": "MeanMapper / Aggregator"}
            ],
            "limitations_note": "Reviewer Finding F02 & F24: Operator ordering differs even in interior pixels; photometric sensitivity cannot be generalized blindly to official PatchCore."
        },
        {
            "id": "theory_coreset",
            "slug": "coreset-subsampling-memory-bank",
            "title": "Coreset Selection & Effective Memory Bank Capacity",
            "category": "Architecture",
            "sort_order": 3,
            "level1_conceptual": "Storing every patch from 350 training images produces 358,400 vectors of 1,536 dimensions. Coreset selection picks a compact representative subset (K = 5,000 vectors) using iterative farthest-first selection in a 128-dimensional random projection space so nearest-neighbor queries remain fast.",
            "level2_mathematical": "Given $N = 358{,}400$ training descriptors $F \\in \\mathbb{R}^{N \\times 1536}$, project via $R \\sim \\mathcal{N}(0, 1/128)^{1536 \\times 128}$ to $P = FR$, then greedily select $K = 5{,}000$ indices maximizing minimum Euclidean distance in $\\mathbb{R}^{128}$, returning the original 1,536-d vectors $\\mathcal{M} \\in \\mathbb{R}^{5000 \\times 1536}$. Effective sampling ratio is $5{,}000 / 358{,}400 \\approx 1.3951\\%$ (overriding `coreset_ratio=0.1`).",
            "level3_implementation": "Implemented in `src/models/patchcore.py:124-179` (`fit_memory_bank` and `_minimax_greedy_coreset`). Note: `target_capacity=5000` takes precedence over `coreset_ratio=0.1`. Also, `torch.randn` and `torch.randint` run on `self.device` (CUDA vs CPU affects projection RNG stream).",
            "equations_json": [
                "\\text{Effective Ratio} = \\frac{5000}{350 \\times 32 \\times 32} = \\frac{5000}{358400} \\approx 1.395089\\%"
            ],
            "code_references_json": [
                {"root_id": "casting_active", "path": "src/models/patchcore.py", "symbol": "PatchCore._minimax_greedy_coreset (lines 135-179)"}
            ],
            "limitations_note": "Reviewer Findings F23, F26, F28: Heuristic greedy k-center in 128-d projected space does NOT guarantee global k-center optimality or complete convex hull coverage, though all 5,000 stored historical bank vectors were verified unique."
        },
        {
            "id": "theory_nn_scoring_heatmaps",
            "slug": "nearest-neighbor-scoring-and-heatmaps",
            "title": "1-NN Euclidean Scoring & Anomaly Heatmaps",
            "category": "Inference & Scoring",
            "sort_order": 4,
            "level1_conceptual": "Each of the 1,024 patches (32x32) in a test image is compared against all 5,000 memory bank anchors using exact Euclidean distance. The image-level anomaly score is simply the single largest patch distance. Upsampling and Gaussian smoothing produce a 2D visualization heatmap, which highlights feature-distance responses rather than calibrated defect probabilities.",
            "level2_mathematical": "For each test patch $p_{h,w} \\in \\mathbb{R}^{1536}$, $d(p_{h,w}) = \\min_{m \\in \\mathcal{M}} \\|p_{h,w} - m\\|_2$ (`torch.cdist`, no softmax $b$-NN reweighting). Image score $S(x) = \\max_{h,w} d(p_{h,w})$. Heatmap $\\mathcal{A}(x) = G_{\\sigma=4}(\\text{Bilinear}_{256\\times 256}(d))$.",
            "level3_implementation": "Implemented in `src/models/patchcore.py:181-238` (`predict`). Note: Gaussian smoothing (`scipy.ndimage.gaussian_filter(..., sigma=4.0)`) occurs AFTER computing $S(x)$ from unsmoothed raw patches. Therefore, a positive image with $S(x) \\ge \\tau$ can have $\\max(\\mathcal{A}(x)) < \\tau$ (observed e.g. on `cast_ok_0_5728` under `brightness_0.60`: raw max 2.3994 vs smoothed max 2.2245). AUDIT002 froze colormap bounds at `[1.17, 3.79]` from 80 normal validation maps.",
            "equations_json": [
                "S(x) = \\max_{(h,w) \\in \\{0..31\\}^2} \\min_{m \\in \\mathcal{M}} \\|p_{h,w} - m\\|_2"
            ],
            "code_references_json": [
                {"root_id": "casting_active", "path": "src/models/patchcore.py", "symbol": "PatchCore.predict (lines 181-238)"},
                {"root_id": "casting_active", "path": "outputs/audit002/heatmap_scale_config.json", "symbol": "Frozen [1.17, 3.79]"}
            ],
            "limitations_note": "Reviewer Finding F25: Heatmaps are uncalibrated 256x256 smoothed feature-distance maps; without ground-truth defect segmentation masks, high visual contrast does not validate pixel-level defect localization."
        },
        {
            "id": "theory_threshold_calibration",
            "slug": "threshold-calibration-and-metrics",
            "title": "P95 Validation Thresholding, AUROC, AP & Class Imbalance",
            "category": "Evaluation & Statistics",
            "sort_order": 5,
            "level1_conceptual": "AUROC measures how well continuous scores separate normal from defective images across all possible thresholds, whereas operational deployment fixes a single threshold tau from validation data. High AUROC does not guarantee a stable fixed-threshold false positive rate (FPR), and low FNR can occur trivially when a model predicts every image as defective.",
            "level2_mathematical": "Threshold $\\tau = \\text{Percentile}_{95}(\\{S(x_v)\\}_{v=1}^{80}) = 2.3677060485$ using NumPy linear interpolation between order statistics $X_{(76)}$ and $X_{(77)}$. Under IID sampling, the tail exceedance probability of $X_{(k)}$ follows $\\text{Beta}(n+1-k, k)$, giving a beta-binomial predictive probability of $\\approx 6.03\\%-11.65\\%$ for observing $\\ge 10/89$ false alarms.",
            "level3_implementation": "Calibrated in `scripts/run_baseline_experiment.py` and verified in `independent_review/scripts/recalculate.py`. On the 870-image test set (89.77% defective), an all-positive trivial classifier achieves Accuracy 89.77% and F1 94.61% while Balanced Accuracy collapses to 50.00% and Specificity to 0.00%.",
            "equations_json": [
                "\\text{Balanced Accuracy} = \\frac{\\text{TPR} + \\text{TNR}}{2} = \\frac{(1 - \\text{FNR}) + (1 - \\text{FPR})}{2}"
            ],
            "code_references_json": [
                {"root_id": "casting_active", "path": "src/evaluation/metrics.py", "symbol": "compute_metrics"},
                {"root_id": "casting_active", "path": "independent_review/scripts/recalculate.py", "symbol": "recalculate_all"}
            ],
            "limitations_note": "Reviewer Findings F08, F15, F40: Validation P95 (n=80) does NOT guarantee 5% unseen FPR; bootstrap threshold 95% CI spans [2.32928, 2.48583]. Report FPR, FNR, Balanced Accuracy, denominators, and Wilson CIs."
        },
        {
            "id": "theory_photometric_stats",
            "slug": "synthetic-photometric-perturbations-and-paired-tests",
            "title": "Synthetic Photometric Perturbations & Paired Statistical Testing",
            "category": "Robustness & Statistics",
            "sort_order": 6,
            "level1_conceptual": "EXP003 applies controlled mathematical formulas to the 870 source JPEG images in memory before rounding to uint8 and resizing to 256x256. Because all 15 conditions evaluate the exact same 870 source images, paired statistical tests (Wilcoxon signed-rank, exact McNemar, paired stratified bootstrap) quantify change relative to the reference condition — while acknowledging that digital pixel scaling is not physical factory lighting.",
            "level2_mathematical": "On $I \\in [0,1]^{512\\times 512\\times 3}$: Brightness $\\text{clip}(\\alpha I, 0, 1)$, Gamma $I^\\gamma$ ($\\gamma < 1$ brightens), Contrast $\\text{clip}(\\mu + \\beta(I - \\mu), 0, 1)$ where $\\mu = \\text{mean}(I)$. Note that `clip_high` measures $\\text{mean}(\\text{raw} > 1.0)$ prior to uint8 quantization and PIL bilinear resize.",
            "level3_implementation": "Implemented in `scripts/run_exp003_illumination_shift.py:43-64` (`apply_illumination_shift`) and `288-297` (`FastShiftedDataset`). Note: ImageNet normalization `z_c = (I - mu_c)/sigma_c` applies channel-specific scaling even though raw RGB channels are equal (`R=G=B`). Also, `run_exp003_illumination_shift.py:577` wrote bootstrap mean into `point_estimate` rather than the observed delta.",
            "equations_json": [
                "I_{\\text{bright}} = \\text{clip}(\\alpha I, 0, 1), \\quad I_{\\text{gamma}} = I^{\\gamma}, \\quad I_{\\text{contrast}} = \\text{clip}(\\mu + \\beta(I - \\mu), 0, 1)"
            ],
            "code_references_json": [
                {"root_id": "casting_active", "path": "scripts/run_exp003_illumination_shift.py", "symbol": "apply_illumination_shift (lines 43-63)"}
            ],
            "limitations_note": "Reviewer Findings F05, F07, F16, F17, F19: Families are not severity-matched; clipping, mean, contrast, and quantization co-vary; 13,050 rows are 15 repeated conditions on 870 source images, not 13,050 independent samples."
        }
    ]


def get_methodology_stages() -> List[Dict[str, Any]]:
    return [
        {
            "id": "meth_01_acquisition_split",
            "stage_order": 1,
            "title": "1. Dataset Acquisition, Integrity Check & Normal-Only Split",
            "summary": "Acquire Kaggle Casting Product v2, exclude augmented casting_data (64 exact duplicate groups), verify 1,300 512x512 images (519 ok_front, 781 def_front), and split deterministically (seed=42) into Train=350 normal, Validation=80 normal, Test=89 normal + 781 defective.",
            "tensor_shapes": "Raw JPEG 512 x 512 x 3 (uint8, identical R=G=B channels)",
            "source_files_json": ["scripts/download_dataset.py", "scripts/audit_dataset.py", "scripts/create_splits.py", "scripts/audit002_part2_near_duplicates.py"],
            "config_refs_json": ["data/splits/split_config.json", "data/splits/split_verification.json"],
            "artifacts_json": ["data/manifests/dataset_manifest.csv", "outputs/audit002/near_duplicate_summary.json"],
            "theory_concept_ids_json": ["theory_normal_only"],
            "finding_ids_json": ["F09", "F10", "F15", "F20", "F22", "F33", "F37"],
            "limitations": "15 strong near-duplicate candidate pairs cross train-test; no physical component IDs or expert defect-label audit."
        },
        {
            "id": "meth_02_preprocessing",
            "stage_order": 2,
            "title": "2. Deterministic Photometric Perturbation (EXP003) & PIL Preprocessing",
            "summary": "In EXP003, source [0,1] float32 images undergo brightness/gamma/contrast transformation, clip to [0,1], round via np.round to uint8, then pass through PIL Bilinear Resize(256, 256) (no center crop), ToTensor(), and ImageNet Normalize.",
            "tensor_shapes": "[B, 3, 512, 512] uint8 -> [B, 3, 256, 256] float32 ImageNet-normalized",
            "source_files_json": ["src/dataset/dataset.py", "scripts/run_exp003_illumination_shift.py"],
            "config_refs_json": ["experiments/001_patchcore_baseline/config.yaml", "experiments/004_illumination_shift_stress_test/config.yaml"],
            "artifacts_json": ["experiments/004_illumination_shift_stress_test/smoke_test_exp003.json"],
            "theory_concept_ids_json": ["theory_photometric_stats"],
            "finding_ids_json": ["F16", "F17", "F18", "F19"],
            "limitations": "PIL Bilinear path matches EXP001 (0.0 diff on reference_1.00); OpenCV SSIM/MAE quality diagnostics are pre-quantization proxies."
        },
        {
            "id": "meth_03_feature_construction",
            "stage_order": 3,
            "title": "3. Frozen Backbone & Simplified Multi-Scale Feature Construction",
            "summary": "Frozen WideResNet50-2 (IMAGENET1K_V1, eval mode, no_grad) extracts layer2 [B, 512, 32, 32] (stride 8) and layer3 [B, 1024, 16, 16] (stride 16). Layer3 is bilinearly upsampled to 32x32, concatenated with layer2 ([B, 1536, 32, 32]), and aggregated via nn.AvgPool2d(3, stride=1, padding=1).",
            "tensor_shapes": "layer2: [B, 512, 32, 32]; layer3: [B, 1024, 16, 16] -> concatenated & pooled patches: [B, 1024, 1536]",
            "source_files_json": ["src/models/patchcore.py"],
            "config_refs_json": ["experiments/001_patchcore_baseline/config.yaml"],
            "artifacts_json": ["outputs/audit002/PATCHCORE_IMPLEMENTATION_AUDIT_ID.md"],
            "theory_concept_ids_json": ["theory_simplified_patchcore"],
            "finding_ids_json": ["F02", "F24"],
            "limitations": "Differs materially from official patchcore-inspection (unfold patchification + MeanMapper/Aggregator adaptive_avg_pool1d)."
        },
        {
            "id": "meth_04_coreset",
            "stage_order": 4,
            "title": "4. JL-Projected Greedy Farthest-First Coreset Memory Bank",
            "summary": "Concatenates 350 x 1024 = 358,400 raw training descriptors (1,536-d), projects them to 128-d via random Gaussian matrix, and selects K=5,000 vectors (1.395% effective ratio) via greedy farthest-first heuristic; stores the original 1,536-d vectors in memory_bank.",
            "tensor_shapes": "raw_memory: [358400, 1536] -> JL proj: [358400, 128] -> memory_bank: [5000, 1536]",
            "source_files_json": ["src/models/patchcore.py"],
            "config_refs_json": ["experiments/001_patchcore_baseline/config.yaml"],
            "artifacts_json": ["experiments/001_patchcore_baseline/checkpoints/patchcore_model.pt", "experiments/002_baseline_reproduction/reproduction_b/reproB_summary.json"],
            "theory_concept_ids_json": ["theory_coreset"],
            "finding_ids_json": ["F03", "F04", "F23", "F26", "F28"],
            "limitations": "Heuristic k-center in 128-d space does not guarantee global optimum or convex hull coverage; provenance guard checks metadata rather than enforcing full tensor digest on load."
        },
        {
            "id": "meth_05_scoring_calibration",
            "stage_order": 5,
            "title": "5. Exact 1-NN L2 Scoring, P95 Validation Threshold & Frozen Heatmap Scale",
            "summary": "Computes exact chunked Euclidean distance (torch.cdist) from each of 1,024 test patches to 5,000 bank anchors, takes minimum bank distance per patch, and takes maximum across the 32x32 grid as image anomaly score. Threshold tau=2.367706 is fixed at P95 of 80 normal validation scores. Heatmaps upsample raw patch grid to 256x256 and apply Gaussian sigma=4.0.",
            "tensor_shapes": "patch_scores: [B, 32, 32] -> image_scores: [B]; smoothed_heatmap: [B, 256, 256]",
            "source_files_json": ["src/models/patchcore.py", "src/evaluation/metrics.py", "scripts/run_baseline_experiment.py"],
            "config_refs_json": ["experiments/001_patchcore_baseline/threshold.json", "outputs/audit002/heatmap_scale_config.json"],
            "artifacts_json": ["experiments/001_patchcore_baseline/validation_scores.csv", "experiments/001_patchcore_baseline/predictions.csv"],
            "theory_concept_ids_json": ["theory_nn_scoring_heatmaps", "theory_threshold_calibration"],
            "finding_ids_json": ["F08", "F25", "F35", "F36"],
            "limitations": "Pure 1-NN L2 (no b=9 density reweighting); heatmaps are uncalibrated distance maps, not defect probabilities or pixel-validated localization."
        },
        {
            "id": "meth_06_statistical_evaluation",
            "stage_order": 6,
            "title": "6. Paired Stress Evaluation & Independent Verification",
            "summary": "Freezes EXP001 checkpoint and tau=2.367706 across 15 unique photometric conditions on the 870 historical test images (13,050 evaluations). Evaluates AUROC, AP, FPR, FNR, Balanced Accuracy, paired score deltas, Wilcoxon/McNemar (Holm-adjusted within families), and 2,000 paired stratified bootstrap CIs.",
            "tensor_shapes": "870 paired image IDs x 15 unique conditions = 13,050 scalar predictions + 8 stored .npz map pairs",
            "source_files_json": ["scripts/run_exp003_illumination_shift.py", "independent_review/scripts/recalculate.py", "independent_review/scripts/secondary_checks.py"],
            "config_refs_json": ["experiments/004_illumination_shift_stress_test/protocol_manifest.json"],
            "artifacts_json": ["experiments/004_illumination_shift_stress_test/condition_metrics.csv", "independent_review/tables/recomputed_condition_metrics.csv"],
            "theory_concept_ids_json": ["theory_photometric_stats", "theory_threshold_calibration"],
            "finding_ids_json": ["F05", "F11", "F14", "F27", "F34", "F38", "F39", "F40"],
            "limitations": "Exploratory diagnostic evaluation on previously inspected historical test set; IID CI assumptions do not reflect physical-component dependence."
        }
    ]


def get_literature_entries() -> List[Dict[str, Any]]:
    return [
        {
            "id": "REF01_ROTH_2022",
            "title": "Towards Total Recall in Industrial Anomaly Detection",
            "authors": "Karsten Roth, Latha Pemula, Joaquin Zepeda, Bernhard Schölkopf, Thomas Brox, Peter Gehler",
            "year": 2022,
            "venue": "CVPR 2022 (arXiv:2106.08265v2)",
            "doi": "",
            "url": "https://arxiv.org/html/2106.08265v2",
            "objective": "Propose PatchCore: locally aware multi-scale patch memory-bank anomaly detection with minimax greedy coreset subsampling.",
            "dataset_used": "MVTec AD (15 object/texture categories)",
            "method": "WideResNet50-2 (or ensemble), layer2+layer3 patchification, MeanMapper/Aggregator adaptive pooling, 10%/1% minimax coreset, density-reweighted NN distance in paper (default official repo uses exact FAISS L2 without softmax reweighting).",
            "training_protocol": "Normal-only memory bank construction per category.",
            "evaluation_protocol": "Image AUROC, Pixel AUROC, and PRO; threshold-dependent metrics often reported at optimal F1.",
            "reported_results": "99.6% mean Image AUROC on MVTec AD.",
            "limitations": "Evaluated under static laboratory lighting; paper softmax density reweighting differs from default official repo scoring path and both differ materially in feature construction from local Simplified PatchCore.",
            "relevance_to_thesis": "Foundational architecture adapted locally as Simplified PatchCore.",
            "review_status": "Verified against arXiv text & archived official patchcore-inspection code",
            "claim_ids_json": ["C04", "D02", "D23", "D24"],
            "local_reference_paths_json": ["independent_review/literature/patchcore_paper.txt", "independent_review/literature/patchcore_official.py", "independent_review/literature/patchcore_common.py", "independent_review/literature/patchcore_sampler.py"],
            "is_code_repo": 0
        },
        {
            "id": "REF02_FARADY_2023",
            "title": "Hierarchical Image Transformation and Multi-Level Features for Anomaly Defect Detection",
            "authors": "Isack Farady, Chia-Chen Kuo, Hui-Fuang Ng, Chih-Yang Lin",
            "year": 2023,
            "venue": "Sensors (MDPI), 23(2), 988",
            "doi": "10.3390/s23020988",
            "url": "https://www.mdpi.com/1424-8220/23/2/988",
            "objective": "Improve anomaly detection robustness under non-ideal illumination, contrast, noise, and shadow variations via Hierarchical Image Transformation (HIT) and Multi-Level Features (MiLF).",
            "dataset_used": "MVTec AD, Metal Casting (MC: 519 normal / 781 defective casting images)",
            "method": "ResNet18 multi-level features + GMM modeled across transformed normal images (HIT-MiLF).",
            "training_protocol": "400 normal training images with HIT perturbations (brightness/contrast/noise/shadow).",
            "evaluation_protocol": "Tested on 100 normal + 100 defective casting images including non-ideal/poisoned test severity levels (10%-50%). Note: article also refers to 100 normal as validation, so split separation is not fully unambiguous.",
            "reported_results": "High robustness on MVTec AD and MC dataset (~98.5% reported across settings).",
            "limitations": "Reviewer corrected earlier gap wording: Farady et al. DID evaluate non-ideal/corrupted test sets (10%-50%), so they cannot be framed as 'training augmentation only'. However, they did not isolate Simplified PatchCore fixed source-normal P95 decision stability or clipping vs non-clipping response.",
            "relevance_to_thesis": "Direct prior literature on brightness/contrast robustness in the same Metal Casting image family.",
            "review_status": "Verified against primary MDPI text (F30 corrected)",
            "claim_ids_json": ["C19", "D30"],
            "local_reference_paths_json": ["independent_review/literature/hit_milf_2023.txt"],
            "is_code_repo": 0
        },
        {
            "id": "REF03_LIM_2025",
            "title": "Pixel-level Anomaly Detection System for Casting Process Using an Unsupervised Deep Learning Model",
            "authors": "Hyeongmuk Lim, Jinhyuk Suh, Youngbum Hur",
            "year": 2025,
            "venue": "Journal of the Korean Institute of Industrial Engineers (JKIIE), 51(4), 329-338",
            "doi": "10.7232/JKIIE.2025.51.4.329",
            "url": "https://www.jkiie.org/_common/do.php?a=full&aidx=46060&b=21&bidx=4170",
            "objective": "Improve pixel-level defect localization on casting pump impellers by modifying EfficientAD's decoder with transposed convolutions.",
            "dataset_used": "ORAIL-Inha Casting Impeller Dataset (Kaggle casting-derived with custom pixel masks: 400 normal train, 100 normal + 100 defective test)",
            "method": "Main proposed method modifies EfficientAD with transposed convolutions; PatchCore is evaluated solely as a comparator baseline.",
            "training_protocol": "Normal-only training (400 normal images).",
            "evaluation_protocol": "Evaluated with custom pixel masks and F1-max thresholding; no photometric stress-test sweep reported.",
            "reported_results": "Comparator PatchCore reported 99.4% Image AUROC and 90.0% Pixel AUROC on their split.",
            "limitations": "Reviewer Finding F29: Must clearly state EfficientAD decoder is Lim et al.'s main method and PatchCore is a comparator; different splits and F1-max thresholds prevent claiming superiority between 99.73% and 99.4%.",
            "relevance_to_thesis": "Provides context on casting impeller benchmarks and external pixel-mask annotation project (ORAIL-Inha).",
            "review_status": "Verified against JKIIE primary source & ORAIL-Inha README (F29 corrected)",
            "claim_ids_json": ["C19", "D29"],
            "local_reference_paths_json": ["independent_review/literature/lim_2025.txt", "independent_review/literature/casting_masks_readme.txt"],
            "is_code_repo": 0
        },
        {
            "id": "REF04_KWAK_2026",
            "title": "Dual-Encoder Generative Anomaly Detection for Casting Surface Defect Detection",
            "authors": "Seongmin Kwak, Sooyoung Lee",
            "year": 2026,
            "venue": "International Journal of Precision Engineering and Manufacturing-Green Technology (IJPEM-GT), 13, 1037-1048",
            "doi": "10.1007/s40684-026-00871-z",
            "url": "https://link.springer.com/article/10.1007/s40684-026-00871-z",
            "objective": "Detect casting surface defects using a WGAN-GP dual-encoder generative consistency framework.",
            "dataset_used": "Casting product surface images (2,875 normal train; 3,138 normal / 4,211 defective test; 600 per class for Youden threshold)",
            "method": "WGAN-GP dual-encoder multi-space reconstruction/critic/latent scoring.",
            "training_protocol": "2,875 normal training images (matches casting_data train/ok_front count); threshold uses Youden's J across 600 normal + 600 defective examples.",
            "evaluation_protocol": "AUROC and Youden-calibrated binary metrics.",
            "reported_results": "Reported AUROC 0.998 (abstract/summary).",
            "limitations": "Uses 2,875/3,138/4,211 counts (matching augmented casting_data structure) and supervised Youden thresholding with defective samples, so metrics cannot be aligned directly with unaugmented casting_512x512 normal-only P95.",
            "relevance_to_thesis": "Recent generative casting benchmark highlighting why training/threshold protocols must not be compared naively across collections.",
            "review_status": "Bibliography & protocol metadata verified (full paywalled PDF not downloaded)",
            "claim_ids_json": ["C19"],
            "local_reference_paths_json": ["independent_review/literature/kwak_2026.txt"],
            "is_code_repo": 0
        },
        {
            "id": "REF05_YONGZAII_REPO",
            "title": "Casting-Products-Defects-Detection (Public GitHub Repository)",
            "authors": "YoNG-Zaii",
            "year": 2023,
            "venue": "GitHub Open Source",
            "doi": "",
            "url": "https://github.com/YoNG-Zaii/Casting-Products-Defects-Detection",
            "objective": "Compare classical outlier detectors (IF, LOF, OC-SVM) and Autoencoder on Kaggle Casting images.",
            "dataset_used": "Kaggle Casting Product Dataset (IF and AE notebooks inspected read casting_512x512)",
            "method": "Histogram features + IF/LOF/OC-SVM and Autoencoder.",
            "training_protocol": "IF notebook trains on mixed normal+defective; AE fits normal-only but validates on test mix.",
            "evaluation_protocol": "Sweeps decision threshold / hyperparameters directly against test accuracy.",
            "reported_results": "Variable (~85-94% depending on notebook/cutoff).",
            "limitations": "Reviewer Finding F32: Confirmed test-set threshold/hyperparameter reuse in IF and AE notebooks, but corrected earlier claim that those notebooks primarily used augmented casting_data (both inspected notebooks read casting_512x512). License should not be guessed as MIT without an explicit LICENSE file.",
            "relevance_to_thesis": "Illustrates common test-leakage pitfalls avoided by Lab's strict normal-only validation P95 protocol.",
            "review_status": "Verified against archived notebook source text (F32 corrected)",
            "claim_ids_json": ["D32"],
            "local_reference_paths_json": ["independent_review/literature/public_code_IF.txt", "independent_review/literature/public_code_AE.txt", "independent_review/literature/public_code_readme.txt"],
            "is_code_repo": 1
        },
        {
            "id": "REF06_WANG_MVTEC_C",
            "title": "Robustness Benchmark for Unsupervised Anomaly Detection Models (MVTec-C)",
            "authors": "Wang, Zhai, Cao",
            "year": 2022,
            "venue": "Journal of University of Science and Technology of China (JUSTC)",
            "doi": "",
            "url": "https://just.ustc.edu.cn/article/cstr/32290.14.JUSTC-2022-0165",
            "objective": "Benchmark PatchCore and other UAD models under common synthetic image corruptions (including brightness and contrast).",
            "dataset_used": "MVTec-C (corrupted MVTec AD)",
            "method": "Systematic corruption robustness benchmark.",
            "training_protocol": "Standard clean training, corrupted test evaluation.",
            "evaluation_protocol": "AUROC under common corruptions.",
            "reported_results": "Shows PatchCore robustness varies meaningfully across photometric and noise corruptions (full table restricted behind publisher captcha).",
            "limitations": "Broad claims that 'PatchCore has never been stress-tested against brightness/contrast corruptions' are refuted by MVTec-C.",
            "relevance_to_thesis": "Narrows thesis novelty to specific case-level characterization rather than claiming first photometric corruption study on PatchCore.",
            "review_status": "Publisher metadata verified; full PDF gated by anti-bot challenge (not bypassed)",
            "claim_ids_json": ["C19", "D31"],
            "local_reference_paths_json": ["independent_review/literature/mvtec_c.txt"],
            "is_code_repo": 0
        },
        {
            "id": "REF07_HECKLER_MVTEC_AD2",
            "title": "The MVTec AD 2 Dataset: Advanced Scenarios for Unsupervised Anomaly Detection",
            "authors": "Lars Heckler-Kram, Jan-Hendrik Neudeck, Udo Scheler, Rebecca König, Carsten Steger",
            "year": 2025,
            "venue": "arXiv:2503.21622 (IJCV 2026)",
            "doi": "",
            "url": "https://arxiv.org/abs/2503.21622",
            "objective": "Introduce real-world physical illumination shifts (regular, overexposed, shift 1-3) and extreme object aspect ratios for industrial UAD.",
            "dataset_used": "MVTec AD 2 (8 industrial categories including sheet_metal)",
            "method": "Benchmark evaluation with AU-PRO localization and physical domain-shift splits.",
            "training_protocol": "Normal-only training under regular lighting; physical lighting shifts reserved for test_private/public.",
            "evaluation_protocol": "Image AUROC, Pixel AUROC, AU-PRO@0.05/0.30.",
            "reported_results": "Demonstrates real physical illumination shifts degrade static UAD detectors substantially.",
            "limitations": "Distinguishes real physical lighting changes (exposure, reflections, shadows) from global digital JPEG pixel transforms used in EXP003.",
            "relevance_to_thesis": "Used directly in Phase D pilot and establishes why EXP003 synthetic perturbations must not be equated with physical factory lighting.",
            "review_status": "Verified against arXiv preprint text",
            "claim_ids_json": ["C18", "C19", "D31"],
            "local_reference_paths_json": ["independent_review/literature/mvtec_ad2.txt"],
            "is_code_repo": 0
        },
        {
            "id": "REF08_CHEN_TRAC_AD_2026",
            "title": "TRAC-AD: Transformation-Response-Aware Correction for Anomaly Detection",
            "authors": "Chen, Zhu, Tian",
            "year": 2026,
            "venue": "Electronics (MDPI), 15(23), 5488",
            "doi": "",
            "url": "https://www.mdpi.com/2079-9292/15/23/5488",
            "objective": "Analyze and correct transformation-induced score shifts and source-threshold false positives vs AUROC in nearest-reference DINOv2 detectors.",
            "dataset_used": "Industrial anomaly benchmarks under photometric transformations",
            "method": "Transformation-response-aware score correction.",
            "training_protocol": "Normal-only reference bank.",
            "evaluation_protocol": "Evaluates source-threshold false-positive escalation separately from ranking AUROC.",
            "reported_results": "Shows source-threshold false positives rise sharply even when AUROC remains stable under photometric shift.",
            "limitations": "Recent publication (Nov 24, 2026) demonstrating conceptual overlap in distinguishing ranking stability vs source-threshold transfer; limits broad priority claims.",
            "relevance_to_thesis": "Reinforces importance of positioning this S1 thesis as an empirical case characterization on Simplified PatchCore + casting_512x512.",
            "review_status": "Verified against primary MDPI abstract/metadata in independent review",
            "claim_ids_json": ["C19", "D31"],
            "local_reference_paths_json": ["independent_review/reports/RESEARCH_GAP_REVIEW_ID.md"],
            "is_code_repo": 0
        },
        {
            "id": "REF09_ORAIL_INHA_DATASET",
            "title": "Casting-impeller-dataset (Pixel-Annotated Derivative of Kaggle Casting)",
            "authors": "ORAIL-Inha (Lim et al. 2025)",
            "year": 2025,
            "venue": "GitHub Open Dataset",
            "doi": "",
            "url": "https://github.com/orail-inha/Casting-impeller-dataset",
            "objective": "Provide pixel-level ground-truth masks for defective casting impellers derived from Kaggle data.",
            "dataset_used": "Kaggle Casting Impeller derivative (400 train normal, 100 test normal, 100 test defective)",
            "method": "Manual defect segmentation annotation.",
            "training_protocol": "Not downloaded or merged into EXP001-EXP003.",
            "evaluation_protocol": "Pixel AUROC / localization benchmarking.",
            "reported_results": "Enables localization evaluation where masks exist.",
            "limitations": "Derived from the same Kaggle casting image source, so it does NOT provide an independent physical factory domain or eliminate source overlap without ID verification.",
            "relevance_to_thesis": "Clarifies why external Kaggle-derived masks are not an automatic independent confirmatory holdout for EXP004.",
            "review_status": "Verified against archived repo README",
            "claim_ids_json": ["C01", "C17"],
            "local_reference_paths_json": ["independent_review/literature/casting_masks_readme.txt"],
            "is_code_repo": 1
        }
    ]


def get_review_insights() -> List[Dict[str, Any]]:
    return [
        {
            "insight_id": "I1",
            "title": "Candidate Similarity Dependence Affects False Alarms More Than Headline AUROC",
            "observation": "All 15 test normal images linked to training normals via 63 strong candidate edges are baseline True Negatives. Excluding them leaves 74 test normals and 781 defectives: AUROC shifts only from 0.997338 to 0.997093, whereas FPR rises from 10/89 (11.24%) to 10/74 (13.51%).",
            "supporting_analysis": "Union-Find connected components built over strong near-duplicate candidate edges (63 edges, 48 nontrivial components, max size 4) and full pHash candidate edges (772 edges, 190 nontrivial components, max size 19, removing 99 test images gives AUROC 0.995174 and FPR 16.00%).",
            "interpretation": "Headline AUROC robustness to candidate exclusion does not mean normal acceptance estimates are free of capture-dependence uncertainty.",
            "alternative_explanations": "Prototypical normal images naturally look similar across parts and are easier to classify as TN even without being the same physical impeller.",
            "confidence": "High for arithmetic; low for physical part identity or causality.",
            "limitations": "Historical test set already inspected; descriptive exclusion sensitivity is not a replacement validation split.",
            "relevance_to_thesis": "Separates ranking robustness from false-alarm reference distribution uncertainty.",
            "evidence_refs_json": ["independent_review/tables/candidate_graph_summary.csv", "independent_review/tables/leakage_sensitivity_existing_predictions.csv"]
        },
        {
            "insight_id": "I2",
            "title": "Repeated Normal Rejections Are Widespread Beyond the Baseline 10 False Positives",
            "observation": "Excluding reference_1.00 and the three 100%-FPR conditions (brightness 1.25, 1.40; contrast 1.30), 83 of 89 normal test images (93.26%) were rejected at least once across the remaining 11 conditions. Baseline FPs averaged 8.50/11 rejections vs 1.861/11 for baseline TNs (Spearman rho = +0.7713 between baseline score and rejection count).",
            "supporting_analysis": "Per-image ID x condition matrix binarized at fixed tau = 2.367706.",
            "interpretation": "Initial proximity to threshold correlates with repeated rejections, but failure is not confined to 'a few bad baseline normal images'.",
            "alternative_explanations": "The 11 conditions include contrast_1.15 (72/89 FPs) and represent correlated transformations on fixed images rather than IID trials.",
            "confidence": "High descriptively.",
            "limitations": "Counts depend on the chosen 15-condition grid, not factory failure probabilities.",
            "relevance_to_thesis": "Demonstrates why per-image rejection trajectories and denominators matter alongside mean metrics.",
            "evidence_refs_json": ["independent_review/evidence/new_insight_statistics.json", "independent_review/tables/individual_vulnerability.csv"]
        },
        {
            "insight_id": "I3",
            "title": "Threshold Proximity Predicts Decision Flips, Not Score-Shift Magnitude",
            "observation": "Baseline normal score correlates strongly with rejection count (+0.7713), yet correlates weakly or negatively with signed score delta: rho = -0.0130 at brightness 1.40, -0.3413 at brightness 0.60, and -0.2791 at contrast 1.15.",
            "supporting_analysis": "Per-class Spearman correlation between baseline EXP001 score and paired delta across conditions.",
            "interpretation": "Images near tau flip with small drifts, whereas severe score drift also strikes images initially well below tau.",
            "alternative_explanations": "Baseline-vs-delta correlations contain mathematical coupling and regression-to-the-mean artifacts; do not interpret negative correlation as a protective mechanism.",
            "confidence": "High for numerical associations; moderate for conceptual framing.",
            "limitations": "P-values constrained by candidate dependence and exploratory testing.",
            "relevance_to_thesis": "Requires distinguishing decision vulnerability (nearness to tau) from score sensitivity (delta magnitude).",
            "evidence_refs_json": ["independent_review/tables/sensitivity_associations.csv"]
        },
        {
            "insight_id": "I4",
            "title": "Low FNR Can Coexist With Complete Operational Collapse (All-Positive Rejection)",
            "observation": "brightness_1.25, brightness_1.40, and contrast_1.30 predict all 870/870 images as defective: FNR=0.00%, FPR=100.00%, Specificity=0.00%, Balanced Accuracy=50.00%, while Accuracy remains 89.77% and F1 remains 94.61% due to 89.77% defective prevalence. Yet contrast_1.30 retains AUROC 0.867988 whereas brightness_1.40 collapses to AUROC 0.425355.",
            "supporting_analysis": "Independent metric recomputation across confusion matrices and continuous scores.",
            "interpretation": "Low FNR/high recall or high F1 on an imbalanced test set does not prove usefulness; ranking collapse and fixed-threshold decision collapse are distinct axes.",
            "alternative_explanations": "An all-reject state could only be useful in a fail-safe workflow requiring manual inspection of all flagged parts, whose cost was not measured.",
            "confidence": "Very high.",
            "limitations": "Consequence of metric definitions and 89.77% defective class composition.",
            "relevance_to_thesis": "Crucial thesis defense insight justifying Balanced Accuracy, Specificity, and explicit class denominators.",
            "evidence_refs_json": ["independent_review/tables/recomputed_condition_metrics.csv"]
        },
        {
            "insight_id": "I5",
            "title": "Stable Binary Defective Decisions Conceal Score Drift and Spatial Peak Shifts",
            "observation": "Although 772 of 781 defective images remain predicted positive across all 15 conditions, median max absolute score change per defective image across conditions is 0.490316. On stored NPZ case cast_def_0_5001 (brightness_0.60), raw max shifts from (27,18) with score 3.1255 to (18,26) with score 3.2416.",
            "supporting_analysis": "Per-image range across 15 conditions plus inspection of 8 stored .npz raw/smoothed map arrays.",
            "interpretation": "Stable FNR/recall does not imply feature invariance or spatial map invariance.",
            "alternative_explanations": "A defective impeller with multiple anomalies can legitimately swap which abnormal region attains the maximum patch distance.",
            "confidence": "High for reported cases; low for population-wide map prevalence (only 8 NPZs stored).",
            "limitations": "8 stored NPZs are purposive/random illustrations without pixel localization ground truth.",
            "relevance_to_thesis": "Prevents equating low FNR with stable feature representations.",
            "evidence_refs_json": ["independent_review/tables/individual_vulnerability.csv", "independent_review/tables/stored_map_diagnostics.csv"]
        },
        {
            "insight_id": "I6",
            "title": "Highlight Clipping Correlates With Brightening Normal Drift Without Proving Sole Causation",
            "observation": "For normal images under brightness_1.40, signed score delta correlates Spearman rho = +0.4853 with original brightness and +0.5861 with clip_high (Holm p = 8.76e-5 and 1.16e-7). Meanwhile, normal deltas under brightness_0.60 and contrast_1.15 correlate only rho = +0.1173.",
            "supporting_analysis": "Joined per-image EXP002 photometric features with EXP003 deltas and clipping fractions.",
            "interpretation": "No single universal sensitivity ranking explains all conditions; brightening drift correlates with initial brightness and upper clipping.",
            "alternative_explanations": "Clipping, mean intensity, contrast, background brightness, and quantization co-vary simultaneously and operate through a max-patch aggregator.",
            "confidence": "Moderate for exploratory correlation; non-causal.",
            "limitations": "Does not isolate clipping from contrast/mean changes or object-vs-background response.",
            "relevance_to_thesis": "Frames specific testable hypotheses for future controlled experiments instead of claiming 'clipping proven as primary cause'.",
            "evidence_refs_json": ["independent_review/tables/sensitivity_associations.csv", "independent_review/evidence/new_insight_statistics.json"]
        },
        {
            "insight_id": "I7",
            "title": "Contrast 0.85 Reduction (FPR 11.24% -> 3.37%) Is Exploratory, Not a Validated Mitigation",
            "observation": "Under contrast_0.85, normal FPs drop from 10/89 to 3/89 (7 FP->TN, 0 TN->FP), while defective transitions cancel (1 TP->FN, 1 FN->TP). Exact McNemar raw p = 0.015625, but Holm-adjusted across 14 conditions gives p = 0.125 (even though pointwise bootstrap ΔFPR 95% CI excludes 0: [-0.13483, -0.02247]).",
            "supporting_analysis": "Discordant count inspection and multiple-testing comparison.",
            "interpretation": "Test-set improvement cannot justify picking beta=0.85 as a mitigation method without overfitting the historical test set.",
            "alternative_explanations": "Under-powered sample of 89 normals after family-wise correction; raw p vs Holm discrepancy reflects different inference families.",
            "confidence": "High for counts and exploratory classification.",
            "limitations": "Condition already observed on the historical test set.",
            "relevance_to_thesis": "Reinforces why EXP004 must not tune preprocessing parameters on these 870 test images.",
            "evidence_refs_json": ["independent_review/tables/prediction_transitions_review.csv", "independent_review/tables/paired_bootstrap_review.csv"]
        },
        {
            "insight_id": "I8",
            "title": "Historical Otsu 'Foreground' Mask (I >= 116) Captures Bright Corners and Drops Dark Impeller Regions",
            "observation": "Although training-normal median Otsu threshold (116.0/255) was computed without test data, applying gray >= 116 selects 99.57% of pixels inside four 32x32 image corners while excluding dark impeller cavities and blades.",
            "supporting_analysis": "Corner-box pixel diagnostic across all 1,300 images (`foreground_corner_diagnostic.csv`) and visual mask overlays (`foreground_mask_review.png`).",
            "interpretation": "EXP002 'fg_mean' differences establish differences across a high-intensity pixel subset (including bright background), NOT isolated physical object surfaces.",
            "alternative_explanations": "In large-projection images, impeller edges occasionally touch corner boxes; however visual inspection confirms background capture and object-cavity exclusion.",
            "confidence": "High for mask misinterpretation.",
            "limitations": "Corner pixels do not constitute full pixel-wise object ground truth.",
            "relevance_to_thesis": "Major conceptual correction achievable immediately without running new segmentation experiments.",
            "evidence_refs_json": ["independent_review/tables/foreground_corner_diagnostic.csv", "independent_review/figures/foreground_mask_review.png"]
        }
    ]


def get_review_qa() -> List[Dict[str, Any]]:
    items = [
        (1, "Why choose the Casting Product dataset?", "Single industrial category, public availability, manageable 1,300-image size, and visually distinguishable defects. Suitability for real-world multi-factory deployment is NOT established."),
        (2, "Do 1,300 images represent 1,300 unique physical impellers?", "Unknown. The Kaggle source provides no serial/physical component IDs, and pHash screening identified strong repeated-capture candidates."),
        (3, "Why are there only 89 normal test images?", "From 519 normal images, 350 were allocated to training and 80 to validation calibration, leaving 89 for testing as a practical split rather than a statistical power calculation. FPR 10/89 carries a Wilson 95% CI of [6.22%, 19.46%]."),
        (4, "Why were all 781 defective images placed in the test set?", "Matches the one-class normal-only target paradigm where defects never build the memory bank or calibrate tau. Inspecting test defectives to design EXP002/EXP003 still makes subsequent evaluations exploratory."),
        (5, "How is training 'normal-only' if the backbone uses supervised ImageNet weights?", "Target memory bank fitting (350 normal) and P95 calibration (80 normal) use zero defective labels. The WideResNet50-2 backbone itself relies on supervised ImageNet-1K pretraining; we must not claim zero label usage anywhere in the pipeline."),
        (6, "Why use PatchCore?", "Pretrained memory-bank features enable strong baseline discrimination without adversarial/autoencoder training instability on 350 normal images; this reflects literature support and hardware feasibility, not proven optimality."),
        (7, "Is this a faithful reproduction of original PatchCore?", "No — it is accurately classified as Simplified PatchCore. Feature construction (bilinear upsample + concat + AvgPool2d vs official patchification + adaptive_avg_pool1d), score scaling (1-NN L2 vs squared L2/reweighting), and capacity (1.395%) differ materially."),
        (8, "What are the exact feature dimensions and memory bank capacity?", "layer2 (512) + layer3 (1024) = 1,536-d descriptors across a 32x32 grid (1,024 patches/image, 358,400 raw training patches), subsampled to K=5,000 vectors (effective ratio 1.395089%, overriding coreset_ratio=0.1)."),
        (9, "Is the 128-d JL projection used during inference?", "No. The 128-d Gaussian random projection is used only to select coreset indices; the memory bank stores original 1,536-d descriptors and test queries compute exact L2 distances in 1,536-d space."),
        (10, "Does greedy farthest-first guarantee an optimal coreset or convex hull coverage?", "No. It is a farthest-first k-center heuristic in 128-d projected space and provides no global optimum or full convex hull guarantee."),
        (11, "Why calibrate the threshold at P95?", "P95 represents an intuitive ~5% nominal validation false-alarm target, not a cost-optimized factory operating requirement."),
        (12, "Does validation P95 guarantee a 5% FPR on unseen data?", "No. With n=80 calibration images, quantile estimation uncertainty (bootstrap 95% CI [2.32928, 2.48583]) plus potential distribution differences yield beta-binomial predictive probabilities of 6.03%-11.65% for observing >=10/89 false alarms."),
        (13, "Why did validation show 5% rejection (4/80) while test baseline showed 11.24% (10/89)?", "Small-sample quantile and test sampling uncertainty can account for this (order-statistic predictive probability ~6%-12%), alongside possible capture dependence or distribution shift; no single cause is proven."),
        (14, "How can AUROC remain 0.99623 under brightness_0.60 while FPR jumps to 43.82%?", "AUROC evaluates ranking across all thresholds, whereas FPR uses fixed tau=2.36771. Darkening shifts normal scores up (+0.1145) across tau without reversing normal-vs-defective ordering."),
        (15, "Why does brightness_1.40 collapse AUROC to 0.42535?", "Normal image scores surge (+1.510) past defective scores (+0.539), partially inverting class ranking. Highlight clipping, mean shift, contrast expansion, and uint8 quantization co-occur; primary causal isolation requires controlled experiments."),
        (16, "Does multiplying pixels by 1.40 simulate a 40% brighter physical factory lamp?", "No. JPEG pixels are nonlinearly tone-mapped and quantized without radiometric calibration, exposure metadata, 3D specular reflections, or shadows."),
        (17, "Why did gamma perturbations appear safer than multiplicative brightness?", "Only on the tested parameters: gamma alters mean, contrast, and clipping differently (gamma_0.70 caused 0% new highlight clipping). Because transform families were not severity-matched, intrinsic gamma superiority is unproven."),
        (18, "Does FNR = 0.00% under extreme brightness/contrast prove defect sensitivity robustness?", "No. Under brightness 1.25/1.40 and contrast 1.30, all 870/870 images are flagged defective (Specificity=0%, Balanced Accuracy=50%, F1=94.61% solely due to 89.77% defective prevalence)."),
        (19, "Can we prove the detector responds solely to physical casting defects?", "Not yet. High image-level AUROC and qualitative heatmaps without ground-truth pixel defect masks do not prove causal localization on physical defects."),
        (20, "Does brightness-only diagnostic AUROC 0.81925 prove PatchCore relies on a brightness shortcut?", "No. The direction (-mean_intensity) was chosen post-hoc after inspecting test labels, and PatchCore could use textures, edges, background, geometry, or true defects."),
        (21, "Is the photometric class difference (148.95 vs 138.56) proven to be acquisition bias?", "No. Acquisition batch/lighting metadata are unavailable; defect morphology, cavity area, or surface properties remain plausible alternative causes."),
        (22, "Did EXP002's Otsu foreground mask isolate the impeller from background?", "No. Thresholding gray >= 116 captured 99.57% of four 32x32 background corner boxes while excluding dark impeller cavities; it must be described as a high-intensity pixel subset."),
        (23, "Is the data split guaranteed free of leakage?", "Free of detected exact duplicate file/pixel leakage within casting_512x512. Physical-component independence cannot be proven without serial IDs; excluding 15 strong train-test normal candidates keeps AUROC 0.99709 but shifts FPR to 13.51%."),
        (24, "What does '13,050 inferences' in EXP003 mean statistically?", "15 repeated measurements on the same 870 source images, NOT 13,050 independent components or environments."),
        (25, "What is the thesis contribution and what must happen before EXP004?", "Contribution is a traceable empirical characterization of ranking vs fixed-threshold stability in Simplified PatchCore on casting_512x512. Before any EXP004 mitigation, clarify model definition, foreground mask interpretation, component grouping, severity definitions, and non-leaky confirmatory split protocol."),
    ]
    return [{"qa_id": qid, "question": q, "answer": a, "category": "thesis_defense"} for qid, q, a in items]


def get_initial_decisions() -> List[Dict[str, Any]]:
    return [
        {
            "decision_id": "DEC_HIST_01",
            "title": "Select casting_512x512 Single-Category Collection & Exclude casting_data",
            "category": "dataset_selection",
            "proposed_statement": "Use unaugmented casting_512x512 (1,300 images) exclusively and isolate augmented casting_data (7,348 images, 64 exact duplicate groups).",
            "existing_statement": "Earlier pilot used MVTec AD 2 sheet_metal; earlier acoustic research used MIMII DUE.",
            "reason": "Meets supervisor guidance for bounded S1 scope on a visually clear single category while preventing augmented train-test duplicate leakage.",
            "supporting_evidence": ["data/manifests/dataset_manifest.csv", "outputs/data_audit/dataset_statistics.json"],
            "affected_records": ["casting_512x512", "EXP001"],
            "proposed_by": "researcher",
            "proposed_at": "2026-11-30T14:00:00+08:00",
            "status": "approved",
            "decided_by": "researcher",
            "decided_at": "2026-11-30T14:00:00+08:00",
            "decision_notes": "Historical decision recorded in RESEARCH_DECISION_LOG.md (Decisions 1-2).",
            "is_historical": 1
        },
        {
            "decision_id": "DEC_HIST_02",
            "title": "Adopt Normal-Only Protocol & Frozen Validation P95 Thresholding (No Test-Peeking)",
            "category": "methodology",
            "proposed_statement": "Fit memory bank strictly on 350 training normal images, calibrate threshold tau at P95 of 80 normal validation images, and prohibit test-label threshold tuning.",
            "existing_statement": "Public casting notebooks tuned thresholds on test accuracy/F1.",
            "reason": "Enforces zero test-peeking and evaluates operational threshold stability honestly.",
            "supporting_evidence": ["data/splits/split_verification.json", "experiments/001_patchcore_baseline/threshold.json"],
            "affected_records": ["EXP001", "EXP003"],
            "proposed_by": "researcher",
            "proposed_at": "2026-11-30T14:05:00+08:00",
            "status": "approved",
            "decided_by": "researcher",
            "decided_at": "2026-11-30T14:05:00+08:00",
            "decision_notes": "Historical decision recorded in RESEARCH_DECISION_LOG.md (Decisions 3, 5, 6).",
            "is_historical": 1
        },
        {
            "decision_id": "DEC_HIST_03",
            "title": "Freeze EXP001 Baseline, Adopt 'Simplified PatchCore' Classification & Shared Heatmap Scale [1.17, 3.79]",
            "category": "methodology",
            "proposed_statement": "Preserve EXP001 artifacts immutable, classify the local implementation formally as Simplified PatchCore (K=5000 / 1.395%, 1-NN L2, interpolate+AvgPool2d), and freeze shared validation heatmap scale [1.17, 3.79].",
            "existing_statement": "EXP001 originally described model as standard PatchCore (10% coreset) with per-image heatmap min-max normalization.",
            "reason": "Methodological transparency established during AUDIT002 and Independent Scientific Review.",
            "supporting_evidence": ["outputs/audit002/AUDIT002_FINAL_REPORT_ID.md", "outputs/audit002/heatmap_scale_config.json"],
            "affected_records": ["EXP001", "AUDIT002", "EXP003"],
            "proposed_by": "researcher",
            "proposed_at": "2026-11-30T16:00:00+08:00",
            "status": "approved",
            "decided_by": "researcher",
            "decided_at": "2026-11-30T16:00:00+08:00",
            "decision_notes": "Historical decision recorded in RESEARCH_DECISION_LOG_02.md (Decisions 1, 2, 4).",
            "is_historical": 1
        },
        {
            "decision_id": "DEC_PENDING_01",
            "title": "Narrow Working Thesis Title & Research Question to Synthetic Photometric Score/Threshold Stability",
            "category": "research_question",
            "proposed_statement": "Adopt working title: 'Stability Analysis of Anomaly Scores and Fixed-Threshold Decisions in Simplified PatchCore under Synthetic Photometric Perturbations on Industrial Casting Impeller Images', and reframe research question around ranking vs fixed-threshold transfer rather than physical factory domain generalization.",
            "existing_statement": "Analysis of Illumination Variation Effects on PatchCore Anomaly Score Stability in Industrial Casting Visual Defect Detection.",
            "reason": "Independent Scientific Review (C18, C20, F17) found that JPEG digital transformations do not test physical factory illumination, and that separating ranking from fixed P95 threshold stability is the strongly supported empirical contribution.",
            "supporting_evidence": ["independent_review/reports/INDEPENDENT_SCIENTIFIC_REVIEW_ID.md", "independent_review/reports/THESIS_READINESS_ASSESSMENT_ID.md"],
            "affected_records": ["Overview", "EXP003", "REVIEW001"],
            "proposed_by": "codex",
            "proposed_at": "2026-12-01T08:00:00+08:00",
            "status": "proposed",
            "decided_by": None,
            "decided_at": None,
            "decision_notes": "",
            "is_historical": 0
        },
        {
            "decision_id": "DEC_PENDING_02",
            "title": "Approve Reviewer Corrections Across Thesis Documentation (Major Findings F01-F25)",
            "category": "scientific_conclusion",
            "proposed_statement": "Formally replace superseded claims: classify model as Simplified PatchCore, reinterpret gray>=116 as high-intensity pixel subset rather than object foreground, replace P95 guarantee with order-statistic uncertainty, label heatmaps as uncalibrated feature-distance maps, and reframe two-regime causality as descriptive ranking/threshold axes.",
            "existing_statement": "Earlier Indonesian reports stated foreground object isolation, convex-hull coreset optimality, two proven fundamental mechanisms, and clipping as primary cause.",
            "reason": "Required before final thesis submission per FINDINGS_REGISTER.csv (14 MAJOR, 16 MODERATE findings).",
            "supporting_evidence": ["independent_review/reports/FINDINGS_REGISTER.csv", "independent_review/reports/CLAIM_VERIFICATION_MATRIX.csv"],
            "affected_records": ["EXP001", "EXP002", "EXP003", "Theory", "Methodology"],
            "proposed_by": "codex",
            "proposed_at": "2026-12-01T08:05:00+08:00",
            "status": "proposed",
            "decided_by": None,
            "decided_at": None,
            "decision_notes": "",
            "is_historical": 0
        },
        {
            "decision_id": "DEC_PENDING_03",
            "title": "Decision Gate on EXP004 Mitigation vs Bounded Analytical S1 Scope (Requires Supervisor Guidance)",
            "category": "experiment_authorization",
            "proposed_statement": "Either (Option A) conclude empirical characterization scope with revised claims and group-sensitivity analysis without EXP004, OR (Option B) authorize a pre-registered EXP004 with severity-matched controls, object ROI isolation, and a non-overlapping validation/confirmatory protocol.",
            "existing_statement": "EXP004 deferred in RESEARCH_DECISION_LOG_02.md Decision 7; NOT authorized.",
            "reason": "Historical 870-image test set has already been inspected across EXP001-EXP003; running unvalidated mitigation risks circular test-set overfitting.",
            "supporting_evidence": ["independent_review/reports/THESIS_READINESS_ASSESSMENT_ID.md", "docs/NEXT_STAGE_RECOMMENDATION_ID.md"],
            "affected_records": ["EXP003", "REVIEW001"],
            "proposed_by": "antigravity",
            "proposed_at": "2026-12-01T08:10:00+08:00",
            "status": "proposed",
            "decided_by": None,
            "decided_at": None,
            "decision_notes": "",
            "is_historical": 0
        }
    ]


def _bn_paragraph(text: str) -> Dict[str, Any]:
    return {"type": "paragraph", "content": [{"type": "text", "text": text, "styles": {}}]}


def _bn_heading(text: str, level: int = 2) -> Dict[str, Any]:
    return {"type": "heading", "props": {"level": level}, "content": [{"type": "text", "text": text, "styles": {}}]}


def _bn_bullet(text: str) -> Dict[str, Any]:
    return {"type": "bulletListItem", "content": [{"type": "text", "text": text, "styles": {}}]}


def _bn_scientific(block_type: str, props: Dict[str, Any]) -> Dict[str, Any]:
    return {"type": block_type, "props": props}


def get_initial_research_pages() -> List[Dict[str, Any]]:
    return [
        {
            "id": "page_working_thesis_brief",
            "slug": "working-thesis-brief-and-research-question",
            "parent_id": None,
            "title": "Current Research Question & Working Thesis Brief",
            "icon": "compass",
            "category": "core_research",
            "sort_order": 1,
            "blocks": [
                _bn_heading("Current Verified Research Framing (Post-Independent Review)", 2),
                _bn_paragraph("Active Phase E investigates a single industrial object category: submersible pump casting impellers (unaugmented Kaggle collection casting_512x512, 1,300 images: 519 normal, 781 defective) using Simplified PatchCore trained strictly on 350 normal images with an operational threshold tau = 2.36771 calibrated at P95 on 80 normal validation images."),
                _bn_heading("Primary Research Question", 3),
                _bn_paragraph("How do image-level anomaly scores, normal-vs-defective score ranking (AUROC), and fixed validation-calibrated P95 binary decisions (FPR/FNR) in Simplified PatchCore behave when the same casting impeller images undergo controlled synthetic photometric perturbations (brightness, gamma, contrast)?"),
                _bn_scientific("metricCard", {"title": "EXP001 Baseline Reference", "experimentId": "EXP001", "metricKey": "auroc", "caption": "Verified on 870 historical test images (89 normal, 781 defective)."}),
                _bn_scientific("metricCard", {"title": "Baseline Fixed-Threshold FPR", "experimentId": "EXP001", "metricKey": "false_positive_rate", "caption": "10 false positives out of 89 normal test images (Wilson 95% CI: 6.22%–19.46%)."}),
                _bn_heading("Important Scope Boundaries", 3),
                _bn_bullet("This study evaluates controlled synthetic JPEG perturbations on one historical test set; it does NOT establish physical factory illumination generalization."),
                _bn_bullet("EXP002 and EXP003 are exploratory diagnostic analyses on a previously inspected test set."),
                _bn_bullet("EXP004 (mitigation methods) is NOT authorized and awaits supervisor and researcher decision."),
            ],
        },
        {
            "id": "page_limitations_and_corrections",
            "slug": "methodological-limitations-and-reviewer-corrections",
            "parent_id": None,
            "title": "Methodological Limitations & Corrected Interpretations",
            "icon": "alert-triangle",
            "category": "governance",
            "sort_order": 2,
            "blocks": [
                _bn_heading("Mandatory Corrections Before Supervisor Meetings & Final Thesis", 2),
                _bn_paragraph("The Independent Scientific Review (REVIEW001) confirmed that the primary experimental metrics (EXP001 AUROC 0.997338, 13,050 EXP003 rows) are numerically accurate, while identifying 14 MAJOR and 16 MODERATE interpretive/methodological issues that must not be repeated."),
                _bn_scientific("reviewerFinding", {"findingId": "F01", "caption": "High-intensity threshold gray >= 116 captures 99.57% of background corner pixels."}),
                _bn_scientific("reviewerFinding", {"findingId": "F02", "caption": "Local implementation differs materially from official PatchCore paper & repository."}),
                _bn_scientific("reviewerFinding", {"findingId": "F06", "caption": "Two metric patterns are descriptive axes (ranking vs threshold), not proven distinct causal mechanisms."}),
                _bn_scientific("reviewerFinding", {"findingId": "F25", "caption": "Anomaly heatmaps are uncalibrated distance maps without ground-truth localization masks."}),
                _bn_heading("Claims That Must Be Avoided", 3),
                _bn_bullet("Do NOT claim physical-component independence or 'guaranteed zero data leakage' (15 strong repeated-capture candidates cross train-test; no physical serial IDs exist)."),
                _bn_bullet("Do NOT claim validation P95 guarantees a 5% unseen FPR (n=80 quantile uncertainty yields 6.03%-11.65% beta-binomial predictive chance of >=10/89 FP)."),
                _bn_bullet("Do NOT interpret FNR = 0.00% under brightness 1.25/1.40 or contrast 1.30 as robustness (all 870 images are rejected; Balanced Accuracy = 50%)."),
                _bn_bullet("Do NOT claim highlight clipping is the isolated primary cause or that gamma is intrinsically safer (transform severities are unmatched)."),
            ],
        },
        {
            "id": "page_dataset_notes",
            "slug": "casting-dataset-documentation-and-license-compliance",
            "parent_id": None,
            "title": "Dataset Documentation & CC BY-NC-ND 4.0 Compliance",
            "icon": "database",
            "category": "dataset",
            "sort_order": 3,
            "blocks": [
                _bn_heading("Casting Product Image Data for Quality Inspection", 2),
                _bn_paragraph("Acquired from Kaggle (ravirajsinh45/real-life-industrial-dataset-of-casting-product, Version 2). Lab strictly accesses casting_512x512 (1,300 images: 519 ok_front, 781 def_front) in read-only mode and preserves casting_data (7,348 augmented 300x300 images) as excluded."),
                _bn_scientific("datasetGallery", {"title": "Sample Baseline False Positives (EXP001)", "split": "test", "outcome": "FP", "limit": 6}),
                _bn_heading("Licensing & Redistribution Policy", 3),
                _bn_paragraph("Official Kaggle API metadata (`kaggle_metadata_evidence.json`) specifies Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0), superseding earlier local draft notes citing CC BY-NC 4.0. Raw images and transformed/derived images must remain strictly local and private inside Lab/research directories."),
            ],
        },
        {
            "id": "page_exp003_analysis_notes",
            "slug": "exp003-stress-test-interpretive-notes",
            "parent_id": None,
            "title": "EXP003 Stress-Test Notes: Ranking vs. Fixed-Threshold Axes",
            "icon": "line-chart",
            "category": "experiment_note",
            "sort_order": 4,
            "blocks": [
                _bn_heading("Two Evaluation Axes Across 15 Unique Photometric Conditions", 2),
                _bn_paragraph("EXP003 evaluates 870 identical source test images across 15 unique conditions (14 synthetic perturbations + 1 reference_1.00) with a frozen Simplified PatchCore memory bank and fixed validation-calibrated threshold tau = 2.367706."),
                _bn_scientific("experimentChart", {"title": "EXP003 AUROC vs FPR Across Photometric Conditions", "experimentId": "EXP003", "chartType": "condition_sweep", "family": "brightness"}),
                _bn_scientific("confusionMatrix", {"title": "Brightness 0.60 Confusion Matrix (Decision Drift without Ranking Collapse)", "experimentId": "EXP003", "conditionId": "brightness_0.60"}),
                _bn_scientific("imageComparison", {"title": "Stored Anomaly Map Case: Normal TN -> FP under Brightness 0.60", "imageId": "casting_512x512_ok_front_cast_ok_0_5728", "conditionId": "brightness_0.60"}),
                _bn_scientific("researchClaim", {"claimId": "C13", "caption": "Fixed-threshold FPR escalation verified across multiple conditions."}),
            ],
        },
        {
            "id": "page_historical_synthesis_ab_d",
            "slug": "historical-research-synthesis-acoustic-to-mvtec",
            "parent_id": None,
            "title": "Historical Research Synthesis (Phases A–D): Acoustic MIMII DUE to MVTec AD 2",
            "icon": "history",
            "category": "history",
            "sort_order": 5,
            "blocks": [
                _bn_heading("Why This Thesis Evolved Across Four Preceding Phases", 2),
                _bn_paragraph("Understanding the current casting impeller study requires tracking the methodological lessons carried forward from Phases A-D: strict train/val/test separation, confounder elimination, amplitude/brightness sensitivity auditing, and non-leaky calibration."),
                _bn_heading("Phase A & B — Acoustic MIMII DUE & Classical Baselines", 3),
                _bn_paragraph("Investigated 4 deep autoencoders (Dense AE, LeNet, MobileNetV2, Conv-VAE) vs FFT Band-Energy and 34-dim Spectral Mahalanobis across 21,283 WAV files. Controlled M1-M4 factorial runs and Phase G11 amplitude controls proved that section granularity, frame-level temporal resolution (0.16s), and global RMS gain explained most apparent model gaps."),
                _bn_heading("Phase C & D — Pivot to Visual PatchCore & MVTec AD 2", 3),
                _bn_paragraph("Transitioned to industrial computer vision per laboratory direction. A 2x2 factorial pilot on MVTec AD 2 sheet_metal (aspect ratio 4:1 vs 1:1 x pixel budget) showed aspect ratio accounted for 92.31% of Pixel AUROC variance and spatial gradient augmentation cut inter-seed recall variance by 92%. Supervisor guidance subsequently narrowed the undergraduate focus to one visually clear industrial category: Casting Impellers."),
            ],
        },
    ]


def get_initial_supervisor_presentation() -> Dict[str, Any]:
    slides = [
        {
            "id": "slide_01",
            "slide_order": 1,
            "layout": "title_slide",
            "title": "Industrial Visual Anomaly Detection on Casting Impellers",
            "subtitle": "Score Ranking & Fixed-Threshold Stability of Simplified PatchCore under Synthetic Photometric Perturbations",
            "blocks": [
                {"type": "text", "content": "Undergraduate Thesis (S1) Progress & Independent Review Synthesis | Local Evidence Workspace (Lab)"},
                {"type": "metric_card", "experimentId": "EXP001", "metricKey": "auroc", "label": "Baseline Image AUROC"},
                {"type": "metric_card", "experimentId": "EXP001", "metricKey": "false_positive_rate", "label": "Baseline FPR (10/89)"},
            ],
            "speaker_notes": "Present clearly as an exploratory empirical diagnostic study on casting_512x512, not a factory deployment claim. Highlight up front that all numerical results passed independent verification while causal claims were scoped back per review."
        },
        {
            "id": "slide_02",
            "slide_order": 2,
            "layout": "timeline_overview",
            "title": "Research Background & Evolution (Phases A–E)",
            "subtitle": "From Acoustic Domain Shift (MIMII DUE) to Focused Visual Casting Inspection",
            "blocks": [
                {"type": "text", "content": "1. Phase A–B (MIMII DUE Acoustic): Audited 4 DL autoencoders vs FFT/Mahalanobis; uncovered pooling confounders and RMS gain sensitivity.\n2. Phase C–D (MVTec AD 2 sheet_metal): Quantified 4:1 aspect ratio vs pixel budget interaction (ANOVA) and spatial gradient stabilization.\n3. Phase E (Current Casting Impeller): Narrowed to single isolated industrial component per supervisor guidance for rigorous S1 execution."}
            ],
            "speaker_notes": "Emphasize how each historical phase contributed strict anti-leakage and confounder-awareness habits to the active casting project."
        },
        {
            "id": "slide_03",
            "slide_order": 3,
            "layout": "two_column",
            "title": "Supervisor Guidance & Narrowed Research Scope",
            "subtitle": "Aligning Feasibility, Scientific Honesty, and Verifiable Evidence",
            "blocks": [
                {"type": "text", "content": "Supervisor Criteria:\n• Single specific industrial object category (submersible pump impeller)\n• Visually distinguishable physical defects\n• Clear normal-only theoretical foundation\n• Feasible, reproducible S1 experimental scope"},
                {"type": "claim_badge", "claimId": "C20", "label": "Thesis Readiness Assessment"},
                {"type": "text", "content": "Updated Research Question:\nHow do anomaly score rankings (AUROC) and fixed validation-calibrated P95 decisions (FPR/FNR) in Simplified PatchCore respond when identical casting images undergo synthetic brightness, gamma, and contrast perturbations?"}
            ],
            "speaker_notes": "Ask the supervisor to confirm this tightened framing before any final thesis write-up or EXP004 discussion."
        },
        {
            "id": "slide_04",
            "slide_order": 4,
            "layout": "dataset_gallery",
            "title": "Casting Product Dataset Selection & Integrity",
            "subtitle": "casting_512x512 (1,300 Images) Selected; casting_data (7,348 Augmented) Excluded",
            "blocks": [
                {"type": "text", "content": "• Selected collection: casting_512x512 (519 ok_front, 781 def_front; 512x512 JPEG RGB with identical R=G=B channels, 0 corrupted files, 0 internal exact duplicates).\n• Excluded collection: casting_data (7,348 300x300 images) contains 64 exact duplicate groups across train/test splits.\n• License: Official Kaggle API specifies CC BY-NC-ND 4.0 (local private use only, no derivative redistribution)."},
                {"type": "dataset_sample_grid", "split": "test", "limit": 6}
            ],
            "speaker_notes": "Explicitly note that 1,300 images does NOT guarantee 1,300 physically distinct impellers because physical serial IDs are absent."
        },
        {
            "id": "slide_05",
            "slide_order": 5,
            "layout": "text_and_metrics",
            "title": "Normal-Only Experimental Protocol",
            "subtitle": "Deterministic Seed-42 Split & Zero Test-Label Threshold Tuning",
            "blocks": [
                {"type": "text", "content": "• Train (350 normal, 0 defective): Fits Simplified PatchCore memory bank.\n• Validation (80 normal, 0 defective): Calibrates fixed threshold tau = 2.367706 (95th percentile).\n• Test (89 normal + 781 defective = 870 total): Held out during baseline fitting & calibration.\n• Nuance: WideResNet50-2 backbone uses ImageNet-1K supervised weights; 'normal-only' applies to target fitting and threshold calibration."},
                {"type": "claim_badge", "claimId": "C02", "label": "Normal-Only Protocol"}
            ],
            "speaker_notes": "Point out that 89 normal test images implies wide binomial uncertainty (Wilson 95% CI 6.22%-19.46% for 10 FPs) and 89.77% defective prevalence."
        },
        {
            "id": "slide_06",
            "slide_order": 6,
            "layout": "methodology_pipeline",
            "title": "Simplified PatchCore Methodology (vs. Official Paper/Repo)",
            "subtitle": "Transparent Architectural Specification of What Actually Ran",
            "blocks": [
                {"type": "text", "content": "Actual Pipeline (src/models/patchcore.py):\n1. PIL Bilinear Resize 512->256 (no center crop) + ImageNet Normalize\n2. Frozen WideResNet50-2 (IMAGENET1K_V1): layer2 [512,32,32] + upsampled layer3 [1024,32,32] -> AvgPool2d(3x3, stride=1, pad=1)\n3. 358,400 x 1536-d patches -> 128-d JL projection -> K=5,000 greedy coreset (1.395% effective ratio)\n4. Exact 1-NN Euclidean L2 distance (torch.cdist), max over 32x32 grid (no b=9 softmax reweighting)"},
                {"type": "finding_card", "findingId": "F02"}
            ],
            "speaker_notes": "Explain clearly why we call this Simplified PatchCore rather than claiming an exact reproduction of Roth et al. or amazon-science/patchcore-inspection."
        },
        {
            "id": "slide_07",
            "slide_order": 7,
            "layout": "metric_comparison",
            "title": "EXP001 Baseline Results & Uncertainty",
            "subtitle": "Strong Baseline Separation on Historical Test Split (n = 870)",
            "blocks": [
                {"type": "metric_card", "experimentId": "EXP001", "metricKey": "auroc", "label": "Image AUROC"},
                {"type": "metric_card", "experimentId": "EXP001", "metricKey": "average_precision", "label": "Average Precision"},
                {"type": "metric_card", "experimentId": "EXP001", "metricKey": "balanced_accuracy", "label": "Balanced Accuracy"},
                {"type": "confusion_matrix", "experimentId": "EXP001"},
                {"type": "text", "content": "79 TN / 10 FP / 6 FN / 775 TP | FPR = 11.24% (Wilson 95% CI: 6.22%–19.46%) | FNR = 0.77% (Wilson 95% CI: 0.35%–1.67%).\nNote: n=80 validation P95 gives a 6.03%–11.65% beta-binomial predictive chance of >=10 FP on 89 new normals."}
            ],
            "speaker_notes": "Emphasize the Wilson CI on FPR and explain why 11.24% test FPR vs 5% validation nominal target does not automatically prove domain shift."
        },
        {
            "id": "slide_08",
            "slide_order": 8,
            "layout": "text_and_metrics",
            "title": "AUDIT002 — Reproducibility & Candidate Similarity",
            "subtitle": "Bitwise Bank Match & 15 Strong Train–Test Normal Candidates",
            "blocks": [
                {"type": "text", "content": "• Reproduction A: 0 prediction flips (max diff 4.997e-6).\n• Reproduction B: Fresh memory bank fit from 350 normals matched EXP001 bitwise (max abs diff = 0.0, 5,000 unique vectors).\n• Near-Duplicate Screening (844,350 pairs): 772 pHash<=4 candidates; 63 strong candidates overall, 15 strong train-test normal pairs (all 15 are TN). Excluding them shifts AUROC 0.997338 -> 0.997093, FPR 11.24% -> 13.51%."},
                {"type": "finding_card", "findingId": "F39"}
            ],
            "speaker_notes": "Highlight Insight I1: similarity dependence shifts the false-alarm denominator more visibly than headline AUROC."
        },
        {
            "id": "slide_09",
            "slide_order": 9,
            "layout": "two_column",
            "title": "EXP002 — Photometric Characteristics Investigation",
            "subtitle": "Class Brightness Difference & Corrected High-Intensity Mask Interpretation",
            "blocks": [
                {"type": "text", "content": "• Normal images (n=519) average 148.953 +/- 9.064 vs Defective (n=781) 138.557 +/- 8.568 (Cohen's d = 1.186).\n• Exploratory -mean_intensity achieves AUROC 0.81925 but collapses at Val P95 (FNR 86.68%, Balanced Acc 56.10%).\n• Simpson's pattern: within each class, contrast correlates positively with PatchCore score (r=+0.4256 normal, +0.4139 defective)."},
                {"type": "finding_card", "findingId": "F01"}
            ],
            "speaker_notes": "Point directly to Finding F01 / Insight I8: gray >= 116 selects 99.57% of background corner pixels, so EXP002 does NOT isolate the physical object or prove acquisition bias."
        },
        {
            "id": "slide_10",
            "slide_order": 10,
            "layout": "text_and_metrics",
            "title": "EXP003 — Paired Synthetic Photometric Stress-Test Design",
            "subtitle": "870 Source Images x 15 Unique Conditions = 13,050 Paired Evaluations",
            "blocks": [
                {"type": "text", "content": "• Note: Directory '004_illumination_shift_stress_test' corresponds strictly to EXP003 (EXP004 is NOT authorized).\n• Frozen EXP001 checkpoint and fixed tau = 2.367706 across all 15 unique conditions (reference_1.00 + 6 brightness + 4 gamma + 4 contrast).\n• Transforms run in memory on [0,1] float32 before np.round uint8 quantization and PIL Bilinear 256x256 resize.\n• Status: Exploratory diagnostic benchmark on the previously inspected 870-image test set."},
                {"type": "claim_badge", "claimId": "C11", "label": "Paired Synthetic Darkening"}
            ],
            "speaker_notes": "Clarify that 13,050 evaluations represent 15 repeated conditions on 870 source images, not 13,050 independent industrial inspections."
        },
        {
            "id": "slide_11",
            "slide_order": 11,
            "layout": "scientific_chart",
            "title": "Key Robustness Results: Ranking vs. Fixed-Threshold Transfer",
            "subtitle": "Interactive Explorer Across Brightness, Gamma, and Contrast Conditions",
            "blocks": [
                {"type": "interactive_exp003_chart", "defaultFamily": "brightness", "defaultConditionId": "brightness_0.60"},
                {"type": "text", "content": "• Brightness 0.60: AUROC stays 0.99623, yet FPR quadruples 11.24% -> 43.82% (+32.58 pp, 29 TN->FP).\n• Brightness 1.10 / 1.25 / 1.40: AUROC drops 0.87357 / 0.49320 / 0.42535; FPR reaches 49.44% / 100% / 100%.\n• Contrast 1.15 / 1.30: FPR jumps to 80.90% / 100.00% even while Contrast 1.30 retains AUROC 0.86799."}
            ],
            "speaker_notes": "Use the interactive family selector during the live supervisor meeting to compare brightness, gamma, and contrast curves, and drill down to condition metrics if asked."
        },
        {
            "id": "slide_12",
            "slide_order": 12,
            "layout": "image_comparison",
            "title": "Image-Level Failure & Map-Shift Examples",
            "subtitle": "Visualizing TN -> FP Transitions and Uncalibrated Heatmap Shifts",
            "blocks": [
                {"type": "anomaly_heatmap", "imageId": "casting_512x512_ok_front_cast_ok_0_5728", "conditionId": "brightness_0.60"},
                {"type": "anomaly_heatmap", "imageId": "casting_512x512_ok_front_cast_ok_0_8113", "conditionId": "brightness_1.40"}
            ],
            "speaker_notes": "Point out that on cast_ok_0_5728 (brightness_0.60), raw patch max (2.3994) exceeds tau=2.36771 while smoothed map max (2.2245) stays below tau — demonstrating why heatmaps cannot be read as pixel probabilities."
        },
        {
            "id": "slide_13",
            "slide_order": 13,
            "layout": "scientific_findings",
            "title": "Independent Scientific Review Summary",
            "subtitle": "40 Findings Across EXP001–EXP003 (0 Critical Numerical Invalidations)",
            "blocks": [
                {"type": "text", "content": "Severity Breakdown (register_summary.json):\n• 0 Critical errors invalidating primary numbers\n• 14 MAJOR (model naming, foreground mask, causal overclaiming, physical independence, P95 guarantee, heatmap localization, exploratory status)\n• 16 MODERATE | 3 MINOR | 2 INFORMATIONAL | 5 POSITIVE FINDINGS"},
                {"type": "finding_card", "findingId": "F35"},
                {"type": "finding_card", "findingId": "F08"}
            ],
            "speaker_notes": "Emphasize that an independent review confirmed all quantitative tables while preventing us from defending unsupported causal claims."
        },
        {
            "id": "slide_14",
            "slide_order": 14,
            "layout": "text_and_metrics",
            "title": "Additional Scientific Insights (I1–I8)",
            "subtitle": "Operational Nuances Beyond Headline Averages",
            "blocks": [
                {"type": "text", "content": "• I1: Candidate exclusion mainly elevates FPR (11.24% -> 13.51%), barely touching AUROC (0.9971).\n• I2–I3: 83/89 normal images fail in at least one non-saturated condition; proximity to tau drives flips while score drift varies independently.\n• I4: All-positive collapse (FPR=100%, Balanced Acc=50%) still displays FNR=0% and F1=94.61%.\n• I5: 772/781 defectives stay positive, yet median max score shift is 0.4903 and max patch location moves.\n• I7: Contrast 0.85 reduction (FPR 3.37%, Holm p=0.125) is exploratory only, not a validated mitigation."}
            ],
            "speaker_notes": "Highlight I4 in particular as a critical defense talking point: high F1 and 0% FNR during 100% FPR collapse is an artifact of 89.77% defective prevalence."
        },
        {
            "id": "slide_15",
            "slide_order": 15,
            "layout": "two_column",
            "title": "Corrected Scientific Interpretations",
            "subtitle": "Replacing Unestablished Narratives with Evidence-Bounded Statements",
            "blocks": [
                {"type": "text", "content": "Avoid / Retracted:\n• 'Faithful PatchCore reproduction'\n• 'Guaranteed zero data leakage'\n• 'Two distinct fundamental mechanisms proven'\n• 'Clipping is the primary cause'\n• 'Otsu mask isolates impeller foreground'\n• 'P95 guarantees 5% unseen FPR'\n• 'Demonstrates factory domain generalization'"},
                {"type": "text", "content": "Evidence-Supported Replacement:\n• 'Simplified PatchCore (1.395% coreset, 1-NN L2)'\n• 'No detected exact-duplicate leakage (15 strong candidates)'\n• 'Two descriptive axes: ranking vs fixed-threshold transfer'\n• 'Clipping co-varies with mean/contrast/quantization'\n• 'High-intensity pixel subset (I >= 116)'\n• 'Empirical characterization on synthetic JPEG perturbations'"}
            ],
            "speaker_notes": "Walk through this side-by-side table explicitly so the supervisor sees exact alignment with scientific rigor."
        },
        {
            "id": "slide_16",
            "slide_order": 16,
            "layout": "limitations",
            "title": "Current Methodological Limitations",
            "subtitle": "Transparent Boundaries of Evidence",
            "blocks": [
                {"type": "text", "content": "1. Dataset Provenance: No component serial IDs, batch/exposure metadata, or expert-audited defect taxonomy.\n2. Small Normal Reference: n=80 validation and n=89 test normals create wide threshold & FPR uncertainty.\n3. No Ground-Truth Masks: Pixel localization accuracy cannot be quantified.\n4. Exploratory Reuse: EXP002 and EXP003 analyze the already-inspected 870-image test split.\n5. Digital vs Physical Gap: Global JPEG scaling != physical factory illumination, shadows, or auto-exposure."}
            ],
            "speaker_notes": "Present these limitations openly as part of S1 scientific maturity rather than weaknesses to hide."
        },
        {
            "id": "slide_17",
            "slide_order": 17,
            "layout": "discussion",
            "title": "Discussion Questions for the Supervisor",
            "subtitle": "Academic Decisions Needed Before Finalizing Thesis Scope",
            "blocks": [
                {"type": "text", "content": "1. Scope Sufficiency: Is the tightened empirical characterization study (ranking vs fixed-threshold stability of Simplified PatchCore under synthetic perturbations, with corrected theory & literature positioning) sufficient for an S1 thesis contribution?\n2. If EXP004 Mitigation Is Requested: Should we establish a fresh non-overlapping validation/confirmatory protocol (including group-aware candidate grouping and controlled severity-matched perturbations) before running any preprocessing mitigation?\n3. Literature Positioning: Confirm framing relative to Farady et al. (2023), Lim et al. (2025), MVTec-C, and TRAC-AD (2026)."}
            ],
            "speaker_notes": "This slide turns the meeting into a structured decision session rather than a defensive status check."
        },
        {
            "id": "slide_18",
            "slide_order": 18,
            "layout": "decisions_status",
            "title": "Current Research Status & Pending Human Decisions",
            "subtitle": "EXP004 Remains Strictly Unauthorized Pending Formal Approval",
            "blocks": [
                {"type": "text", "content": "• Completed & Verified: Dataset integrity (1,300), EXP001 (AUROC 0.99734), AUDIT002 (bitwise bank match), EXP002, EXP003 (15 conditions / 13,050 evaluations), Independent Scientific Review.\n• Ready Now: Preliminary supervisor meeting and presentation.\n• Pending Human Decisions in Lab:\n  - DEC_PENDING_01: Reframe working title & question\n  - DEC_PENDING_02: Approve reviewer wording corrections\n  - DEC_PENDING_03: Authorize or defer EXP004"}
            ],
            "speaker_notes": "Conclude by showing that snapshots and meeting notes can be frozen directly inside Lab once the supervisor gives feedback."
        }
    ]
    return {
        "id": "pres_supervisor_casting_review_01",
        "title": "Supervisor Briefing: Simplified PatchCore Stability & Independent Review",
        "subtitle": "Complete S1 Research Evidence Synthesis (Phases A–E, EXP001–EXP003, REVIEW001)",
        "description": "Interactive hybrid presentation replacing routine PowerPoint decks for formal university supervisor meetings.",
        "slides": slides,
    }


def get_initial_draft_meeting() -> Dict[str, Any]:
    return {
        "id": "meeting_draft_next_supervisor",
        "title": "Draft Agenda: Next Supervisor Consultation (Post-EXP003 & Independent Review)",
        "meeting_date": None,  # Do NOT invent a meeting date
        "supervisor_name": "",
        "status": "draft",
        "presentation_id": "pres_supervisor_casting_review_01",
        "snapshot_id": None,
        "research_status_summary": "Preliminary progress ready for presentation. EXP001, AUDIT002, EXP002, EXP003, and Independent Scientific Review completed. EXP004 not authorized.",
        "agenda": [
            {"order": 1, "topic": "Dataset suitability, CC BY-NC-ND 4.0 restriction, and 15 repeated-capture candidates", "duration_min": 5, "confirmed": False},
            {"order": 2, "topic": "Simplified PatchCore classification vs official PatchCore paper & repository", "duration_min": 5, "confirmed": False},
            {"order": 3, "topic": "EXP001 baseline metrics (AUROC 0.99734, FPR 11.24% with Wilson CI [6.22%, 19.46%])", "duration_min": 5, "confirmed": False},
            {"order": 4, "topic": "EXP003 photometric stress-test results: ranking stability vs fixed-threshold collapse", "duration_min": 10, "confirmed": False},
            {"order": 5, "topic": "Important reviewer corrections (high-intensity mask I>=116, P95 uncertainty, uncalibrated heatmaps, causal scope)", "duration_min": 10, "confirmed": False},
            {"order": 6, "topic": "S1 thesis scope & contribution decision: empirical characterization vs pre-registered EXP004", "duration_min": 10, "confirmed": False},
        ],
        "discussion_notes": "[DRAFT] Agenda compiled from verified artifacts and Independent Scientific Review recommendations. Confirm date, supervisor name, and agenda items prior to meeting.",
        "supervisor_feedback": "",
        "requested_revisions": [],
        "decision_ids": ["DEC_PENDING_01", "DEC_PENDING_02", "DEC_PENDING_03"],
        "action_items": [
            {"id": "act_1", "owner": "Researcher", "task": "Confirm meeting date and freeze Presentation Snapshot before meeting", "status": "pending"},
            {"id": "act_2", "owner": "Researcher & Supervisor", "task": "Resolve DEC_PENDING_01, DEC_PENDING_02, and DEC_PENDING_03", "status": "pending"},
        ],
        "evidence_refs": ["EXP001", "AUDIT002", "EXP002", "EXP003", "REVIEW001"],
    }
