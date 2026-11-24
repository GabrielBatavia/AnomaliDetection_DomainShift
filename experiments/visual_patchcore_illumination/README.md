# PatchCore Illumination Robustness Pilot Project (MVTec AD 2)
**Analisis dan Peningkatan Robustness Model PatchCore terhadap Perubahan Pencahayaan pada Deteksi Anomali Visual Industri**

Proyek ini merupakan implementasi reproducible pilot study untuk persiapan bimbingan skripsi S1 di bidang Industrial Visual Anomaly Detection.

---

## 1. Latar Belakang & Pertanyaan Penelitian

- **Topik:** Deteksi Anomali Visual Tanpa Supervisi (Unsupervised Visual Anomaly Detection).
- **Dataset Utama:** **MVTec AD 2** (*The MVTec AD 2 Dataset: Advanced Scenarios for Unsupervised Anomaly Detection*, Heckler-Kram et al., IJCV 2026).
- **Model Baseline:** **PatchCore** (*Towards Total Recall in Industrial Anomaly Detection*, Roth et al., CVPR 2022).
- **Pertanyaan Inti:**
  Apakah pergeseran pencahayaan mengganggu skor anomali PatchCore dan memicu alarm palsu (*false positive*); serta apakah strategi augmentasi pencahayaan terkontrol pada pembentukan representasi fitur normal dapat mereduksi alarm palsu tanpa mengorbankan sensitivitas deteksi cacat nyata?

---

## 2. Struktur Direktori Proyek

```text
experiments/visual_patchcore_illumination/
  README.md                       # Dokumentasi arsitektur dan metodologi
  environment.yml                 # Spesifikasi lingkungan Python & PyTorch CUDA
  RUNBOOK.md                      # Panduan reproduksi clean-room langkah demi langkah
  .gitignore                      # Pengabaian artefak besar, checkpoints, dan dataset
  configs/
    pilot.yaml                    # Konfigurasi dataset, arsitektur model, dan parameter
  src/
    audit_environment.py          # Pemeriksaan hardware, GPU, RAM, disk, PyTorch & CUDA
    inspect_mvtec_ad2.py          # Verifikasi layout dataset, split, mask & anti-leakage
    run_patchcore.py              # Ekstraksi fitur CNN, seleksi coreset minimax, kalibrasi threshold & inferensi
    train_variants.py             # Pelatihan varian terkontrol (original, global, spatial) dengan kapasitas K seimbang
    generate_lighting.py          # Transformasi pencahayaan berpasangan deterministik (dark_075, bright_125, spatial_gradient)
    evaluate.py                   # Evaluasi metrik biner (AUROC, FPR, Recall) & analisis paired delta
    visualize.py                  # Pembangkit panel perbandingan visual 4 kondisi & grafik distribusi skor
    make_meeting_package.py       # Pembangkit laporan bimbingan dosen dalam Bahasa Indonesia
    pilot_orchestrator.py         # Skrip orkestrasi pipeline menyeluruh
  tests/
    test_dataset_index.py         # Pengujian pengindeksan dataset MVTec AD 2
    test_lighting.py              # Pengujian matematis transformasi intensitas
    test_pairing.py               # Pengujian integritas pasangan sampel uji
    test_thresholds.py            # Pengujian kalibrasi threshold validasi murni
    test_metrics.py               # Pengujian metrik AUROC & penjagaan kelompok kelas tunggal
    test_memory_bank_capacity.py  # Pengujian batasan kapasitas memori bank adil (K identik)
    test_no_leakage.py            # Pengujian proteksi kebocoran data antar split
  outputs/                        # Direktori luaran hasil eksperimen (gitignored)
```

---

## 3. Protokol Ilmiah & Penjaminan Anti-Data Leakage

1. **Memory Bank:** Hanya menggunakan citra **normal train** untuk membentuk bank memori fitur patch.
2. **Kapasitas Memori Seimbang ($K$ Identik):** Model varian augmentasi dibatasi kapasitas maksimumnya persis sama dengan model baseline ($K = 5000$) untuk memastikan perbandingan ilmiah yang adil tanpa bias kapasitas memori.
3. **Threshold Validasi Murni:** Ambang batas keputusan ($\tau$) dikalibrasi secara eksklusif menggunakan **persentil ke-95 citra normal validation**. Tidak ada skor data uji yang digunakan untuk kalibrasi maupun normalisasi min-max per dataset.
4. **Evaluasi Berpasangan (Paired Stress-Test):** Seluruh citra uji dievaluasi di bawah 4 kondisi (`original`, `dark_075`, `bright_125`, `spatial_gradient`) dengan ambang batas $\tau$ yang identik.

---

## 4. Eksekusi Cepat

```powershell
# Jalankan seluruh unit test (12 passed):
& "D:\SkripsiIndo\.venv\Scripts\python.exe" -m pytest "D:\SkripsiIndo\experiments\visual_patchcore_illumination\tests" -v

# Jalankan pipeline orchestrator:
& "D:\SkripsiIndo\.venv\Scripts\python.exe" "D:\SkripsiIndo\experiments\visual_patchcore_illumination\src\pilot_orchestrator.py"
```
