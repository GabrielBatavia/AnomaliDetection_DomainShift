# EVIDENCE MANIFEST — FASE LANJUTAN (EVIDENCE MANIFEST 02)
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Tanggal:** 30 November 2026  

---

## Ketertelusuran Setiap Klaim Numerik ke Artefak Tersimpan

| Klaim / Temuan Ilmiah | Nilai Terverifikasi | Sumber Bukti Primer |
| :--- | :---: | :--- |
| **Hash & Imutabilitas Artefak EXP001** | 21 file terkunci SHA-256 | [EXP001_ORIGINAL_ARTIFACT_MANIFEST.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/EXP001_ORIGINAL_ARTIFACT_MANIFEST.json) |
| **Lisensi Resmi Kaggle** | `CC BY-NC-ND 4.0` (v2, 104.708.903 B) | [kaggle_metadata_evidence.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/kaggle_metadata_evidence.json) |
| **Struktur Kanal 1.300 Citra Asli** | 1.300 RGB 3-ch, `max_channel_diff=0` | [dataset_integrity_verification.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/dataset_integrity_verification.json) |
| **Rekomputasi Metrik EXP001** | AUROC `0.997338`, AP `0.999701`, 0 selisih 5-dp | [recomputed_metrics.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/recomputed_metrics.json), [metric_verification.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/metric_verification.csv) |
| **Rasio Coreset Efektif EXP001** | $5.000 / 358.400 = 1{,}395\%$ | [checkpoint_inspection.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/checkpoint_inspection.json), [PATCHCORE_IMPLEMENTATION_AUDIT_ID.md](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/PATCHCORE_IMPLEMENTATION_AUDIT_ID.md) |
| **Kandidat pHash $d_H \le 4$** | 772 total; 310 lintas-split; 148 train-test; 50 lintas-label | [near_duplicate_summary.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/near_duplicate_summary.json), [near_duplicate_review.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/near_duplicate_review.csv) |
| **Kandidat *Repeated Capture* Train–Test** | 15 kuat ($\text{SSIM}_0$ s.d. `0.9405`), 26 ambigu | [near_duplicate_summary.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/near_duplicate_summary.json) |
| **Reproduksi A (Inferensi Checkpoint)** | Max diff `4.997e-6`, 0 flip | [reproA_summary.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/002_baseline_reproduction/reproduction_a/reproA_summary.json) |
| **Reproduksi B (Bank Memori Baru)** | `max_mb_diff = 0.0`, $\tau_B = 2.367706$, 0 flip | [reproB_summary.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/002_baseline_reproduction/reproduction_b/reproB_summary.json) |
| **Skala Peta Panas Bersama Validasi** | `vmin=1.17`, `vmax=3.79` | [heatmap_scale_config.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/heatmap_scale_config.json) |
| **EXP002 Perbedaan Kecerahan Kelas** | Normal `148.953` vs Def `138.557` ($d=1.186$) | [statistical_tests.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/003_photometric_bias_analysis/statistical_tests.csv) |
| **EXP002 Diagnostik `-mean_intensity`** | AUROC `0.81925`, FNR `86.68%`, BalAcc `56.10%` | [diagnostic_baseline_metrics.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/003_photometric_bias_analysis/diagnostic_baseline_metrics.csv) |
| **EXP002 Korelasi Kontras Intra-Kelas** | Normal $r=+0.4256$; Defektif $r=+0.4139$ | [correlation_results.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/003_photometric_bias_analysis/correlation_results.csv) |
| **EXP003 `brightness_0.60`** | AUROC `0.99623`, FPR `43.82%` ($+32.58$ pp) | [condition_metrics.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/condition_metrics.csv), [metric_differences.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/metric_differences.csv) |
| **EXP003 `brightness_1.10 / 1.25 / 1.40`** | AUROC `0.87357 / 0.49320 / 0.42535`, FPR `49.44% / 100% / 100%` | [condition_metrics.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/condition_metrics.csv), [image_quality_statistics.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/image_quality_statistics.csv) |
| **EXP003 `gamma_0.70 / 0.85 / 1.40`** | FPR `8.99% / 6.74% / 17.98%`, AUROC $\ge 0.9955$ | [condition_metrics.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/condition_metrics.csv) |
| **EXP003 `contrast_0.85 / 1.15 / 1.30`** | FPR `3.37% / 80.90% / 100.00%`, AUROC `0.99842 / 0.95098 / 0.86799` | [condition_metrics.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/condition_metrics.csv) |
| **EXP003 Uji Statistik & Bootstrap CI** | Wilcoxon, McNemar, 2.000 Bootstrap CI | [statistical_results.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/statistical_results.csv), [confidence_intervals.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/confidence_intervals.csv) |
