# RUNBOOK — Reproducible Execution Guide
**Analisis dan Peningkatan Robustness Model PatchCore terhadap Perubahan Pencahayaan pada Deteksi Anomali Visual Industri**

Dokumen ini menyediakan panduan eksekusi mandiri (clean-room reproducible instructions) dari penyiapan environment, penempatan dataset resmi MVTec AD 2, audit dataset, training baseline, pengujian stres-tes pencahayaan sintetik berpasangan, perbandingan varian A/B/C (kapasitas memori terkontrol), hingga prosedur ekspor untuk server resmi MVTec.

---

## 1. Spesifikasi Hardware & Environment

Eksperimen telah diverifikasi pada:
- **Sistem Operasi:** Windows 11 (64-bit)
- **GPU:** NVIDIA GeForce RTX 3050 Laptop GPU (6 GB VRAM)
- **CUDA:** 12.1 / Driver 581.86 (CUDA 13.0 compatible)
- **Host RAM:** 20 GB
- **Penyimpanan:** Partisi `D:\` (ruang kosong > 160 GB)

---

## 2. Langkah Setup Environment Baru (Terisolasi dari MIMII DUE)

> [!IMPORTANT]
> Proyek akustik lama (`D:\Skripsi\dcase2021_task2_baseline_ae` dan `D:\Datasets\MIMII_DUE`) harus tetap terisolasi dan tidak boleh diubah. Virtual environment visual diletakkan di `D:\SkripsiIndo\.venv`.

```powershell
# 1. Pindah ke direktori visual skripsi
cd D:\SkripsiIndo

# 2. Buat virtual environment menggunakan Python 3.11 dan uv
python -m uv venv D:\SkripsiIndo\.venv

# 3. Aktifkan cache di partisi D:\ agar tidak membebani C:\
$env:UV_CACHE_DIR="D:\Temp\uv_cache"

# 4. Install PyTorch dengan akselerasi CUDA 12.1
& "C:\Users\GabrielBatavia\AppData\Local\Programs\Python\Python311\python.exe" -m uv pip install --python "D:\SkripsiIndo\.venv\Scripts\python.exe" torch torchvision --index-url https://download.pytorch.org/whl/cu121

# 5. Install pustaka ilmiah dan evaluasi
& "C:\Users\GabrielBatavia\AppData\Local\Programs\Python\Python311\python.exe" -m uv pip install --python "D:\SkripsiIndo\.venv\Scripts\python.exe" scipy pandas scikit-learn matplotlib pytest pyyaml tqdm opencv-python
```

---

## 3. Penempatan Dataset Resmi MVTec AD 2

Dataset resmi diunduh langsung dari portal resmi MVTec (memerlukan pendaftaran terotorisasi):
- **URL Resmi:** https://www.mvtec.com/research-teaching/datasets/mvtec-ad-2
- **Paper Referensi:** Heckler-Kram et al., IJCV 2026 (doi: 10.1007/s11263-026-02743-0)

Ekstrak arsip resmi ke:
```text
D:\Datasets\mvtec_ad2\
  sheet_metal\
    train\
      good\              # Citra normal untuk pembentukan memory bank
    validation\
      good\              # Citra normal untuk kalibrasi threshold (anti-leakage)
    test_public\
      good\              # Citra normal untuk evaluasi
      scratch\           # Citra cacat scratch
      dent\              # Citra cacat dent
      ...
    ground_truth\
      scratch\           # Mask segmentasi biner GT
      dent\
    test_private\        # Opsional: untuk evaluasi server resmi
    test_private_mixed\  # Opsional: untuk evaluasi domain-shift server resmi
