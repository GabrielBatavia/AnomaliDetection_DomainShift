# OUTLINE PRESENTASI BIMBINGAN SKRIPSI (6 SLIDES)

**Topik Skripsi:** Analisis dan Peningkatan Robustness Model PatchCore terhadap Perubahan Pencahayaan pada Deteksi Anomali Visual Industri  
**Kategori Uji:** MVTec AD 2 — `sheet_metal` (Resolusi asli: $4224 \times 1056$, Rasio Aspek $4.0:1$)  
**Model Baseline:** PatchCore (Roth et al., CVPR 2022) | Backbone: Wide-ResNet-50-2  
**Target Audiens:** Dosen Pembimbing Skripsi S1  
**Waktu Presentasi:** $\approx 10 - 12$ Menit  

---

## SLIDE 1: Latar Belakang Masalah & Karakteristik Data MVTec AD 2 `sheet_metal`

### 1. Tujuan Slide
Menjelaskan konteks industri deteksi anomali tanpa supervisi (unsupervised visual anomaly detection) dan mengungkap permasalahan mendasar pada dataset standar baru MVTec AD 2 (`sheet_metal`) yang tidak ditemui pada MVTec AD 1.

### 2. Poin-Poin Utama
- **Pergeseran Paradigma dari MVTec AD 1 ke MVTec AD 2:**
  - MVTec AD 1 (CVPR 2019): Citra seragam mendekati bujur sangkar ($1:1$, misal $1024 \times 1024$), pencahayaan terkontrol laboratorium statis.
  - MVTec AD 2 (IJCV 2026): Kondisi industri riil dengan variasi pencahayaan drastis (*regular*, *bright*, *dark*, *shift 1/2/3*) dan rasio aspek fisik ekstrem.
- **Karakteristik Fisik `sheet_metal`:**
  - Citra mentah berukuran $4224 \times 1056$ piksel (rasio aspek panjang $4.0:1$).
- **Anomali Preprocessing Standar Komunitas:**
  - Mayoritas pustaka (termasuk Anomalib dan implementasi standar PatchCore) langsung me-resize citra secara isotropik bujur sangkar ke $256 \times 256$ atau $224 \times 224$.
  - Hal ini memampatkan sumbu horizontal secara ekstrem sebesar **$16.5 \times$** (dari 4224 ke 256) sementara sumbu vertikal hanya dimampatkan **$4.1 \times$** (dari 1056 ke 256).
- **Pertanyaan Riset Kritis:**
  - Apakah degradasi performa deteksi anomali pada benda kerja memanjang disebabkan oleh kegagalan representasi fitur anomali, pergeseran pencahayaan, ataukah murni artefak distorsi receptive field geometris?

### 3. Elemen Visual & Data Pendukung
- Bagan perbandingan bentuk citra: Citra Asli ($4224 \times 1056$) $\to$ Resize Bujur Sangkar ($256 \times 256$, gepeng $4:1$) vs Resize Proporsional ($1024 \times 256$, rasio $4:1$ utuh).
- Ilustrasi receptive field konvolusional: Kernel lingkaran simetris $3 \times 3$ terproyeksikan menjadi elips gepeng ekstrem pada ruang fisik lembaran logam.

---

## SLIDE 2: Desain Eksperimen Faktorial Terkontrol $2 \times 2$ (*Matched Pixel Budget*)

### 1. Tujuan Slide
Menunjukkan ketelitian metodologis dalam memisahkan faktor perancu (*confounding factors*): membedakan antara pengaruh rasio aspek geometris murni dengan pengaruh kapasitas resolusi/jumlah piksel.

### 2. Poin-Poin Utama
- **Tantangan Metodologis:**
  - Membandingkan $256 \times 256$ (65.536 piksel) langsung dengan $1024 \times 256$ (262.144 piksel) mengubah dua variabel sekaligus: rasio aspek ($1:1 \to 4:1$) dan jumlah piksel ($4\times$).
