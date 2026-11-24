# Audit Inventaris Dataset Resmi MVTec AD 2 — Kategori `sheet_metal`

**Tanggal Audit:** 14 November 2026  
**Auditor:** Reproducibility Auditor & Research Engineer  
**Lokasi Dataset:** `D:\Datasets\mvtec_ad2\sheet_metal`  
**Sumber Arsip Asli:** `D:\SkripsiIndo\sheet_metal.tar.gz` (1.575,58 MB)  
**Status Integritas:** **VALID (Resmi, Lengkap, Tanpa Kebocoran Data)**

---

## 1. Verifikasi Jumlah Sampel (Ground Truth Match)

| Split Dataset | Subfolder | Jumlah Aktual | Jumlah Target Resmi MVTec AD 2 | Status | Catatan Validasi |
| :--- | :--- | :---: | :---: | :---: | :--- |
| **Train (Normal)** | `train/good` | **137** | 137 | **MATCH** | Citra lembaran logam normal tanpa cacat untuk pelatihan |
| **Validation (Normal)** | `validation/good` | **19** | 19 | **MATCH** | Citra normal untuk kalibrasi threshold validasi (95th percentile) |
| **Test Public (Normal)** | `test_public/good` | **24** | 24 | **MATCH** | Citra evaluasi normal tanpa cacat |
| **Test Public (Defect)** | `test_public/bad` | **90** | 90 | **MATCH** | Citra cacat nyata industri (goresan, lekukan, deformasi, dll.) |
| **Ground Truth Masks** | `test_public/ground_truth/bad` | **90** | 90 | **MATCH** | Mask biner piksel ground truth (100% cocok 1-to-1 dengan citra cacat) |
| **Total Test Public** | `test_public` | **114** | 114 | **MATCH** | Evaluasi komprehensif (24 normal + 90 anomali) |
| **Test Private (Holdout)** | `test_private` | 142 | 142 | DILINDUNGI | Server evaluasi resmi MVTec (tidak diakses lokal) |
| **Test Private Mixed** | `test_private_mixed` | 142 | 142 | DILINDUNGI | Server evaluasi resmi MVTec (tidak diakses lokal) |

---

## 2. Karakteristik Citra dan Keselarasan Masker

- **Resolusi Asli Citra:** $4224 \times 1056$ piksel (aspek rasio 4:1, citra inspeksi jalur lembaran logam resolusi ultra-tinggi).
- **Format & Kanal Warna:** Grayscale 8-bit (`mode: L`, 1 channel).
- **Penanganan Input CNN:** Citra dikonversi secara deterministik ke 3 kanal (`RGB`) untuk kompatibilitas transfer learning `Wide-ResNet-50-2`.
- **Keselarasan Masker Ground Truth:** Seluruh 90 masker ground truth memiliki resolusi spasial yang persis identik ($4224 \times 1056$ piksel) dan sejajar piksel demi piksel dengan citra cacat masing-masing (`mask_aligned: true`).
- **Preservasi Mikrocacat:** Downsampling masker menggunakan interpolasi `cv2.INTER_AREA > 0` untuk memastikan goresan tipis (thin scratches) tidak hilang saat penskalaan resolusi inferensi ($256 \times 256$).

---

## 3. Audit Anti-Data Leakage (Pencegahan Kebocoran Data)

Pengecekan integritas dilakukan menggunakan kalkulasi hash kriptografis SHA-256 pada seluruh 270 berkas citra unik:
- **Jumlah hash unik Train:** 137 / 137
- **Jumlah hash unik Validation:** 19 / 19
- **Jumlah hash unik Test Public:** 114 / 114
- **Overlap Train $\cap$ Validation:** **0 berkas (Nol)**
- **Overlap Train $\cap$ Test Public:** **0 berkas (Nol)**
- **Overlap Validation $\cap$ Test Public:** **0 berkas (Nol)**

**Kesimpulan Integritas:**  
Tidak terdapat kontaminasi citra atau kebocoran data (*zero cross-split leakage*). Protokol eksperimen aman dan memenuhi standar audit reproduktibilitas ilmiah S1.
