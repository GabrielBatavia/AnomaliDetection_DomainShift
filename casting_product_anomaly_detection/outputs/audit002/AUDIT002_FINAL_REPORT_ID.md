# LAPORAN AKHIR AUDIT INDEPENDEN BASELINE & GERBANG KEPUTUSAN (AUDIT002)
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Audit ID:** `AUDIT002`  
**Tanggal:** 30 November 2026  
**Status Gerbang Keputusan:** **LOLOS BERSYARAT KE EXP002 & EXP003** (*Proceed to EXP002 and EXP003 with Documented Methodological Caveats*)  

---

## 1. Ringkasan Eksekutif & Status Verifikasi

Audit independen `AUDIT002` dilakukan terhadap seluruh artefak historis `EXP001_PATCHCORE_ORIGINAL_BASELINE`, integritas dataset `casting_512x512`, kesesuaian implementasi PatchCore, reproduktibilitas checkpoint, dan skala visualisasi peta panas, tanpa mengubah satu byte pun dari artefak asli `EXP001`.

**Hasil Verifikasi Utama:**
1. **Integritas Artefak & Metrik EXP001:** Manifes hash SHA-256 telah dikunci pada [EXP001_ORIGINAL_ARTIFACT_MANIFEST.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/EXP001_ORIGINAL_ARTIFACT_MANIFEST.json). Rekomputasi independen seluruh metrik dari [predictions.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/001_patchcore_baseline/predictions.csv) cocok dengan `metrics.json` hingga 5 angka desimal (AUROC $0.99734$, AP $0.99970$, TN=79, FP=10, FN=6, TP=775). Aturan keputusan $\ge \tau$ dan $> \tau$ menghasilkan prediksi identik (0 sampel bernilai persis sama dengan $\tau = 2.36771$).
2. **Reproduktibilitas Penuh Baseline:**
   - **Reproduksi A (Inferensi Checkpoint EXP001):** 0 pembalikan prediksi (*prediction flips*); selisih skor maksimum terhadap CSV 5-desimal hanya $4.997 \times 10^{-6}$.
   - **Reproduksi B (Konstruksi Ulang Bank Memori Baru dari 350 Citra Latih):** Menghasilkan tensor bank memori `[5000, 1536]` yang **identik secara bitwise** (*max abs diff* $= 0.0$) dengan checkpoint `EXP001`, menghasilkan ambang batas $\tau_B = 2.367706$ dan 0 pembalikan prediksi pada seluruh 870 sampel uji.
3. **Klarifikasi Lisensi & Arsip:** Kueri API resmi Kaggle (`kagglesdk`) mengonfirmasi bahwa lisensi dataset adalah **`Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0)`**, bukan CC BY-NC 4.0. Arsip zip lokal `casting_product_dataset_v2.zip` teridentifikasi sebagai salinan arsip yang direkonstruksi secara lokal dari ekstraksi `kagglehub`, bukan zip unduhan asli Kaggle.

---

## 2. Klasifikasi Temuan Audit Berdasarkan Tingkat Keparahan

### 🔴 Critical (Kritis)
*Tidak ditemukan temuan kritis yang membatalkan validitas metrik atau merusak integritas file citra `EXP001`.*
- Seluruh 1.300 citra `casting_512x512` valid (0 korup), 3-kanal RGB dengan nilai kanal R=G=B identik (`max_interchannel_pixel_diff = 0`), bebas dari kontaminasi koleksi augmentasi `casting_data`, dan tidak terdapat duplikat file/piksel eksak di dalam maupun lintas split.

---

### 🟠 Major (Penting — Memengaruhi Klaim & Interpretasi Ilmiah)

1. **[Major-1] Ketidakpastian Independensi Komponen Fisik & 15 Kandidat *Repeated Capture* Lintas Train–Test:**
   - **Fakta Terverifikasi:** Dari 772 pasangan kandidat pHash ($d_H \le 4$), terdapat **310 pasangan lintas-split**, **148 pasangan lintas train–test**, dan **50 pasangan lintas-label**.
   - **Hasil Peninjauan Multi-Metrik:** 50 pasangan lintas-label terbukti **bukan** kontradiksi label ($\text{Rot-SSIM} \le 0.7554$, $\text{MAE}_{256} \ge 14.0$; inspeksi visual menunjukkan cacat jelas pada citra `def_front`). Namun, di antara pasangan *normal-to-normal*, ditemukan **63 kandidat kuat pengambilan berulang** (termasuk **15 pasangan melintasi batas *train* ke *test*** dengan $\text{SSIM}_0$ hingga $0.9405$, $\text{MAE}_{256}$ serendah $2.483$, dan $\cos_{\text{WRN}} = 0.9976$).
   - **Implikasi & Tindakan:** Klaim lama *"guaranteed zero leakage"* dicabut dan diganti dengan **"tidak terdeteksi kebocoran duplikat eksak (*no detected exact-duplicate leakage*)"**, serta keterbatasan tidak adanya ID komponen fisik dicatat secara eksplisit ([DATA_LEAKAGE_REVIEW_ID.md](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/DATA_LEAKAGE_REVIEW_ID.md)).

