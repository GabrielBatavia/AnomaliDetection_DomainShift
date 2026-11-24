# Evidence Manifest — PatchCore Illumination Pilot

Manifest ini mencatat status auditable seluruh artefak dan kode yang telah diimplementasikan:

## 1. Status Komponen Riset & Pengujian
- **Unit Test Suite (18 Tests):** `D:\SkripsiIndo\experiments\visual_patchcore_illumination\tests\` [18/18 PASSED]
- **Strict Dataset Guard:** `src\inspect_mvtec_ad2.py` & `src\pilot_orchestrator.py` [ACTIVE - PREVENTS SYNTHETIC SUBSTITUTION]
- **Proyek Akustik MIMII DUE:** `D:\Skripsi\dcase2021_task2_baseline_ae\` [INTACT & UNCHANGED]

## 2. Berkas Konfigurasi & Source Code
- **Konfigurasi Eksperimen:** `D:\SkripsiIndo\experiments\visual_patchcore_illumination\configs\pilot.yaml`
- **Audit Lingkungan:** `src\audit_environment.py`
- **Inspeksi Dataset MVTec AD 2:** `src\inspect_mvtec_ad2.py`
- **Model PatchCore & Coreset:** `src\run_patchcore.py`
- **Varian Augmentasi Terkontrol:** `src\train_variants.py`
- **Transformasi Pencahayaan Berpasangan:** `src\generate_lighting.py`
- **Engine Evaluasi & AU-PRO:** `src\evaluate.py`
- **Visualisasi & Heatmap Overlay:** `src\visualize.py`
- **Pembangkit Dokumen Bimbingan:** `src\make_meeting_package.py`
- **Master Orchestrator:** `src\pilot_orchestrator.py`

## 3. Log Audit Terkini
- **Environment Audit Log:** `outputs\dataset_audit_unresolved\environment.json` [EXISTS]
- **Dataset Audit Failure Log:** `outputs\dataset_audit_unresolved\data_audit.json` [EXISTS - STATUS: CATEGORY_DIR_NOT_FOUND]
- **Laporan Bimbingan:** `outputs\meeting\pilot_findings_id.md` [EXISTS]
- **Outline Slide:** `outputs\meeting\slides_outline_id.md` [EXISTS]
- **Batasan & Langkah Lanjutan:** `outputs\meeting\limitations_and_next_steps_id.md` [EXISTS]
- **Laporan Audit Implementasi:** `outputs\meeting\implementation_audit_and_reproducibility_report.md` [EXISTS]