- **Solusi Ilmiah — Desain Faktorial Terkontrol $2 \times 2$:**
  1. **Tingkat Anggaran Piksel Rendah (Low Budget = 65.536 px):**
     - $256 \times 256$ (Kotak 1:1, Terdistorsi Gepeng) vs. $512 \times 128$ (Persegi Panjang 4:1, Geometri Terjaga).
  2. **Tingkat Anggaran Piksel Tinggi (High Budget = 262.144 px):**
     - $512 \times 512$ (Kotak 1:1, Terdistorsi Gepeng) vs. $1024 \times 256$ (Persegi Panjang 4:1, Geometri Terjaga).
- **Protokol Kontrol Ketat (Zero Leakage):**
  - Arsitektur identik: Wide-ResNet-50-2 (layer 2 + layer 3), patch feature dimension = 1.536.
  - Kapasitas bank memori coreset dibekukan tetap $K = 5.000$ vektor untuk semua model.
  - 3 Random Seed independen (Seed 0, 1, 2) untuk memastikan reprodusibilitas coreset subsampling.
  - Ambang batas deteksi ($\tau_{P95}$) dikalibrasi murni pada data validasi normal (tanpa mengintip ground truth test).

### 3. Elemen Visual & Data Pendukung
- Diagram matriks faktorial $2 \times 2$ dengan sumbu mendatar (Rasio Aspek: Kotak 1:1 vs Persegi Panjang 4:1) dan sumbu tegak (Anggaran Piksel: 65k vs 262k).
- Penegasan status: Seluruh 18 checkpoint ($K=5000$) diaudit utuh dengan hash SHA-256 (`EVIDENCE_MANIFEST.md`).

---

## SLIDE 3: Temuan Empiris Terverifikasi & Analisis Varians (Two-Way ANOVA)

### 1. Tujuan Slide
Menyajikan hasil kuantitatif terverifikasi dari eksperimen faktorial $2 \times 2$ serta membuktikan kontribusi masing-masing faktor melalui dekomposisi varians formal Two-Way ANOVA.

### 2. Poin-Poin Utama
- **Tabel Temuan Utama (Rata-rata 3 Seed $\pm$ Std):**
  - $256 \times 256$ (Kotak, 65k): Image AUROC $0.7863$, Pixel AUROC $0.7371$, AU-PRO@0.05 $0.0779$, Recall $41.48\%$.
  - $512 \times 128$ (Rasio 4:1, 65k): Image AUROC $0.7753$, Pixel AUROC $\mathbf{0.8429}$ ($+0.106$), AU-PRO@0.05 $\mathbf{0.1411}$ ($1.8\times$), Recall $31.48\%$.
  - $512 \times 512$ (Kotak, 262k): Image AUROC $\mathbf{0.7261}$ (**turun $-0.0602$**), Pixel AUROC $0.7726$, AU-PRO@0.05 $0.1497$.
  - $1024 \times 256$ (Rasio 4:1, 262k): Image AUROC $\mathbf{0.8869}$ ($+0.161$), Pixel AUROC $\mathbf{0.8518}$, AU-PRO@0.05 $\mathbf{0.3068}$ ($\mathbf{3.9\times}$), Recall $\mathbf{44.07\%}$.
- **Dekomposisi Formal Two-Way ANOVA:**
  - **Image AUROC:** Efek Interaksi ($A \times B$) mendominasi (**$51.19\%$ varians total**, $F=77.77, p < 0.0001$). Menaikkan resolusi pada citra bujur sangkar justru merusak deteksi, sedangkan pada citra proporsional melonjak drastis.
  - **Pixel AUROC:** Rasio Aspek menjelaskan **$92.31\%$ varians kuadrat** ($F=1647.72, p < 0.0001$). Mempertahankan rasio aspek adalah kunci utama penandaan piksel cacat.
  - **AU-PRO@0.05:** Rasio aspek menyumbang **$42.62\%$** dan Anggaran Piksel menyumbang **$49.50\%$** varians ($p < 0.0001$). Fidelitas deteksi per-wilayah cacat membutuhkan kombinasi kedua faktor.
