# Deteksi Anomali Visual Industri di Bawah Pergeseran Domain (Domain Shift)
### *Analisis Ketahanan dan Peningkatan Model PatchCore terhadap Perubahan Pencahayaan dan Geometri Rasio Aspek pada Dataset MVTec AD 2*

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.5.1%2Bcu121-ee4c2c.svg)](https://pytorch.org/)
[![Tests](https://img.shields.io/badge/Tests-18%2F18%20Passed-brightgreen.svg)]()
[![Dataset](https://img.shields.io/badge/Dataset-MVTec%20AD%202%20(IJCV%202026)-orange.svg)](https://www.mvtec.com/research-teaching/datasets/mvtec-ad-2)
[![Model](https://img.shields.io/badge/Model-PatchCore%20(CVPR%202022)-purple.svg)](https://arxiv.org/abs/2106.08265)
[![License](https://img.shields.io/badge/Research-S1%20Thesis%20Pilot-lightgrey.svg)]()

---

## 1. Ringkasan Eksekutif & Latar Belakang Penelitian

Dalam inspeksi visual manufaktur cerdas, model **Unsupervised Visual Anomaly Detection (UAD)** dilatih secara eksklusif menggunakan produk normal tanpa cacat (*good/nominal*) untuk mendeteksi berbagai bentuk kecacatan yang tak terduga saat inferensi. Model mutakhir berbasis representasi fitur memori lokal seperti **PatchCore** (*Roth et al., CVPR 2022*) membuktikan keunggulan deteksi dan lokalisasi cacat pada citra berlatar belakang statis.

Namun, implementasi di lini produksi nyata (*shop floor*) kerap mengalami penurunan performa drastis akibat **Pergeseran Domain (*Domain Shift*)**. Repositori ini mengkaji secara ilmiah dua fenomena pergeseran domain kritis menggunakan benchmark generasi terbaru **MVTec AD 2** (*Heckler-Kram et al., IJCV 2026*):
1. **Pergeseran Pencahayaan Fisik (*Illumination Shift*):** Variasi intensitas pencahayaan operasional (pencahayaan redup $0.75\times$, over-exposure terang $1.25\times$, dan gradien spasial) yang memicu pergeseran distribusi fitur dan lonjakan alarm palsu (*False Positive Rate* / FPR).
2. **Distorsi Geometri Rasio Aspek Citra (*Aspect Ratio Geometry Shift*):** Konvensi umum me-resize citra menjadi bujur sangkar ($256 \times 256$ atau $512 \times 512$) mendistorsi rasio aspek fisik produk asli (pada kategori `sheet_metal` memiliki rasio $4.0:1$ dengan resolusi asli $4224 \times 1056$). Distorsi bentuk geometris ini mendegradasi *receptive field* konvolusional dan lokalisasi defek.

Penelitian ini mengimplementasikan kerangka kerja eksperimen yang terisolasi, dapat direproduksi (*clean-room reproducible*), mematuhi protokol anti-data leakage secara ketat, serta mengonfirmasi signifikansi temuan melalui **Dekomposisi Formal Two-Way ANOVA**.

---

## 2. Metodologi & Arsitektur Sistem

### 2.1 Alur Deteksi PatchCore
- **Backbone Feature Extractor:** Wide-ResNet-50-2 yang telah dipra-latih pada ImageNet, mengekstraksi representasi fitur lokal pada `layer2` dan `layer3`.
- **Patch Embedding:** Menggabungkan representasi fitur multiskala dengan operasi adaptive average pooling bertetangga untuk menangkap konteks lokal sekitar piksel.
- **Minimax Greedy Coreset Subsampling:** Mereduksi redundansi representasi fitur normal menjadi bank memori padat berkapasitas tetap $K$ ($K = 5000$ patch features) berdimensi $1.536$ tanpa mengorbankan cakupan geometris ruang fitur.
- **Scoring & Local Anomaly Map:** Penentuan skor anomali gambar berbasis jarak nearest-neighbor berbobot $b$-nearest patches ($b=9$) dan pembentukan heatmap anomali spasial 2D beresolusi penuh.

```mermaid
flowchart LR
    A["Input Image (Original / Shifted)"] --> B["Backbone CNN (Wide-ResNet-50-2)"]
    B --> C["Local Patch Aggregation (layer2 + layer3)"]
    C --> D["Memory Bank Matching (Coreset K=5000)"]
    D --> E["Image Anomaly Score (NN Distance)"]
    D --> F["Pixel-level Anomaly Map (Heatmap 2D)"]
    E --> G["Validation-Calibrated Threshold (tau @ 95th perc)"]
    G --> H["Binary Classification: Normal / Anomaly"]
```

### 2.2 Protokol Ketat Anti-Kebocoran Data (Zero Data Leakage)
1. **Pembentukan Memory Bank Murni:** Hanya citra folder `train/good/` yang diizinkan untuk membentuk memory bank.
2. **Kapasitas Memori Seimbang ($K$ Identik):** Seluruh varian model (baseline vs varian augmentasi pencahayaan) dibatasi pada kapasitas memori persis sama ($K = 5000$) untuk mencegah bias kapasitas memori.
3. **Kalibrasi Ambang Batas Murni:** Threshold keputusan ($\tau$) dikalibrasi secara eksklusif dari **persentil ke-95 citra validasi normal** (`validation/good/`). Tidak ada citra uji (*test set*) yang digunakan untuk menentukan threshold maupun normalisasi skala.
4. **Uji Stres Berpasangan (*Paired Stress-Test*):** Setiap citra uji dievaluasi secara berpasangan pada kondisi `original`, `dark_075`, `bright_125`, dan `spatial_gradient` dengan threshold $\tau$ yang identik.

---

## 3. Temuan Ilmiah Utama & Analisis Statistik

### 3.1 Hasil Eksperimen Faktorial $2 \times 2$ (Rasio Aspek $\times$ Anggaran Piksel)
Eksperimen faktorial $2 \times 2$ dengan pencocokan anggaran piksel (*matched-pixel-budget*) dievaluasi pada dataset MVTec AD 2 `sheet_metal` (114 citra: 24 normal, 90 anomali) dengan 3 random seed independen:

| Anggaran Piksel | Rasio Aspek | Resolusi Input | Image AUROC | Pixel AUROC | AU-PRO @ 0.05 | AU-PRO @ 0.30 | Defect Recall (%) | False Positive Rate (%) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Rendah (65.536 px)** | Kotak (1:1, Squashed) | $256 \times 256$ | $0.7863 \pm 0.0298$ | $0.7371 \pm 0.0065$ | $0.0779 \pm 0.0030$ | $0.2155 \pm 0.0074$ | $41.48 \pm 8.04\%$ | $\mathbf{0.00 \pm 0.00\%}$ |
| **Rendah (65.536 px)** | Persegi Panjang (4:1) | $512 \times 128$ | $0.7753 \pm 0.0050$ | $0.8429 \pm 0.0023$ | $0.1411 \pm 0.0032$ | $0.3371 \pm 0.0078$ | $31.48 \pm 11.40\%$ | $\mathbf{0.00 \pm 0.00\%}$ |
| **Tinggi (262.144 px)** | Kotak (1:1, Squashed) | $512 \times 512$ | $0.7261 \pm 0.0093$ | $0.7726 \pm 0.0014$ | $0.1497 \pm 0.0009$ | $0.3659 \pm 0.0058$ | $37.41 \pm 6.70\%$ | $\mathbf{0.00 \pm 0.00\%}$ |
| **Tinggi (262.144 px)** | Persegi Panjang (4:1) | $1024 \times 256$ | $\mathbf{0.8869 \pm 0.0119}$ | $\mathbf{0.8518 \pm 0.0035}$ | $\mathbf{0.3068 \pm 0.0059}$ | $\mathbf{0.5525 \pm 0.0024}$ | $\mathbf{44.07 \pm 8.63\%}$ | $4.17 \pm 7.22\%$ |

### 3.2 Dekomposisi Formal Two-Way ANOVA
Dekomposisi varians inferensial formal membuktikan hubungan non-linear antara geometri citra dan anggaran piksel:

1. **Klasifikasi Level Citra (Image AUROC):**
   - **Efek Interaksi ($A \times B$) Mendominasi:** Menjelaskan **$51.19\%$ varians total** ($F = 77.77, p < 0.0001$).
   - *Interpretasi Ilmiah:* Menaikkan resolusi pada citra yang rasio aspeknya terdistorsi ($256\times 256 \to 512\times 512$) **menurunkan** Image AUROC sebesar $-0.0602$. Sebaliknya, menaikkan resolusi saat rasio aspek dijaga ($512\times 128 \to 1024\times 256$) **meningkatkan** Image AUROC secara signifikan sebesar $+0.1116$ ($0.7753 \to 0.8869$).
2. **Lokalisasi Level Piksel (Pixel AUROC):**
   - **Rasio Aspek Menjelaskan $92.31\%$ Varians Kuadrat Total** ($F = 1647.72, p < 0.0001$).
   - Menjaga bentuk geometris asli objek adalah faktor terpenting bagi akurasi segmentasi defek.
3. **AU-PRO @ 0.05 (Per-Region Overlap Penalty):**
   - Rasio Aspek menjelaskan $48.22\%$ varians, Anggaran Piksel menjelaskan $41.36\%$, dan Interaksi menjelaskan $10.02\%$ (seluruhnya $p < 0.0001$).
   - Terjadi lompatan fidelitas sebesar **$+293.8\%$** dari baseline squashed $256\times 256$ ($0.0779$) ke $1024\times 256$ ($0.3068$).

---

## 4. Struktur Direktori Repositori

```text
.
├── .gitignore                                           # Eksklusi model (*.pt), dataset mentah, cache
├── README.md                                            # Dokumentasi utama proyek & laporan riset
├── requirements.txt                                     # Spesifikasi dependensi pip (PyTorch cu121)
├── docs/                                                # Dokumentasi ilmiah & laporan hasil
│   ├── reports/
│   │   ├── PRE_SUPERVISOR_RESEARCH_REVIEW_ID.md        # Tinjauan riset komprehensif pra-bimbingan
│   │   ├── ASPECT_RATIO_ILLUMINATION_ABLATION_ID.md     # Analisis ablasi rasio aspek & pencahayaan
│   │   ├── CONTROLLED_GEOMETRY_ILLUMINATION_AUDIT_ID.md # Audit eksperimen geometri terkontrol
│   │   ├── EVIDENCE_MANIFEST.md                         # Manifest bukti ilmiah & checkpoint audit
│   │   ├── SUPERVISOR_SLIDES_OUTLINE_ID.md              # Outline slide presentasi bimbingan
│   │   ├── SUPERVISOR_SPEAKING_SCRIPT_ID.md             # Naskah presentasi akademik mahasiswa
│   │   ├── implementation_audit_and_reproducibility.md  # Audit implementasi kode & reproduksibilitas
│   │   ├── limitations_and_next_steps_id.md             # Batasan riset pilot & rencana lanjutan
│   │   └── pilot_findings_id.md                         # Rangkuman temuan pilot study
│   ├── results/
│   │   ├── VERIFIED_RESULTS_TABLE.csv                   # Tabel metrik terverifikasi lengkap
│   │   ├── paired_illumination_stress_summary.csv       # Ringkasan stres-tes pencahayaan berpasangan
│   │   ├── factorial_metrics_all.csv                    # Metrik faktorial lengkap 2x2
│   │   └── ablation_metrics_all.csv                     # Seluruh rekaman metrik ablasi
│   └── dataset_audit/
│       ├── sheet_metal_inventory.md                     # Audit inventaris dataset MVTec AD 2
│       └── sheet_metal_inventory.json                   # Metadata inventaris JSON
└── experiments/
    └── visual_patchcore_illumination/
        ├── environment.yml                              # Konfigurasi environment Conda
        ├── README.md                                    # Dokumentasi internal modul eksperimen
        ├── RUNBOOK.md                                   # Panduan eksekusi mandiri (Runbook)
        ├── configs/
        │   └── pilot.yaml                               # Parameter konfigurasi dataset & model
        ├── src/
        │   ├── audit_environment.py                     # Audit spesifikasi GPU, CUDA & storage
        │   ├── inspect_mvtec_ad2.py                     # Verifikasi struktur dataset & ground truth
        │   ├── run_patchcore.py                         # Ekstraksi fitur, coreset minimax & evaluasi
        │   ├── train_variants.py                        # Pelatihan varian augmentasi pencahayaan
        │   ├── generate_lighting.py                     # Operator transformasi pencahayaan deterministik
        │   ├── evaluate.py                              # Metrik AUROC, AU-PRO, FPR & Recall
        │   ├── compute_formal_anova.py                  # Analisis varians ANOVA Two-Way
        │   ├── pilot_orchestrator.py                    # Orkestrator eksekusi pipeline lengkap
        │   └── visualize.py                             # Pembangkit panel komparasi visual 2D
        └── tests/                                       # Suite Unit Test (18 pengujian mandiri)
            ├── test_aupro_metric.py                     # Uji matematis AU-PRO & overlap penalty
            ├── test_checkpoint_reproducibility.py       # Uji determinisme simpan/muat model
            ├── test_dataset_index.py                    # Uji pengindeksan dataset MVTec AD 2
            ├── test_lighting.py                         # Uji matematika intensitas & clipping
            ├── test_mask_defect_preservation.py         # Uji preservasi geometri mask cacat
            ├── test_memory_bank_capacity.py             # Uji batas kapasitas memori bank K
            ├── test_metrics.py                          # Uji metrik AUROC & penjaga kelas tunggal
            ├── test_no_leakage.py                       # Uji proteksi kebocoran data antar split
            ├── test_pairing.py                          # Uji integritas pasangan sampel uji
            ├── test_strict_dataset_guard.py             # Uji penjaga ketiadaan dataset eksternal
            └── test_thresholds.py                       # Uji kalibrasi threshold validasi normal
```

---

## 5. Panduan Instalasi & Persiapan Lingkungan

### 5.1 Kebutuhan Sistem Minimum
- **OS:** Windows 10/11 (64-bit) atau Linux Ubuntu 22.04+
- **GPU:** NVIDIA GPU dengan minimal 4 GB VRAM (Direkomendasikan RTX 3050 ke atas dengan CUDA 12.1+)
- **Python:** Versi 3.11.x

### 5.2 Instalasi Dependensi
```bash
# 1. Clone repositori
git clone https://github.com/GabrielBatavia/AnomaliDetection_DomainShift.git
cd AnomaliDetection_DomainShift

# 2. Buat virtual environment
python -m venv .venv

# 3. Aktifkan virtual environment
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate

# 4. Install dependensi PyTorch CUDA & pustaka pendukung
pip install -r requirements.txt
```

---

## 6. Panduan Eksekusi Langkah demi Langkah (Reproducibility Guide)

### 6.1 Menjalankan Unit Test (18 Pengujian)
Untuk memverifikasi keabsahan matematis metrik, pemisahan dataset tanpa kebocoran, dan invariansi fungsi:
```bash
pytest experiments/visual_patchcore_illumination/tests -v
```
*Hasil yang diharapkan: Seluruh 18 pengujian `PASSED`.*

### 6.2 Menjalankan Smoke Test Integrasi (Synthetic Fixtures)
Jika dataset resmi belum diekstrak, pipeline dapat diuji secara mandiri menggunakan modul sintetis otomatis:
```bash
python experiments/visual_patchcore_illumination/src/pilot_orchestrator.py \
  --config experiments/visual_patchcore_illumination/configs/pilot.yaml
```

### 6.3 Menjalankan Pipeline Penuh pada MVTec AD 2 Asli
Letakkan dataset MVTec AD 2 pada direktori yang diinginkan (misal `D:/Datasets/mvtec_ad2`), lalu jalankan:
```bash
python experiments/visual_patchcore_illumination/src/pilot_orchestrator.py \
  --config experiments/visual_patchcore_illumination/configs/pilot.yaml \
  --dataset-root "D:/Datasets/mvtec_ad2" \
  --category "sheet_metal"
```

### 6.4 Menjalankan Eksperimen Faktorial & Dekomposisi ANOVA
```bash
# Eksekusi eksperimen faktorial 2x2
python experiments/visual_patchcore_illumination/src/run_controlled_factorial_experiment.py

# Komputasi formal tabel ANOVA
python experiments/visual_patchcore_illumination/src/compute_formal_anova.py
```

---

## 7. Kebijakan Privasi Data & Model (.gitignore)

Sesuai instruksi dan etika saintifik:
- **Bobot Model (`.pt`, `.pth`, `.onnx`, dll.):** Tidak disimpan di dalam repositori Git karena ukuran biner yang besar (>790 MB). Seluruh bobot dapat direproduksi secara deterministik menggunakan skrip `train_variants.py` dengan seed yang terdokumentasi.
- **Dataset Mentah MVTec AD 2 (`*.tar.gz`, arsip gambar):** Memiliki lisensi riset MVTec dan diabaikan dari pelacakan versi Git melalui `.gitignore`.
- **Laporan & Metrik Terverifikasi:** Seluruh rekaman evaluasi metrik tabel numerik (`.csv`), dokumen tinjauan pembimbing (`.md`), dan inventaris dataset disertakan di folder `docs/` untuk transparansi audit akademik.

---

## 8. Sitasi & Referensi

1. **PatchCore:**  
   Roth, K., Pemula, L., Zepeda, J., Schölkopf, B., Brox, T., & Gehler, P. (2022). *Towards Total Recall in Industrial Anomaly Detection*. Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), 14318-14328.
2. **MVTec AD 2:**  
   Heckler-Kram, P., Bergmann, P., & Steger, C. (2026). *The MVTec AD 2 Dataset: Advanced Scenarios for Unsupervised Anomaly Detection*. International Journal of Computer Vision (IJCV).
3. **AU-PRO Metric:**  
   Bergmann, P., Batzner, K., Fauser, M., Sattlegger, D., & Steger, C. (2026). *The MVTec Anomaly Detection Dataset: A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection*. International Journal of Computer Vision (IJCV).

---

*Disusun oleh Gabriel Batavia — Proyek Riset Skripsi S1 Teknik Informatika / Kecerdasan Buatan (2026).*