2. **[Major-2] Klasifikasi Implementasi PatchCore yang Disederhanakan (*Simplified PatchCore*):**
   - **Fakta Terverifikasi:** `src/models/patchcore.py` menyimpan `coreset_ratio: 0.1` pada checkpoint, tetapi `target_capacity: 5000` aktif menimpa rasio sehingga rasio coreset efektif dari 358.400 patch mentah adalah **$1{,}395\%$** (bukan $10\%$). Selain itu, skoring menggunakan jarak **1-NN L2 murni** tanpa *density reweighting* $b=9$ dari Persamaan (7) Roth et al. (2022), dan input di-*resize* $512 \to 256$ tanpa *center crop* $224\times 224$.
   - **Implikasi & Tindakan:** Implementasi diklasifikasikan secara resmi sebagai **Simplified PatchCore** ([PATCHCORE_IMPLEMENTATION_AUDIT_ID.md](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/PATCHCORE_IMPLEMENTATION_AUDIT_ID.md)). Arsitektur tetap dibekukan untuk menjaga kesetaraan dengan `EXP001`.

3. **[Major-3] Status Test Set yang Telah Diinspeksi (*Previously Inspected Test Set*):**
   - **Fakta Terverifikasi:** Test set `EXP001` (870 citra) telah dievaluasi dan hasil diagnostiknya (10 FP, 6 FN, perbedaan kecerahan) telah memengaruhi formulasi pertanyaan riset lanjutan.
   - **Implikasi & Tindakan:** Seluruh hasil `EXP002` dan `EXP003` pada test set ini wajib dilabeli sebagai **analisis diagnostik / eksploratori pada benchmark historis**, bukan konfirmasi independen yang belum tersentuh (*untouched confirmatory test*).

4. **[Major-4] Lisensi Resmi Kaggle adalah CC BY-NC-ND 4.0 (NoDerivatives):**
   - **Fakta Terverifikasi:** API resmi Kaggle ([kaggle_metadata_evidence.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/kaggle_metadata_evidence.json)) menetapkan `Attribution-NonCommercial-NoDerivatives 4.0 International (CC BY-NC-ND 4.0)`.
   - **Implikasi & Tindakan:** Penggunaan untuk analisis riset skripsi S1 non-komersial diperbolehkan, tetapi **dilarang keras mendistribusikan ulang citra yang dimodifikasi atau turunan citra** (mis. citra hasil pergeseran pencahayaan atau anotasi) ke repositori publik.

---

### 🟡 Minor (Koreksi Teknis & Visualisasi)

1. **[Minor-1] Normalisasi Peta Panas Per-Citra pada EXP001:**
   - Visualisasi `EXP001` sebelumnya menormalisasi setiap peta panas secara independen (min-max per citra). Dikoreksi pada `AUDIT002` dengan skala warna tetap bersama yang dibekukan dari 80 peta validasi normal (`vmin = 1.17`, `vmax = 3.79`), lengkap dengan tampilan terpisah *Raw Patch Grid $32\times 32$* dan *Smoothed Map $256\times 256$* ([HEATMAP_VISUALIZATION_REPORT_ID.md](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/HEATMAP_VISUALIZATION_REPORT_ID.md)).
2. **[Minor-2] Kesenjangan Metadata Provenance pada Checkpoint EXP001:**
   - Checkpoint `EXP001` tidak memuat hash split latih, hash konfigurasi, maupun versi dependensi. Telah diatasi melalui modul baru [src/utils/provenance.py](file:///F:/SkripsiIndo/casting_product_anomaly_detection/src/utils/provenance.py) dan divalidasi pada `EXP002_baseline_reproduction` (`reproduction_b`).
3. **[Minor-3] Bug Kondisi Hitung pada `scripts/verify_download.py` & Asal Arsip Lokal:**
   - Baris 117 pada `verify_download.py` historis sempat memiliki kondisi `len(train_ok) == 519 + 2875` yang menyebabkan status awal `COUNT_DISCREPANCY` sebelum disunting secara manual pada `download_manifest.json`. Diperbaiki melalui skrip baru [scripts/verify_download_v2.py](file:///F:/SkripsiIndo/casting_product_anomaly_detection/scripts/verify_download_v2.py), dan arsip lokal didokumentasikan secara jujur sebagai salinan arsip buatan lokal (*locally reconstructed archival copy*).
4. **[Minor-4] Penjelasan Kausal Tanpa Bukti pada Laporan Sebelumnya:**
   - Penjelasan lama mengenai *"specular glare"* (penyebab FP) dan *"micro-defect disappearance"* (penyebab FN) diklasifikasikan ulang sebagai **hipotesis interpretatif**, bukan fakta kausal terverifikasi.

---

### 🔵 Informational (Catatan Lingkungan & Hardware)

1. Drive `D:\` pada sesi Windows adalah pemetaan `SUBST` ke drive fisik `F:\` (103,04 GB bebas pada `F:\`), sedangkan direktori proyek fisik berada di `F:\SkripsiIndo\casting_product_anomaly_detection`.
2. GPU NVIDIA GeForce RTX 3050 6GB Laptop GPU dan PyTorch `2.5.1+cu121` beroperasi stabil dengan konsumsi VRAM puncak sekitar 1 GB untuk baseline resolusi $256 \times 256$.

---

## 3. Keputusan Gerbang Audit (*Audit Decision Gate*)

1. **Kelayakan Melangkah ke EXP002 (Investigasi Bias Fotometrik):** **DISETUJUI.** Dataset orisinal terverifikasi lengkap (1.300 citra valid), metrik dan prediksi `EXP001` akurat secara matematis, dan keterbatasan duplikasi/test-peeking telah didokumentasikan secara transparan.
2. **Kelayakan Melangkah ke EXP003 (Uji Stres Pergeseran Pencahayaan Terkontrol):** **DISETUJUI.** Implementasi dan checkpoint `EXP001` berhasil direproduksi secara identik (*bitwise match* pada konstruksi ulang bank memori) dan skala peta panas bersama telah dibekukan secara ketat dari data validasi normal.