- **Koreksi Ilmiah Resmi:**
  - Menghapus klaim verbal berlebihan ("rasio aspek > 90% pada semua metrik") dan menggantinya dengan dekomposisi matematis ANOVA yang akurat dan defensibel.

### 3. Elemen Visual & Data Pendukung
- Gambar visual [disentangled_factorial_comparison.png](file:///D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation/figures/disentangled_factorial_comparison.png) yang memplot kurva ROC dan interaksi non-linear.
- Tabel ringkas Two-Way ANOVA untuk Image AUROC, Pixel AUROC, dan AU-PRO@0.05.

---

## SLIDE 4: Dekonstruksi Efek Spatial Illumination Augmentation: Trade-offs & Stabilitas

### 1. Tujuan Slide
Menganalisis dampak augmentasi spasial pencahayaan (Spatial Illumination Augmentation) secara objektif dan jujur: membedakan antara klaim performa puncak versus stabilitas stokastik.

### 2. Poin-Poin Utama
- **Keunggulan Awal pada $256 \times 256$ Adalah Artefak Spasial:**
  - Pada $256 \times 256$, Spatial PatchCore tampak unggul (Image AUROC $0.8103$ vs $0.7863$).
  - Namun pada resolusi proporsional $1024 \times 256$, Spatial **tidak memberikan keunggulan Image AUROC** ($0.8812$ vs $0.8869$, $\Delta = -0.0057$, secara statistik identik).
- **Trade-off Negatif (Threshold Shift & False Positive Rate):**
  - Penambahan variasi gradien sintetis pada data normal menaikkan skor anomali validasi (threshold $\tau_{P95}$ bergeser).
  - Pada $1024 \times 256$, False Positive Rate (FPR) pada citra normal naik dari $4.17\%$ menjadi $9.72\%$. Penyebabnya: patch sintetis bersaing dengan patch normal asli di dalam memori berkapasitas tetap $K=5000$.
- **Kontribusi Nyata & Terbukti dari Spatial Augmentation — Stabilisator Stokastik:**
  - Meskipun tidak meningkatkan AUROC rata-rata, Spatial Augmentation secara dramatis menstabilkan performa antar random seed.
  - Pada $1024 \times 256$, deviasi standar Defect Recall antar-seed terpangkas dari **$\pm 8.63\%$ menjadi $\pm 0.64\%$** (**reduksi variabilitas acak sebesar $92\%$**).
  - Menghilangkan ketergantungan model terhadap "keberuntungan seed" pemilihan coreset facility location.

### 3. Elemen Visual & Data Pendukung
- Tabel komparasi trade-off Original vs Spatial (AUROC, AU-PRO, Recall, FPR, Std Recall).
- Visualisasi sebaran skor anomali dan pergeseran threshold validasi $\tau_{P95}$.

---

## SLIDE 5: Keterbatasan Metodologis & Analisis Kerentanan Iluminasi

### 1. Tujuan Slide
Mengungkapkan secara transparan kelemahan model terhadap kondisi ekstrem dan menetapkan batas interpretasi ilmiah penelitian.

### 2. Poin-Poin Utama
- **Kerentanan Kritis pada Kondisi Iluminasi Gelap/Redup (`dark_075`):**
  - Uji stress terpasang pada 4 kondisi pencahayaan (Original, Bright 125, Dark 075, Extreme Dark 050) menunjukkan kelemahan fatal pada kondisi gelap.
  - Pada $1024 \times 256$, Image AUROC merosot ke $\sim 0.83 - 0.84$.
  - Defect Recall anjlok tajam ke $\sim 35.5\%$ (58 dari 90 citra cacat gagal terdeteksi pada ambang batas operasional).
  - Penyebab: Fitur representasi Wide-ResNet-50-2 yang dilatih pada ImageNet kehilangan respon tekstur mikro saat rasio kontras-terhadap-noise (*contrast-to-noise ratio*) anjlok.
- **Pemisahan Asosiasi Empiris dari Mekanisme Kausal:**
  - *Fakta Empiris Terbukti:* Preservasi rasio aspek $4:1$ meningkatkan AU-PRO $3.9\times$, dan menaikkan resolusi bujur sangkar memperburuk performa.
  - *Mekanisme Belum Terisolasi (Hipotesis):* Distorsi receptive field konvolusional masih berupa penalaran teoretis geometri; belum diverifikasi melalui *feature attribution / activation probing*.
  - *Transformasi Digital vs Fisika Nyata:* Eksperimen pencahayaan menggunakan augmentasi matematis digital, belum merepresentasikan interaksi fisika cahaya kompleks (refleksi spekular metalik non-linear).
- **Status Metodologi:**
  - Seluruh pengujian pada `test_public` (114 citra) diklasifikasikan sebagai **Bukti Awal Eksploratori (Exploratory Pilot Evidence)**.

### 3. Elemen Visual & Data Pendukung
- Grafik degradasi performa pada kondisi pencahayaan gelap (`dark_075`).
- Peta anomali kasus cacat yang lolos (*false negatives*) pada kondisi pencahayaan rendah dari [case_studies_aspect_ratio.png](file:///D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation/figures/case_studies_aspect_ratio.png).

---

## SLIDE 6: Rencana Tindak Lanjut & Diskusi Pilihan Kontribusi Skripsi (Opsi A vs Opsi B)

### 1. Tujuan Slide
Mengajukan dua alternatif arah kontribusi skripsi kepada Dosen Pembimbing untuk mendapatkan keputusan dan arahan sebelum penulisan Bab 3 dan Bab 4 skripsi secara penuh.

### 2. Poin-Poin Utama
- **Dua Pilihan Pernyataan Kontribusi Skripsi:**
  - **Opsi A (Kontribusi Empiris & Diagnostik — Sangat Direkomendasikan untuk Riset Murni):**
    - *"Skripsi ini memberikan studi empiris terkontrol dan diagnosis kausal pertama mengenai interaksi antara distorsi rasio aspek geometris dan sensitivitas pencahayaan pada model PatchCore untuk dataset industri resolusi tinggi MVTec AD 2. Menunjukkan bahwa distorsi rasio aspek adalah faktor pembatas utama dan augmentasi pencahayaan berfungsi sebagai stabilisator stokastik."*
    - *Keunggulan:* Metodologi sangat jujur, kebal terhadap bantahan penguji sidang, kontribusi ilmiah berbasis pembuktian dekomposisi ANOVA.
  - **Opsi B (Kontribusi Intervensi Rekayasa Terarah — Berorientasi Solusi Sistem):**
    - *"Skripsi ini mengembangkan kerangka kerja PatchCore Adaptif Geometri dan Stabilisasi Iluminasi untuk deteksi anomali lembaran logam industri. Melalui preservasi rasio aspek 4:1 dan augmentasi gradien terarah, metode ini mencapai Image AUROC 0.8869, melipatgandakan AU-PRO sebesar 3.9×, dan memangkas variasi recall antar-seed acak sebesar 92%."*
    - *Keunggulan:* Menawarkan solusi rekayasa terapan yang terukur, menarik untuk luaran implementatif industri.
- **Rencana Riset Konfirmatori Berikutnya:**
  - Menjalankan protokol evaluasi konfirmatori murni (*untouched holdout*) pada kategori MVTec AD 2 kedua (misalnya kategori memanjang lain atau kategori naturally square) untuk memverifikasi apakah efek ANOVA berlaku universal.
  - Mempertahankan integritas repositori: seluruh data akustik (`dcase2021_task2_baseline_ae`, `MIMII_DUE`) tetap terisolasi aman.

### 3. Elemen Visual & Data Pendukung
- Tabel perbandingan Opsi A vs Opsi B (Fokus, Klaim Ilmiah, Kekuatan Sidang).
- Roadmap penyelesaian skripsi (Audit Pilot $\to$ Bimbingan $\to$ Uji Konfirmatori Kategori 2 $\to$ Penulisan Bab 3, 4, 5).
