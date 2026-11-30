# EXPERIMENT LOG — FASE LANJUTAN (AUDIT002, EXP002, EXP003)
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Tanggal:** 30 November 2026  

---

## 1. Kronologi Eksekusi Eksperimen Lanjutan

| Tahap / Script | Target Direktori Output | Durasi / Status | Catatan Teknis & Penanganan Kendala |
| :--- | :--- | :---: | :--- |
| `scripts/audit002_part1_preserve_and_dataset.py` | `outputs/audit002/` | Sukses | Mengunci hash SHA-256 `EXP001`, memverifikasi 1.300 citra RGB kanal identik (`max_interchannel_diff=0`), merekomputasi metrik `EXP001` (cocok 5 desimal), dan memeriksa isi checkpoint `EXP001`. |
| Kueri `kagglesdk DatasetApiService.GetDataset` | `outputs/audit002/kaggle_metadata_evidence.json` | Sukses | Memverifikasi lisensi resmi Kaggle **CC BY-NC-ND 4.0** (`version 2`, `104.708.903 bytes`). |
| `scripts/audit002_part2_near_duplicates.py` | `outputs/audit002/near_duplicate_*` | Optimasi & Sukses | Versi awal memakai `scipy.ndimage.rotate` CPU dibatalkan (`task-418`) dan diganti OpenCV C++ `cv2.warpAffine`/`cv2.GaussianBlur` (`task-447`). Memindai 844.350 pasangan; terverifikasi 772 kandidat pHash, 310 lintas-split, 148 train–test, 50 lintas-label. |
| `scripts/audit002_part3_reproduction.py` | `experiments/002_baseline_reproduction/`, `outputs/audit002/corrected_heatmaps/` | Sukses | Reproduksi A (`max_diff=5.0e-6`, 0 flip); Reproduksi B (`max_mb_diff=0.0` *bitwise match*, 0 flip) dengan metadata provenance penuh; 28 panel skala tetap (`[1.17, 3.79]`) dirender. |
| `scripts/run_exp002_photometric_bias.py` | `experiments/003_photometric_bias_analysis/` | Sukses | Ekstraksi fitur fotometrik 1.300 citra + *foreground* Otsu latih ($116.0$), uji Welch & Mann-Whitney Holm-corrected, 4 baseline diagnostik fotometrik, korelasi per kelas, 5 grafik. |
| `scripts/smoke_test_exp003.py` | `experiments/004_illumination_shift_stress_test/smoke_test_exp003.json` | Sukses | Terdeteksi selisih `0.02739` pada `TF.resize(float32)` vs `0.000116` pada `PIL Resize`; jalur `PIL Resize` dipilih untuk konsistensi persis dengan `EXP001`. |
| `scripts/run_exp003_illumination_shift.py` | `experiments/004_illumination_shift_stress_test/` | Sukses (805.8 dtk) | 15 kondisi unik $\times$ 870 citra = 13.050 inferensi berpasangan, 2.000 *stratified bootstrap*, Wilcoxon & McNemar Holm-corrected, 10 figur, panel visual & `.npz` peta mentah. |

---

## 2. Ringkasan Artefak Kunci per Eksperimen

- **AUDIT002:** [AUDIT002_FINAL_REPORT_ID.md](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/AUDIT002_FINAL_REPORT_ID.md)
- **EXP001 Reproduction:** [reproA_summary.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/002_baseline_reproduction/reproduction_a/reproA_summary.json), [reproB_summary.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/002_baseline_reproduction/reproduction_b/reproB_summary.json)
- **EXP002 Photometric Bias:** [EXP002_REPORT_ID.md](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/003_photometric_bias_analysis/EXP002_REPORT_ID.md)
- **EXP003 Illumination Shift:** [EXP003_REPORT_ID.md](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/EXP003_REPORT_ID.md)
