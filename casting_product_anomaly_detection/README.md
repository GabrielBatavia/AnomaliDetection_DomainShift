# Deteksi Anomali Visual Produk Cor Industri Menggunakan PatchCore
### *Industrial Casting Product Anomaly Detection — Penelitian Skripsi S1*

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.5.1%2Bcu121-ee4c2c.svg)](https://pytorch.org/)
[![Dataset](https://img.shields.io/badge/Dataset-Casting%20Product%20(Kaggle)-orange.svg)](https://www.kaggle.com/datasets/ravirajsinh45/real-life-industrial-dataset-of-casting-product/data)
[![Model](https://img.shields.io/badge/Model-PatchCore%20(CVPR%202022)-purple.svg)](https://arxiv.org/abs/2106.08265)
[![Image AUROC](https://img.shields.io/badge/Image%20AUROC-99.73%25-brightgreen.svg)]()
[![Average Precision](https://img.shields.io/badge/Average%20Precision-99.97%25-brightgreen.svg)]()

---

## 1. Ringkasan Eksekutif

Repositori ini memuat implementasi ilmiah lengkap, dapat direproduksi (*clean-room reproducible*), dan terdokumentasi secara transparan untuk **Deteksi Anomali Visual Produk Cor Industri** (*submersible pump impeller*) menggunakan arsitektur **PatchCore** (*Roth et al., CVPR 2022*).

Penelitian ini mematuhi protokol riset ketat:
1. **Normal-Only Learning:** Pelatihan bank memori fitur hanya menggunakan citra produk normal tanpa cacat (`ok_front`).
2. **Anti-Kebocoran Data (Zero Leakage):** Menggunakan koleksi tidak teraugmentasi murni (`casting_512x512`) sebanyak 1.300 citra. Koleksi augmentasi `casting_data` dieksklusi karena terbukti mengandung 64 kelompok duplikat eksak.
3. **Kalibrasi Ambang Batas Murni:** Threshold operasional ($\tau = 2.36771$) dikalibrasi secara eksklusif dari persentil ke-95 himpunan validasi normal, melarang keras manipulasi threshold berbasis label data uji (*zero test-peeking*).

---

## 2. Hasil Kuantitatif Baseline Terverifikasi (EXP001)

Dievaluasi pada 870 citra uji tidak teraugmentasi (89 normal, 781 defek):

| Metrik Evaluasi | Nilai Capaian | Keterangan / Implikasi Ilmiah |
| :--- | :---: | :--- |
| **Image-level AUROC** | **99.73%** | Kemampuan diskriminasi pemisahan distribusi normal vs defek |
| **Average Precision (AP)** | **99.97%** | Ketahanan ranking anomali terhadap ketidakseimbangan kelas uji |
| **Akurasi Klasifikasi** | **98.16%** | Akurasi operasional pada ambang batas terkalibrasi $\tau = 2.36771$ |
| **Balanced Accuracy** | **94.00%** | Rata-rata akurasi seimbang antar-kelas |
| **Recall Defek / Sensitivitas** | **99.23%** | **775 dari 781 produk cacat berhasil dicegat** |
| **Spesifisitas Normal** | **88.76%** | 79 dari 89 produk normal berhasil diloloskan |
| **Laju Lolos Cacat (FNR)** | **0.77%** | Hanya 6 defek mikro yang lolos (*escape rate* $< 1\%$) |
| **Laju Alarm Palsu (FPR)** | **11.24%** | 10 sampel normal memicu alarm palsu akibat pantulan cahaya (*glare*) |
| **Confusion Matrix** | **79 TN / 10 FP / 6 FN / 775 TP** | 870 total sampel uji |

---

## 3. Struktur Direktori Proyek

```text
casting_product_anomaly_detection/
├── README.md                                 # Dokumentasi utama proyek
├── requirements.txt                          # Spesifikasi dependensi pip
├── .gitignore                                # Proteksi eksklusi biner & model
├── configs/                                  # Konfigurasi model
├── data/
│   ├── raw/                                  # Data mentah tidak terkompresi (read-only)
│   ├── archives/                             # Arsip zip orisinal (SHA-256 terverifikasi)
│   ├── manifests/                            # dataset_manifest.csv & download_manifest.json
│   ├── splits/                               # train.csv, validation.csv, test.csv
│   └── processed/                            # Data pra-pemrosesan
├── src/
│   ├── dataset/dataset.py                    # PyTorch Dataset loader
│   ├── models/patchcore.py                   # Arsitektur PatchCore & Coreset
│   ├── evaluation/metrics.py                 # Perhitungan AUROC, AP, F1, Matrix
│   └── visualization/                        # Modul plotting
├── scripts/
│   ├── inspect_env.py                        # Audit hardware & GPU
│   ├── download_dataset.py                   # Unduh resmi via kagglehub
│   ├── verify_download.py                    # Verifikasi integritas & hashing
│   ├── audit_dataset.py                      # Audit duplikasi & pHash 8.648 citra
│   ├── visual_analysis.py                    # Lembar kontak 50-sampel & distribusi
│   ├── create_splits.py                      # Pemisahan split deterministik (seed 42)
│   ├── smoke_test.py                         # Unit testing pipeline (7 gerbang)
│   └── run_baseline_experiment.py            # Eksekutor eksperimen baseline EXP001
├── references/
│   ├── REFERENCE_REGISTER.md                 # Register 5 literatur utama
│   ├── LITERATURE_COMPARISON.csv             # Matriks komparasi studi terdahulu
│   └── code_references/                      # Register codebase publik
├── experiments/
│   └── 001_patchcore_baseline/               # Artefak, prediksi, checkpoint EXP001
├── outputs/
│   ├── data_audit/                           # Laporan audit, statistik, duplikat
│   ├── visualizations/                       # Lembar kontak & 14 panel visual
│   └── reports/                              # Laporan visual baseline
├── checkpoints/                              # Checkpoint model serialisasi
├── logs/                                     # Log eksekusi & smoke test report
├── tests/                                    # Pengujian modul
└── docs/                                     # Dokumentasi ilmiah lengkap
    ├── ENVIRONMENT_REPORT.md                 # Laporan audit lingkungan
    ├── DATASET_SOURCE.md                     # Asal-usul & provenance dataset
    ├── DATASET_LICENSE.md                    # Lisensi CC BY-NC 4.0
    ├── LANDASAN_TEORI_PATCHCORE_ID.md        # Teori formal matematis PatchCore
    ├── VISUAL_DATASET_ANALYSIS_ID.md         # Analisis visual untuk pembimbing
    ├── RESEARCH_MASTER_DOCUMENT_ID.md        # Dokumen induk riset komprehensif
    ├── RESEARCH_DECISION_LOG.md              # Log 7 keputusan ilmiah strategis
    ├── EXPERIMENT_LOG.md                     # Kronologi eksekusi & penanganan error
    ├── EVIDENCE_MANIFEST.md                  # Bukti penelusuran seluruh klaim angka
    └── SUPERVISOR_PROGRESS_REPORT_ID.md      # Laporan kemajuan untuk dosen pembimbing
```

---

## 4. Cara Menjalankan (*Reproducibility Guide*)

```bash
# 1. Jalankan audit lingkungan
python scripts/inspect_env.py

# 2. Jalankan audit dataset & deteksi duplikat
python scripts/audit_dataset.py

# 3. Jalankan visualisasi lembar kontak
python scripts/visual_analysis.py

# 4. Bangun split dataset anti-kebocoran
python scripts/create_splits.py

# 5. Jalankan smoke testing pipeline
python scripts/smoke_test.py

# 6. Eksekusi eksperimen baseline EXP001
python scripts/run_baseline_experiment.py
```
