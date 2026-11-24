# Laporan Audit Implementasi & Reproduksibilitas PatchCore (MVTec AD 2)
**Analisis dan Peningkatan Robustness Model PatchCore terhadap Perubahan Pencahayaan pada Deteksi Anomali Visual Industri**

- **Target Kategori:** `sheet_metal` (MVTec AD 2)
- **Status Data Riil:** `BLOCKED` (Menunggu pengunduhan arsip resmi dari portal MVTec)
- **Status Implementasi Algoritma:** `IMPLEMENTED` & `VERIFIED` (18 unit tests passed)
- **Hardware Audit:** NVIDIA GeForce RTX 3050 Laptop GPU (6 GB VRAM), CUDA 12.1, Python 3.11.9, Host RAM 20 GB

---

## 1. Audit Implementasi PatchCore terhadap Metodologi Asli

Berikut adalah perbandingan matematis dan teknis implementasi di `src/run_patchcore.py` terhadap paper acuan PatchCore (Roth et al., CVPR 2022) dan MVTec AD 2 (Heckler-Kram et al., IJCV 2026):

| Komponen | PatchCore Asli (Roth et al., CVPR 2022) | Benchmark MVTec AD 2 (IJCV 2026) | Implementasi Proyek (`run_patchcore.py`) | Klasifikasi & Catatan Simplifikasi |
|---|---|---|---|---|
| **Backbone CNN** | Wide-ResNet-50-2 atau ResNet-50 (ImageNet-1k) | Ensemble multi-backbone (Wide-ResNet-50-2 + ResNet-50) | Single backbone: `wide_resnet50_2` (`Wide_ResNet50_2_Weights.DEFAULT`) | **Simplified Reproduction:** Menggunakan single backbone untuk membatasi konsumsi VRAM (< 4 GB) agar dapat dieksekusi stabil pada GPU 6 GB tanpa OOM. |
| **Hierarki Fitur** | Intermediate activation `layer2` & `layer3` | Intermediate activation `layer2` & `layer3` | Ekstraksi PyTorch hook pada `layer2` (512 ch) & `layer3` (1024 ch) | **Exact Match:** Menangkap fitur mid-level dan high-level secara seimbang. |
| **Penyelarasan Spasial & Smoothing** | Bilinear interpolation ke resolusi `layer2` + local avg pool ($3 \times 3$, stride 1, padding 1) | Local neighborhood pooling | Interpolasi bilinear `layer3` ke grid spasial `layer2`, dilanjutkan `F.avg_pool2d(kernel_size=3, stride=1, padding=1)`, lalu konkatenasi channel (total 1536 ch) | **Exact Match:** Penyelarasan patch multi-skala dan perataan neighborhood lokal identik dengan paper. |
| **Seleksi Coreset** | Greedy minimax facility location (k-Center) dengan proyeksi acak Johnson-Lindenstrauss ($d=128$) | Minimax coreset | Proyeksi acak Johnson-Lindenstrauss ($1536 \to 128$), kalkulasi jarak greedy minimax dieksekusi pada CPU | **Faithful Adaptation:** Eksekusi coreset pada CPU mencegah lonjakan memori GPU (CUDA OOM) saat ukuran pool kandidat membengkak. |
| **Batasan Kapasitas Memori ($K$)** | Persentase tetap dari pool kandidat (misal 10% atau 1%) | Subsampling ratio | **Kapasitas memori absolut dibatasi ketat sama ($K = 5000$) untuk seluruh varian (A, B, C)** | **Methodological Control:** Standar baru yang krusial. Pada PatchCore biasa, augmentasi $3\times$ akan melipatgandakan memori bank ($3\times$), mengacaukan kesimpulan antara efek memori vs efek augmentasi. Kami mengunci $K$ konstan. |
| **Perhitungan Skor Anomali Citra** | Jarak nearest-neighbor berbobot densitas lokal ($b=9$ tetangga terdekat) | Nearest-neighbor distance | Nearest-neighbor dengan bobot densitas lokal Roth et al. ($b=9$): $w = 1 - \frac{\exp(d_1)}{\sum_{j=1}^b \exp(d_j)}$, jarak dihitung per-chunk 1024 patch | **Exact Match:** Menggunakan persamaan reweighting densitas asli Roth et al. Chunking mencegah VRAM spike. |
| **Peta Anomali Piksel & Smoothing** | Reshape grid 2D, interpolasi bilinear ke ukuran citra asli, Gaussian blur ($\sigma=4$) | Bilinear interpolation + Gaussian blur | Reshape 2D grid, bilinear interpolation ke $(H, W)$, konvolusi 2D Gaussian filter ($\sigma=4$) | **Exact Match:** Smoothing Gaussian kontinu presisi. |
| **Kalibrasi Threshold & Anti-Leakage** | AUROC dievaluasi melintasi seluruh rentang threshold | Dievaluasi per-threshold; peringatan terhadap normalisasi data uji | **Ambang batas keputusan ($\tau$) dikalibrasi eksklusif dari persentil ke-95 citra validasi normal** | **Strict Zero-Leakage:** Citra uji tidak pernah disentuh untuk kalkulasi threshold maupun normalisasi min-max. |
| **Resolusi Citra** | 224x224 atau 256x256 | High-resolution native crops | 256x256 (downsampling aman area-preserving) | **Simplifikasi:** Resolusi disesuaikan dengan kapasitas komputasi lokal mahasiswa S1. |

