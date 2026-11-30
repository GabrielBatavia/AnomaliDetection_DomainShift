# MASTER EXPERIMENT EXECUTION LOG
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Tanggal:** 30 November 2026  
**Root Direktori Proyek:** `F:\SkripsiIndo\casting_product_anomaly_detection`  

---

## 1. Kronologi Eksekusi dan Penanganan Masalah (*Troubleshooting History*)

| Waktu (UTC) | Tahap / Perintah | Hasil / Status | Masalah Ditemukan & Solusi Ilmiah |
| :--- | :--- | :---: | :--- |
| 13:41 | Pemeriksaan Drive & Workspaces | Gagal Awal | Lingkungan awal merujuk pada `d:\SkripsiIndo` yang tidak terpasang di host fisik. Solusi: Melakukan mounting virtual `subst D: F:\` menggunakan workflow Python sehingga drive `D:` dan `F:` sinkron ke ruang penyimpanan fisik `F:\SkripsiIndo` (103 GB bebas). |
| 13:43 | Audit Lingkungan Hardware & GPU | Sukses | Terdeteksi GPU NVIDIA GeForce RTX 3050 Laptop (6 GB VRAM), Driver 581.86, PyTorch 2.5.1+cu121. Terdata bahwa environment `.venv` di `F:\SkripsiIndo` telah siap dengan CUDA. |
| 13:46 | Pengunduhan Dataset via `kagglehub` | Sukses | Diunduh langsung dari repositori resmi Kaggle `ravirajsinh45/real-life-industrial-dataset-of-casting-product` tanpa kredensial rahasia. Arsip orisinal dipreservasi di `data/archives/casting_product_dataset_v2.zip` (SHA-256: `46c89ab...`, 99.77 MB). |
| 13:56 | Audit Komprehensif Dataset | Sukses | Script `scripts/audit_dataset.py` mengevaluasi seluruh 8.648 citra: koleksi `casting_512x512` diverifikasi tepat 1.300 citra (519 normal, 781 defek), zero file korup, zero duplikat internal. Ditemukan 64 duplikat eksak pada koleksi `casting_data`. |
| 13:57 | Analisis Visual & Plotting | Sukses | Script `scripts/visual_analysis.py` menghasilkan lembar kontak 50-sample normal/defek, komparasi berpasangan, dan plot distribusi kecerahan/kontras di `outputs/visualizations/dataset_exploration/`. |
| 13:58 | Pemisahan Split Data Deterministik | Sukses | Script `scripts/create_splits.py` membagi data: Train (350 normal), Validation (80 normal), Test (89 normal + 781 defek). Seluruh uji kebocoran data (*leakage checks*) berstatus `PASSED`. |
| 14:00 | Pengujian Smoke Test Pipeline | Sukses | Script `scripts/smoke_test.py` menguji 7 gerbang verifikasi (ekstraksi fitur patch, subsampling coreset, inferensi NN, penyimpanan checkpoint) dengan status `PASSED` dalam 12,3 detik. |
| 14:03 | Eksekusi Eksperimen Baseline EXP001 | Minor Error & Solved | Model menyelesaikan fit memory bank dan evaluasi test set dengan hasil AUROC 99.73%. Terjadi *name collision* saat merender visual panel (`cm` array menimpa `matplotlib.cm`). Solusi: Memperbaiki variabel menjadi `conf_matrix` dan `plt.get_cmap("jet")`. |
| 14:05 | Re-run Eksperimen Baseline EXP001 | **SUKSES PENUH** | Memuat checkpoint yang telah terpasang, menghasilkan evaluasi lengkap 870 sampel uji, kurva ROC/PR, matriks konfusi, dan 14 panel inspeksi visual dalam 59,1 detik. |

---

## 2. Parameter Konfigurasi Eksperimen `EXP001_PATCHCORE_ORIGINAL_BASELINE`

```yaml
experiment_id: EXP001_PATCHCORE_ORIGINAL_BASELINE
model:
  name: PatchCore
  backbone: wide_resnet50_2
  weights: Wide_ResNet50_2_Weights.IMAGENET1K_V1
  layers: [layer2, layer3]
  input_resolution: [256, 256]
  coreset_target_capacity: 5000
  dimension_reduction: 128
  random_seed: 42
dataset:
  name: Casting Product Image Data for Quality Inspection
  collection: casting_512x512
  train_normal_count: 350
  val_normal_count: 80
  test_normal_count: 89
  test_defective_count: 781
  total_test_count: 870
protocol:
  training: Strictly Normal-Only (0 defective images used)
  threshold_policy: 95th percentile of normal validation anomaly scores
  calibrated_threshold: 2.36771
```

---

## 3. Hasil Kuantitatif Terverifikasi

- **Image AUROC:** **0.99734** ($99.73\%$)
- **Average Precision (AP):** **0.99970** ($99.97\%$)
- **Accuracy:** **0.98161** ($98.16\%$)
- **Balanced Accuracy:** **0.93998** ($94.00\%$)
- **Precision:** **0.98726** ($98.73\%$)
- **Recall / Sensitivity:** **0.99232** ($99.23\%$)
- **Specificity:** **0.88764** ($88.76\%$)
- **F1-Score:** **0.98978** ($98.98\%$)
- **False Positive Rate:** **0.11236** ($11.24\%$)
- **False Negative Rate:** **0.00768** ($0.77\%$)
- **Confusion Matrix:**
  - True Negatives (TN): **79**
  - False Positives (FP): **10**
  - False Negatives (FN): **6**
  - True Positives (TP): **775**

---

## 4. Lokasi File Artefak Eksperimen

- Konfigurasi: `experiments/001_patchcore_baseline/config.yaml`
- Checkpoint Model: `experiments/001_patchcore_baseline/checkpoints/patchcore_model.pt`
- Nilai Prediksi Lengkap: `experiments/001_patchcore_baseline/predictions.csv`
- Skor Validasi: `experiments/001_patchcore_baseline/validation_scores.csv`
- Ambang Batas: `experiments/001_patchcore_baseline/threshold.json`
- Metrik JSON: `experiments/001_patchcore_baseline/metrics.json`
- Kurva ROC: `experiments/001_patchcore_baseline/figures/roc_curve.png`
- Kurva PR: `experiments/001_patchcore_baseline/figures/pr_curve.png`
- Distribusi Skor: `experiments/001_patchcore_baseline/figures/anomaly_score_distribution.png`
- Matriks Konfusi: `experiments/001_patchcore_baseline/figures/confusion_matrix.png`
- Panel Inspeksi Visual: `outputs/visualizations/baseline/`
