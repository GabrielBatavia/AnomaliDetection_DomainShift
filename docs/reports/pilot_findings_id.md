# Laporan Temuan Awal & Rencana Pilot — S1 Skripsi
**Analisis dan Peningkatan Robustness Model PatchCore terhadap Perubahan Pencahayaan pada Deteksi Anomali Visual Industri**

- **Penyusun:** Mahasiswa S1 Teknik Informatika / Ilmu Komputer
- **Status Eksperimen:** `BLOCKED_ON_REAL_DATASET_DOWNLOAD` (Implementasi terverifikasi, menunggu penempatan dataset resmi MVTec AD 2)
- **Kategori Target:** `sheet_metal` (MVTec AD 2)
- **Model Baseline:** PatchCore (Roth et al., CVPR 2022) — Simplified Single-Backbone Reproduction
- **Hardware Audit:** NVIDIA GeForce RTX 3050 Laptop GPU (6 GB VRAM), CUDA 12.1, RAM 20 GB, Storage D: > 160 GB

---

## 1. Latar Belakang & Motivasi Penelitian

Penelitian ini mengalihkan fokus laboratorium dari deteksi anomali akustik mesin (MIMII DUE) ke Computer Vision industri menggunakan citra fotografi resolusi tinggi objek manufaktur:
- **Dataset:** MVTec AD 2 (*Advanced Scenarios for Unsupervised Anomaly Detection*, Heckler-Kram et al., IJCV 2026).
- **Model Acuan:** PatchCore (*Towards Total Recall in Industrial Anomaly Detection*, Roth et al., CVPR 2022).
- **Rumusan Masalah:** Perubahan kondisi pencahayaan di lantai pabrik menggeser representasi fitur visual pada patch normal, memicu alarm palsu (*false positive*) dan berisiko meloloskan cacat asli (*false negative*).
- **Pertanyaan Penelitian:**
  1. Sejauh mana pergeseran pencahayaan mengganggu skor anomali dan keputusan alarm palsu PatchCore?
  2. Apakah augmentasi pencahayaan terkontrol pada pembentukan representasi fitur normal dapat mereduksi alarm palsu tanpa mengorbankan sensitivitas deteksi cacat nyata?
- **Batasan Kebaruan (Novelty Boundary):**
  Augmentasi kecerahan dan intensitas telah dieksplorasi dalam literatur terkini (termasuk *SuperADD*, CVPR 2026 VAND Workshop). Oleh karena itu, skripsi S1 ini **tidak mengklaim penemuan arsitektur baru secara mutlak**, melainkan berfokus pada **analisis kegagalan terukur (*controlled failure analysis*)** dan **intervensi memori bank terkontrol dengan kapasitas tetap**.

---

## 2. Metodologi Eksperimen & Penjaminan Ilmiah

1. **Anti-Data Leakage:**
   - Pembentukan memory bank hanya menggunakan citra **normal train**.
   - Ambang batas keputusan ($\tau$) dikalibrasi secara eksklusif menggunakan **persentil ke-95 citra normal validation**.
   - Citra `test_public` hanya digunakan untuk evaluasi akhir (bukan untuk training, tuning hyperparameter, maupun normalisasi skor).
2. **Kontrol Kapasitas Memori ($K$ Identik):**
   - Varian A (`patchcore_original`), Varian B (`patchcore_global`), dan Varian C (`patchcore_spatial`) dikontrol secara ketat agar menyimpan jumlah vektor memori yang sama persis ($K = 5000$).
   - Hal ini menghilangkan bias ukuran memori sehingga perbedaan performa murni berasal dari representasi fitur augmentasi pencahayaan.
3. **Preservasi Cacat Mikro:**
   - Downsampling citra dan mask ground-truth menggunakan algoritma `resize_mask_preserving_defects` berbasis max-pooling/area untuk memastikan goresan halus (*thin scratches*) tidak hilang akibat interpolasi.

---

## 3. Status Hasil Pengukuran Data Riil

| Model | Kondisi Uji | Normal N | Defect N | FPR | Defect Recall | Image AUROC | Status & Catatan |
|---|---|---:|---:|---:|---:|---:|---|
| **PatchCore original** | original | 24 | 90 | *Pending* | *Pending* | *Pending* | Menunggu unduhan `sheet_metal` |
| **PatchCore original** | dark_075 | 24 | 90 | *Pending* | *Pending* | *Pending* | Stres-tes reduksi intensitas |
| **PatchCore original** | bright_125 | 24 | 90 | *Pending* | *Pending* | *Pending* | Stres-tes kenaikan intensitas |
| **PatchCore original** | spatial_gradient | 24 | 90 | *Pending* | *Pending* | *Pending* | Stres-tes gradien spasial horizontal |
| **PatchCore global** | ... | 24 | 90 | *Pending* | *Pending* | *Pending* | Evaluasi varian global |
| **PatchCore spatial** | ... | 24 | 90 | *Pending* | *Pending* | *Pending* | Evaluasi varian spasial |

> [!NOTE]
> Sesuai aturan non-negosiasi riset, **tidak ada fabrikasi angka data riil**. Semua unit test teknis (18 suite) telah lulus 100%, dan eksekusi pada data riil akan segera berjalan begitu arsip MVTec AD 2 diekstrak.

---

## 4. Pertanyaan untuk Diskusi Bimbingan Dosen

1. **Kedalaman Kontribusi S1:** Apakah perbandingan kegagalan pencahayaan terarah (*controlled failure analysis*) antara PatchCore baseline dan model teraugmentasi dengan kapasitas memori seimbang ini sudah memadai sebagai kontribusi skripsi S1 di laboratorium Computer Vision?
2. **Kategori Tambahan:** Setelah kategori `sheet_metal` selesai, apakah pembimbing menyarankan penambahan kategori permukaan non-reflektif/tekstur kasar seperti `fabric` atau `leather` untuk memvalidasi generalisasi hipotesis?
3. **Evaluasi Server Resmi MVTec:** Apakah evaluasi pada public test split lokal sudah cukup sebagai bukti utama skripsi, ataukah perlu dipersiapkan pengunggahan resmi ke server MVTec untuk split `test_private_mixed`?
