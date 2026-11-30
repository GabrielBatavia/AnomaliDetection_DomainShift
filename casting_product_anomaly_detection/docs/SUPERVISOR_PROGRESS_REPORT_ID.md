# LAPORAN KEMAJUAN RISET UNTUK BIMBINGAN DOSEN PEMBIMBING
**Topik Skripsi:** Deteksi Anomali Visual Produk Cor Industri Menggunakan PatchCore  
**Mahasiswa / Peneliti:** Gabriel Batavia (Skripsi S1 Informatika / Teknik Komputer)  
**Tanggal Pertemuan:** Pertemuan Bimbingan Desember 2026  
**Status Kemajuan:** Baseline Orisinal Telah Selesai Dieksekusi & Terverifikasi  

---

## 1. Tanggapan Terhadap Arahan Dosen Pembimbing Sebelumnya

Pada bimbingan terakhir, Bapak/Ibu Dosen Pembimbing mengarahkan agar penelitian deteksi anomali disederhanakan dan dibatasi pada ruang lingkup yang realistis untuk tingkat sarjana S1. Berikut adalah realisasi konkrit yang telah kami capai:

| No. | Arahan Dosen Pembimbing | Realisasi Konkrit pada Riset | Bukti Ilmiah / Artefak |
| :---: | :--- | :--- | :--- |
| 1 | *Fokus pada ranah computer vision industri* | Beralih penuh dari sinyal akustik MIMII DUE ke inspeksi visual komponen manufaktur presisi. | `docs/RESEARCH_MASTER_DOCUMENT_ID.md` |
| 2 | *Sederhanakan lingkup pada 1 kategori objek* | Memilih **impeller pompa celup** (*casting product*) sebagai kategori objek tunggal yang terisolasi. | `docs/DATASET_SOURCE.md` |
| 3 | *Kondisi normal dan cacat harus tampak visual* | Audit visual membuktikan cacat fisik (*blowholes*, *cracks*, *burrs*) terlihat kasat mata dan terdokumentasi rapi. | `outputs/visualizations/dataset_exploration/` |
| 4 | *Bangun fondasi teori yang kokoh* | Menyusun landasan teori matematis formal PatchCore, coreset subsampling, dan kalibrasi ambang batas normal. | `docs/LANDASAN_TEORI_PATCHCORE_ID.md` |
| 5 | *Sajikan hasil eksperimen awal (preliminary results)* | Menuntaskan baseline eksperimen PatchCore murni dengan **AUROC 99.73%** dan **Average Precision 99.97%**. | `experiments/001_patchcore_baseline/` |
| 6 | *Realisme untuk skripsi sarjana S1* | Seluruh pipeline dieksekusi secara mandiri pada GPU lokal (RTX 3050 6GB) dengan runtime inferensi $\approx 18\text{ ms}$/citra. | `docs/EXPERIMENT_LOG.md` |

---

## 2. Ringkasan Eksekutif Temuan Riset

1. **Integritas Dataset Murni Tanpa Kebocoran:**
   - Kami mengaudit seluruh 8.648 citra pada dataset resmi Kaggle.
   - Kami menemukan bahwa koleksi augmentasi `casting_data` memiliki **64 kelompok duplikat eksak** yang berpotensi bocor antara train dan test.
   - Oleh karena itu, kami secara ketat hanya menggunakan **koleksi unaugmented `casting_512x512`** (1.300 citra: 519 normal, 781 defek).
   - Pembagian data: **350 Train Normal (0 defek)**, **80 Validation Normal (0 defek)**, dan **870 Test (89 normal + 781 defek)**. Seluruh uji bebas kebocoran data (*leakage checks*) berstatus **PASSED**.
2. **Kepatuhan Protokol Deteksi Anomali Normal-Only:**
   - Model dilatih secara murni dari produk normal tanpa cacat.
   - Ambang batas keputusan ($\tau = 2.36771$) dikalibrasi dari **persentil ke-95 data validasi normal**, tanpa mengintip label data uji (*zero test-peeking*).