```

---

## 4. Eksekusi Unit Test & Anti-Leakage Suite

Sebelum menjalankan training, pastikan seluruh 12 pengujian verifikasi teknis lulus:
```powershell
& "D:\SkripsiIndo\.venv\Scripts\python.exe" -m pytest "D:\SkripsiIndo\experiments\visual_patchcore_illumination\tests" -v
```

Semua pengujian memverifikasi:
- Layout folder MVTec AD 2 & indexing mask
- Transformasi intensitas deterministik (`dark_075`, `bright_125`, `spatial_gradient`)
- Deteksi kebocoran data (*cross-split leakage detection*)
- Kalibrasi threshold eksklusif dari *normal validation* (persentil ke-95)
- Penanganan kelompok kelas tunggal (AUROC mengembalikan NaN, bukan angka palsu)
- Kontrol kapasitas memori bank $K$ tetap sama antar varian augmentasi

---

## 5. Menjalankan Pipeline Eksperimen Penuh

### Opsi A: Menjalankan pada Dataset MVTec AD 2 Asli
```powershell
& "D:\SkripsiIndo\.venv\Scripts\python.exe" "D:\SkripsiIndo\experiments\visual_patchcore_illumination\src\pilot_orchestrator.py" `
  --config "D:\SkripsiIndo\experiments\visual_patchcore_illumination\configs\pilot.yaml" `
  --dataset-root "D:\Datasets\mvtec_ad2" `
  --category "sheet_metal"
```

### Opsi B: Uji Integrasi Mandiri (Synthetic Fixture Smoke Test)
Jika dataset resmi sedang dalam proses unduh, gunakan mode uji integrasi otomatis:
```powershell
& "D:\SkripsiIndo\.venv\Scripts\python.exe" "D:\SkripsiIndo\experiments\visual_patchcore_illumination\src\pilot_orchestrator.py" `
  --config "D:\SkripsiIndo\experiments\visual_patchcore_illumination\configs\pilot.yaml"
```
Pipeline akan otomatis mendeteksi ketiadaan folder lokal, membuat fixture sintetis terkontrol, menjalankan seluruh tahapan (audit, training, thresholding, paired test, evaluasi metrik, visual panel, dan paket pembimbing), serta memberi label status `TESTED_WITH_SYNTHETIC_FIXTURES`.

---

## 6. Lokasi Output & Struktur Artefak

Setiap eksekusi menghasilkan folder output terstruktur di `outputs/<run_id>/`:
```text
outputs/<run_id>/
  config_resolved.yaml
  environment.json
  data_audit.json
  run_status.json
  model_checkpoints/
    patchcore_original_seed0.pt
    patchcore_global_seed0.pt
    patchcore_spatial_seed0.pt
  baseline/
    validation_scores.csv
    test_scores.csv
    anomaly_maps/
  evaluations/
    summary_metrics.csv
    paired_lighting_effects.csv
    figures/
      normal_sample_paired_panel.png
      defect_sample_paired_panel.png
      score_distributions.png
  meeting/
    pilot_findings_id.md
    slides_outline_id.md
    evidence_manifest.md
    limitations_and_next_steps_id.md
```

---

## 7. Prosedur Evaluasi Server Resmi MVTec (Phase 3 — Future Work)

> [!CAUTION]
> Evaluasi server resmi `test_private` dan `test_private_mixed` hanya boleh dilakukan setelah metodologi dibekukan dan mendapatkan persetujuan tertulis dari pengguna/dosen pembimbing.

Langkah resmi sesuai panduan MVTec AD 2:
1. Jalankan inferensi model pada folder `test_private` dan `test_private_mixed`.
2. Simpan setiap peta anomali sebagai file TIFF 32-bit floating point berdimensi sama dengan citra asli, tanpa normalisasi min-max per citra.
3. Struktur direktori keluaran:
   ```text
   predictions/
     sheet_metal/
       test_private/
         <image_id>.tiff
       test_private_mixed/
         <image_id>.tiff
   ```
4. Jalankan script validasi integritas dan kompresi resmi MVTec sebelum pengunggahan.
5. Unggah arsip hasil evaluasi ke server web resmi MVTec untuk mendapatkan skor resmi.