---

## 2. Audit Suite Pengujian (18 Unit Tests Lulus 100%)

Pengujian teknis diperluas dari 12 menjadi **18 unit test** untuk menutup seluruh celah reproduksibilitas:

1. `test_dataset_index.py::test_mvtec_ad2_auditor` — Memverifikasi pengindeksan direktori split dan parsing tipe anomali.
2. `test_dataset_index.py::test_nonexistent_dataset` — Memverifikasi penanganan direktori dataset yang tidak ditemukan.
3. `test_lighting.py::test_lighting_deterministic_rgb` — Memverifikasi determinisme matematis transformasi RGB.
4. `test_lighting.py::test_lighting_grayscale_and_dimensions` — Memverifikasi kompatibilitas citra grayscale dan integritas dimensi.
5. `test_lighting.py::test_lighting_clipping` — Memverifikasi pembatasan intensitas pada rentang valid $[0, 255]$.
6. `test_lighting.py::test_pil_support` — Memverifikasi interoperabilitas array NumPy dan objek PIL Image.
7. `test_memory_bank_capacity.py::test_coreset_capacity_constraint` — Memverifikasi kapasitas memori bank $K$ tetap sama saat pool kandidat diperbesar.
8. `test_metrics.py::test_metrics_both_classes` — Memverifikasi kalkulasi AUROC, FPR, dan Recall pada data seimbang.
9. `test_metrics.py::test_metrics_single_class_guard` — Memverifikasi bahwa kelompok satu kelas mengembalikan `NaN` (bukan nilai palsu).
10. `test_no_leakage.py::test_leakage_detection` — Memverifikasi sistem mendeteksi dan menolak kebocoran data antar split (*cross-split leakage*).
11. `test_pairing.py::test_paired_score_alignment` — Memverifikasi konsistensi identitas sampel berpasangan (*paired ID alignment*).
12. `test_thresholds.py::test_threshold_calibration_and_application` — Memverifikasi kalibrasi threshold validasi normal murni.
13. `test_strict_dataset_guard.py::test_strict_guard_raises_on_missing_dataset` — **(Baru)** Memverifikasi sistem menghentikan eksekusi dengan `FileNotFoundError` saat data riil tidak tersedia (mencegah substitusi fixture sintetis tanpa izin).
14. `test_strict_dataset_guard.py::test_official_expected_counts_registered` — **(Baru)** Memverifikasi jumlah sampel resmi MVTec AD 2 kategori `sheet_metal` terdaftar (137 train, 19 val, 114 test).
15. `test_checkpoint_reproducibility.py::test_checkpoint_save_load_repeatability` — **(Baru)** Memverifikasi model yang disimpan dan dimuat ulang menghasilkan representasi dan prediksi identik.
16. `test_mask_defect_preservation.py::test_thin_scratch_mask_preservation` — **(Baru)** Memverifikasi cacat mikro 1-piksel tidak hilang akibat downsampling menggunakan algoritma `resize_mask_preserving_defects`.
17. `test_aupro_metric.py::test_aupro_perfect_detector` — **(Baru)** Memverifikasi metrik lokalisasi resmi AU-PRO (Area Under Per-Region Overlap) terintegrasi hingga $\text{FPR} \le 0.30$.
18. `test_aupro_metric.py::test_aupro_no_defect_returns_nan` — **(Baru)** Memverifikasi penanganan kasus tanpa cacat pada AU-PRO mengembalikan `NaN` secara aman.

---

## 3. Verifikasi Dataset Resmi MVTec AD 2 (`sheet_metal`)

Sesuai spesifikasi paper MVTec AD 2 (IJCV 2026), kategori `sheet_metal` memiliki struktur resmi sebagai berikut:
- **Normal Train:** $\approx 137$ citra (hanya normal, pembentukan memory bank).
- **Normal Validation:** $\approx 19$ citra (hanya normal, kalibrasi threshold $\tau$).
- **Public Test:** $\approx 114$ citra total:
  - 24 citra normal (`good/`).
  - 90 citra anomali cacat industri riil (`scratch/`, `dent/`, dll.).
  - Ground-truth binary segmentation mask untuk setiap citra cacat.

**Status di Komputer Lokal:**
Direktori `D:\Datasets\mvtec_ad2\sheet_metal` **belum ditemukan**. Sesuai aturan non-negosiasi riset:
> *"Never substitute synthetic fixtures for missing real data. Stop with a clear error if the real dataset is unavailable."*

Sistem telah dikonfigurasi dalam mode ketat (`strict_real_data=True`). Pipeline menolak memalsukan data dan berhenti dengan error eksplisit yang memberikan panduan pengunduhan resmi.

---

## 4. Status Metrik Numerik

Karena dataset riil MVTec AD 2 belum diekstraksi ke direktori target:
> **`NO REAL EXPERIMENTAL RESULTS YET`**  
> *(Status: BLOCKED — Menunggu penempatan dataset resmi).*

Tidak ada angka sintetis yang diklaim sebagai hasil benchmark MVTec AD 2. Seluruh hasil fixture sintetis sebelumnya telah diisolasi di folder terpisah: `outputs/synthetic_fixture_verification/` dan tidak akan menimpa luaran data riil.