3. **Capaian Kuantitatif Baseline (EXP001):**
   - **Image-level AUROC:** **99.73%**
   - **Average Precision (AP):** **99.97%**
   - **Akurasi Klasifikasi:** **98.16%**
   - **Recall Defek / Sensitivitas:** **99.23%** (775 dari 781 defek tertangkap)
   - **Laju Lolos Cacat (*False Negative Rate*):** Hanya **0.77%** (6 defek mikro)
   - **Laju Alarm Palsu (*False Positive Rate*):** **11.24%** (10 alarm palsu)
4. **Validasi Lokalisasi Cacat Visual:**
   - Panel visual membuktikan peta panas anomali 2D secara otomatis mengunci lokasi cacat fisik (retakan bilah dan lubang cor) tanpa supervisi masker piksel.

---

## 3. Contoh Bukti Visual untuk Ditampilkan Saat Bimbingan

Saat presentasi bimbingan, kami menyarankan untuk menampilkan figur-figur berikut:
1. **Lembar Kontak Sampel Normal vs Defek:**
   - Normal: [contact_sheet_normal_50.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/visualizations/dataset_exploration/contact_sheet_normal_50.png)
   - Cacat: [contact_sheet_defective_50.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/visualizations/dataset_exploration/contact_sheet_defective_50.png)
2. **Kurva Evaluasi Baseline:**
   - Kurva ROC (AUROC = 99.73%): [roc_curve.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/001_patchcore_baseline/figures/roc_curve.png)
   - Matriks Konfusi: [confusion_matrix.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/001_patchcore_baseline/figures/confusion_matrix.png)
   - Distribusi Skor Anomali: [anomaly_score_distribution.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/001_patchcore_baseline/figures/anomaly_score_distribution.png)
3. **Panel Inspeksi Visual Lokalisasi Cacat:**
   - Deteksi Cacat Retakan Bilah (TP): [panel_01_TP_casting_512x512_def_front_cast_def_0_1188.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/visualizations/baseline/panel_01_TP_casting_512x512_def_front_cast_def_0_1188.png)
   - Deteksi Komponen Normal Bersih (TN): [panel_05_TN_casting_512x512_ok_front_cast_ok_0_100.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/visualizations/baseline/panel_05_TN_casting_512x512_ok_front_cast_ok_0_100.png)

---

## 4. Keterbatasan yang Diungkapkan Secara Terbuka

1. **Ketiadaan Masker Piksel Terverifikasi:** Dataset resmi Kaggle tidak memiliki anotasi masker piksel ground truth. Kami dengan jujur tidak mengklaim metrik Pixel AUROC numerik, melainkan menyajikan peta panas sebagai bukti lokalisasi kualitatif.
2. **Penyebab Alarm Palsu (10 Sampel):** Dipicu oleh pantulan kilau cahaya (*specular glare*) pada hub poros tengah dan bayangan tepi staging, yang menjadi target penelitian ketahanan berikutnya.

---

## 5. Rekomendasi Usulan Langkah Riset Selanjutnya

Setelah baseline terbukti kokoh dan terverifikasi secara ilmiah, kami mengusulkan topik kelanjutan skripsi:
- **Analisis Ketahanan Model Terhadap Pergeseran Pencahayaan Fisik (*Illumination Shift*):**
  Menguji kestabilan skor anomali dan inflasi alarm palsu (*False Positive Rate*) di bawah variasi pencahayaan redup, sorot terang, dan gradien spasial.
- **Eksplorasi Mitigasi Normalisasi:** Menguji apakah teknik seperti CLAHE (*Contrast Limited Adaptive Histogram Equalization*) mampu mempertahankan sensitivitas deteksi sekaligus menekan alarm palsu di bawah pergeseran pencahayaan.
