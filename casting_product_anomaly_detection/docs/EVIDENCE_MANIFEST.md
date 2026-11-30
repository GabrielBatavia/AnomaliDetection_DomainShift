# EVIDENCE MANIFEST (BUKTI ILMIAH TERVERIFIKASI)
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Tanggal:** 30 November 2026  
**Standar Integritas:** Setiap klaim numerik wajib dapat ditelusuri ke file manifes, checkpoint, log, atau artefak biner pada filesystem lokal.

---

## 1. Daftar Bukti Klaim Numerik

| Klaim Numerik Ilmiah | Nilai Klaim | File Sumber Bukti Primer | Baris / Kunci Data |
| :--- | :---: | :--- | :--- |
| **Kapasitas Penyimpanan Bebas Drive F:** | 103.89 GB | `docs/ENVIRONMENT_REPORT.md` | Bagian 2 (Storage Audit) |
| **Spesifikasi VRAM GPU Host:** | 6.00 GB | `docs/ENVIRONMENT_REPORT.md` | Bagian 3 (Hardware Audit) |
| **Hash SHA-256 Arsip Unduhan Asli:** | `46c89ab...` | `data/manifests/download_manifest.json` | Kunci: `archive_sha256` |
| **Ukuran Arsip Dataset Preservasi:** | 99.77 MB | `data/manifests/download_manifest.json` | Kunci: `archive_size_bytes` |
| **Jumlah Total Citra Ter-audit:** | 8.648 citra | `outputs/data_audit/dataset_statistics.json` | Kunci: `total_images_inspected` |
| **Jumlah Citra Koleksi `casting_512x512`:** | 1.300 citra | `data/manifests/dataset_manifest.csv` | Filter `dataset_collection == "casting_512x512"` |
| **Jumlah Citra Normal (`ok_front`):** | 519 citra | `outputs/data_audit/dataset_statistics.json` | `collections.casting_512x512.ok_front` |
| **Jumlah Citra Defek (`def_front`):** | 781 citra | `outputs/data_audit/dataset_statistics.json` | `collections.casting_512x512.def_front` |
| **Duplikat Eksak di `casting_512x512`:** | 0 citra | `outputs/data_audit/exact_duplicates.csv` | Filter `dataset_collection == "casting_512x512"` |
| **Duplikat Eksak di `casting_data`:** | 64 kelompok | `outputs/data_audit/dataset_statistics.json` | Kunci: `exact_duplicate_groups_total` |
| **Jumlah Sampel Himpunan Latih:** | 350 normal | `data/splits/split_verification.json` | `split_summary.train.normal` |
| **Jumlah Defek di Himpunan Latih:** | 0 defek | `data/splits/split_verification.json` | `split_summary.train.defective` |
| **Jumlah Sampel Validasi Normal:** | 80 normal | `data/splits/split_verification.json` | `split_summary.validation.normal` |
| **Jumlah Sampel Uji (Total):** | 870 citra | `data/splits/split_verification.json` | `split_summary.test.total` (89 normal + 781 defek) |
| **Kapasitas Bank Memori Coreset $K$:** | 5.000 vektor | `experiments/001_patchcore_baseline/config.yaml` | `model.coreset_target_capacity` |
| **Ambang Batas Keputusan $\tau$:** | 2.36771 | `experiments/001_patchcore_baseline/threshold.json` | Kunci: `threshold_value` |
| **Image AUROC Baseline:** | **99.73%** | `experiments/001_patchcore_baseline/metrics.json` | Kunci: `auroc` (0.99734) |
| **Average Precision (AP) Baseline:** | **99.97%** | `experiments/001_patchcore_baseline/metrics.json` | Kunci: `average_precision` (0.99970) |
| **Akurasi Klasifikasi Baseline:** | **98.16%** | `experiments/001_patchcore_baseline/metrics.json` | Kunci: `accuracy` (0.98161) |
| **Sensitivitas / Recall Defek:** | **99.23%** | `experiments/001_patchcore_baseline/metrics.json` | Kunci: `recall_sensitivity` (0.99232) |
| **Spesifisitas Normal:** | **88.76%** | `experiments/001_patchcore_baseline/metrics.json` | Kunci: `specificity` (0.88764) |
| **Skor F1 Baseline:** | **98.98%** | `experiments/001_patchcore_baseline/metrics.json` | Kunci: `f1_score` (0.98978) |
| **Laju Alarm Palsu (FPR):** | **11.24%** | `experiments/001_patchcore_baseline/metrics.json` | Kunci: `false_positive_rate` (0.11236) |
| **Laju Lolos Cacat (FNR):** | **0.77%** | `experiments/001_patchcore_baseline/metrics.json` | Kunci: `false_negative_rate` (0.00768) |
| **Matriks Konfusi (TN / FP / FN / TP):** | 79 / 10 / 6 / 775 | `experiments/001_patchcore_baseline/metrics.json` | Objek: `confusion_matrix` |

---

## 2. Integritas Penelusuran Biner (*Binary Traceability*)

Setiap baris prediksi pada 870 sampel uji tercatat secara individual pada:
`experiments/001_patchcore_baseline/predictions.csv`  
Kolom meliputi:
- `image_id`: ID unik gambar.
- `original_filename`: Nama file asli.
- `relative_path`: Path relatif dari root proyek.
- `ground_truth_class`: Kelas riil (`normal` / `defective`).
- `numeric_label`: Label angka ($0$ untuk normal, $1$ untuk defek).
- `anomaly_score`: Skor anomali kontinu jarak Euclidean patch maksimum.
- `calibrated_threshold`: Nilai ambang batas $\tau = 2.36771$.
- `predicted_label`: Prediksi biner ($1$ jika skor $\ge \tau$, else $0$).
- `is_correct`: Flag kebenaran prediksi (`True` / `False`).
- `inference_time_ms`: Waktu inferensi per citra (rata-rata $\approx 18.2\text{ ms}$).
