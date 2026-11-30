# RESEARCH DECISION LOG — FASE LANJUTAN (DECISION LOG 02)
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Tanggal:** 30 November 2026  

---

## Keputusan Lanjutan 1: Penguncian Imutabilitas EXP001 & Penamaan Versi Terpisah
- **Keputusan:** Seluruh artefak `EXP001` dibekukan (hash SHA-256 dicatat di `EXP001_ORIGINAL_ARTIFACT_MANIFEST.json`). Skrip perbaikan (`verify_download_v2.py`, `src/utils/provenance.py`) dan eksperimen lanjutan ditempatkan di direktori terpisah (`experiments/002_baseline_reproduction/`, `003_photometric_bias_analysis/`, `004_illumination_shift_stress_test/`).
- **Alasan:** Menjamin ketertelusuran audit tanpa merusak bukti historis `EXP001`.

## Keputusan Lanjutan 2: Klasifikasi Resmi "Simplified PatchCore" Tanpa Mengubah Arsitektur
- **Keputusan:** Mengklasifikasikan model baseline secara resmi sebagai *Simplified PatchCore* ($K=5.000$ / rasio efektif $1{,}395\%$, jarak 1-NN $L_2$ murni tanpa *density reweighting* $b=9$, input $256\times 256$ tanpa *center crop*) tanpa mengubah kode inti selama `AUDIT002`–`EXP003`.
- **Alasan:** Menjaga kesetaraan langsung dengan `EXP001` sekaligus memperbaiki kejujuran deskripsi metodologis di naskah skripsi.

## Keputusan Lanjutan 3: Pencabutan Klaim "Guaranteed Zero Leakage" & Penandaan Lisensi CC BY-NC-ND 4.0
- **Keputusan:** Mengganti klaim *"guaranteed zero data leakage"* menjadi *"no detected exact-duplicate leakage"*, mengungkap 15 kandidat kuat *repeated capture* lintas train–test, serta mencatat lisensi resmi Kaggle **CC BY-NC-ND 4.0** (melarang distribusi citra turunan). Split awal dipertahankan tanpa perubahan diam-diam; uji sensitivitas *group-aware* diusulkan sebagai opsi menunggu persetujuan pembimbing.
- **Alasan:** Kejujuran ilmiah atas ketiadaan ID fisik komponen di dataset asli serta kepatuhan hukum lisensi.

## Keputusan Lanjutan 4: Pembekuan Skala Peta Panas Bersama dari Validasi Normal (`[1.17, 3.79]`)
- **Keputusan:** Mengganti normalisasi peta panas per-citra dengan skala warna tetap tunggal (`vmin=1.17`, `vmax=3.79`) yang ditentukan murni dari 80 citra validasi normal sebelum melihat peta uji atau peta tergeser.
- **Alasan:** Mencegah bias visual akibat peregangan kontras lokal pada sampel normal atau *false positive*.

## Keputusan Lanjutan 5: Penandaan Test Set Historis sebagai Benchmark Eksploratori
- **Keputusan:** Karena test set 870 citra `EXP001` telah diinspeksi untuk merumuskan `EXP002` dan `EXP003`, seluruh temuan `EXP002`–`EXP003` pada himpunan ini dideklarasikan sebagai **evaluasi diagnostik eksploratori**.
- **Alasan:** Menghindari klaim keliru bahwa test set historis merupakan himpunan konfirmasi independen yang belum tersentuh (*untouched confirmatory test*).

## Keputusan Lanjutan 6: Memilih Jalur Preprocessing Identik (`PIL Bilinear`) pada `EXP003` Setelah Uji Smoke Test
- **Keputusan:** Setelah `smoke_test_exp003.py` menemukan selisih $0.02739$ antara `TF.resize(float32)` dan pipeline `EXP001`, dipilih jalur `Image.fromarray(round(shifted * 255))` $\to$ `transforms.Resize((256, 256), BILINEAR)` yang menghasilkan selisih identitas maksimal hanya $1.16 \times 10^{-4}$ pada `smoke_test` dan $0.0$ terhadap `reference_1.00` pada eksekusi batch=32.
- **Alasan:** Menjamin pergeseran skor pada `EXP003` murni berasal dari transformasi fotometrik, bukan artefak perbedaan kernel interpolasi.

## Keputusan Lanjutan 7: Penundaan Eksperimen Mitigasi (CLAHE / Retinex / Calibration) ke EXP004
- **Keputusan:** Tidak mengimplementasikan metode mitigasi pada tahap ini; menyusun usulan `EXP004` setelah mengevaluasi bukti `EXP002` dan `EXP003` serta meninjau desain validasi agar terbebas dari *circular test-set overfitting*.
- **Alasan:** Memastikan masalah yang ditangani benar-benar teridentifikasi berbasis bukti (Outcome A + C + saturasi *clipping*).
