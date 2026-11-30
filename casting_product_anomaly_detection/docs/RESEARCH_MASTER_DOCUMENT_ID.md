# DOKUMEN INDUK RISET: DETEKSI ANOMALI PRODUK COR INDUSTRI (SKRIPSI S1)
**Judul Penelitian:** Deteksi Anomali Visual Produk Cor Industri Menggunakan Metode PatchCore pada Komponen Impeller Pompa Celup  
**Penulis:** Tim Peneliti Skripsi S1 Informatika / Teknik Komputer  
**Institusi:** Universitas / Perguruan Tinggi Indonesia  
**Tanggal:** 30 November 2026  
**Status Tahapan Riset:** Fase Inisiasi, Audit Dataset, dan Baseline Selesai Terverifikasi  

---

## 1. Latar Belakang Riset & Evolusi Topik

Penelitian skripsi ini awalnya dirancang untuk menyelidiki fenomena **Pergeseran Domain (*Domain Shift*)** pada sistem deteksi anomali akustik industri menggunakan dataset MIMII DUE (*sound-based acoustic anomaly detection*). Berdasarkan evaluasi dan arahan strategis dari dosen pembimbing, laboratorium riset mensyaratkan topik yang berfokus pada **computer vision industri** agar selaras dengan roadmap riset laboratorium.

Kami kemudian melakukan eksplorasi awal menggunakan model PatchCore pada dataset MVTec AD 2 (khususnya kategori `sheet_metal`) untuk meneliti pergeseran rasio aspek dan pencahayaan. Namun, pada sesi bimbingan terakhir, profesor pembimbing memberikan arahan baru:
1. **Penyederhanaan Lingkup:** Deteksi anomali industri adalah topik yang menantang; lingkup penelitian sarjana S1 harus disederhanakan dan dibatasi agar realistis dan dapat diselesaikan tepat waktu.
2. **Kategori Tunggal:** Dataset sebaiknya memuat **satu kategori objek industri spesifik**, atau paling banyak dua hingga tiga kategori.
3. **Keterlihatan Defek Secara Visual:** Objek normal dan cacat harus memiliki perbedaan yang dapat dibedakan secara visual oleh mata manusia.
4. **Fondasi Ilmiah dan Hasil Awal:** Penelitian harus memiliki landasan teori yang kokoh dan menyajikan hasil eksperimen awal (*preliminary baseline results*) yang konkret dan terverifikasi.

Setelah membandingkan kandidat dataset (KolektorSDD2, AeBAD-S, MVTec AD Metal Nut, dan Casting Product Dataset), kami memutuskan untuk memilih **Casting Product Image Data for Quality Inspection** (Ravirajsinh Dabhi, Kaggle).

---

## 2. Rasional Pemilihan Dataset

Dataset produk cor (*casting product*) dipilih atas pertimbangan ilmiah berikut:
1. **Komponen Industri Manufaktur Nyata:** Objek yang diinspeksi adalah **impeller pompa celup** (*submersible pump impeller*), komponen hidrolik berputar berpresisi tinggi yang diproduksi melalui proses pengecoran logam (*casting*).
2. **Kesesuaian dengan Syarat Pembimbing:** Memenuhi kriteria kategori objek tunggal yang terisolasi dengan latar belakang staging statis.
3. **Karakteristik Visual Defek:** Kerusakan fisik (rongga gas/*blowholes*, gompal/*chipping*, sirip tajam/*burrs*) terlihat jelas secara kasat mata, memenuhi syarat keterlihatan visual.
4. **Keputusan Penggunaan Koleksi:** Kami secara tegas menggunakan **koleksi tidak teraugmentasi (`casting_512x512`)** sebanyak 1.300 citra, dan mengeksklusi koleksi sintesis `casting_data` untuk mencegah kebocoran data (*data leakage*).

---

## 3. Landasan Teori Singkat & Tinjauan Pustaka

### 3.1 Deteksi Anomali Sampel Normal Murni (*Normal-Only Learning*)
Berbeda dengan klasifikasi biner terawasi yang mengasumsikan ketersediaan data cacat secara seimbang, inspeksi visual industri mengadopsi pembelajaran berbasis sampel normal (*one-class learning*). Model hanya mempelajari representasi nominal dari citra produk baik (`ok_front`), sehingga mampu mengenali berbagai bentuk cacat yang belum pernah dilihat sebelumnya (*novel unseen defects*).

### 3.2 Arsitektur PatchCore
PatchCore (*Roth et al., CVPR 2022*) mengekstraksi representasi fitur patch multiskala dari `layer2` dan `layer3` backbone WideResNet50-2 yang telah dipra-latih pada ImageNet. Representasi patch lokal digabungkan melalui *neighborhood average pooling*. Untuk mengatasi redundansi memori, algoritma *Minimax Greedy Coreset Subsampling* dengan proyeksi acak Johnson-Lindenstrauss (JL) mereduksi ratusan ribu patch menjadi bank memori kompak ($K=5.000$ jangkar nominal). Skor anomali dihitung berdasarkan jarak Euclidean terdekat ($L_2$) patch uji terhadap bank memori.

### 3.3 Tinjauan Literatur Kunci
1. **Roth et al. (CVPR 2022):** Pencetus PatchCore pada MVTec AD.
2. **Farady et al. (Sensors 2023):** Meneliti ketahanan deteksi anomali terhadap variasi citra non-ideal dan pergeseran domain.
3. **Lim, Suh, & Hur (JKIIE 2025):** Menerapkan deteksi anomali tanpa supervisi pada impeller casting yang sama, membuktikan AUROC tingkat citra mencapai 99,4%.
4. **Kwak & Lee (IJPEM-GT 2026):** Meneliti model generatif dual-encoder pada cacat cor industri.
5. **YoNG-Zaii (GitHub):** Mengimplementasikan IF, LOF, OC-SVM, dan Autoencoder pada dataset casting, namun teridentifikasi memiliki kerentanan optimasi threshold menggunakan test set.

---

## 4. Akuisisi dan Audit Integritas Dataset

### 4.1 Akuisisi Resmi
Dataset diunduh langsung dari sumber resmi Kaggle (`ravirajsinh45/real-life-industrial-dataset-of-casting-product`) via `kagglehub` tanpa mengekspos kredensial privat.
- Arsip Preservasi: `data/archives/casting_product_dataset_v2.zip` (99,77 MB, SHA-256: `46c89ab...`).
- Data Mentah: `data/raw/` (8.648 citra).
- Lisensi: Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0).

### 4.2 Hasil Audit Komprehensif
- **Validitas Decoding:** 100% valid (0 citra korup, 0 file kosong).
- **Dimensi Citra `casting_512x512`:** Tepat 512 × 512 piksel, 3 kanal RGB/Grayscale, format JPEG.
- **Jumlah Citra `casting_512x512`:** Tepat **1.300 citra** (519 normal, 781 cacat).
- **Audit Duplikasi:**
  - `casting_512x512`: **0 duplikat eksak internal** dan **0 duplikat lintas-label**.
  - `casting_data`: Ditemukan **64 kelompok duplikat eksak**, membuktikan tingginya risiko kebocoran data jika koleksi augmentasi digunakan.

---

## 5. Strategi Pembagian Dataset (*Dataset Splitting*)

Pemisahan data dilakukan secara deterministik dengan random seed 42 pada koleksi `casting_512x512`:

| Himpunan Data | Jumlah Normal (`ok_front`) | Jumlah Cacat (`def_front`) | Total Citra | Peran dalam Metodologi |
| :--- | :---: | :---: | :---: | :--- |
| **Pelatihan (*Train*)** | 350 | 0 | **350** | Membangun bank memori nominal PatchCore murni |
| **Validasi (*Validation*)** | 80 | 0 | **80** | Mengalibrasi ambang batas operasional $\tau$ (Persentil ke-95) |
| **Pengujian (*Test*)** | 89 | 781 | **870** | Menguji performa deteksi dan lokalisasi cacat |
| **Total Keseluruhan** | **519** | **781** | **1.300** | Terverifikasi bebas irisan antar-split ($\emptyset$) |

---

## 6. Implementasi dan Hasil Eksperimen Baseline (EXP001)

### 6.1 Konfigurasi Eksperimen
- **Backbone:** WideResNet50-2 (ImageNet-1K pretrained).
- **Lapisan Fitur:** `layer2` + `layer3` (Dimensi fitur: 1.536).
- **Resolusi Masukan:** 256 × 256 piksel.
- **Kapasitas Coreset:** $K = 5.000$ patch anchors (Subsampling dari 358.400 patch mentah).
- **Ambang Batas Terkalibrasi:** $\tau = 2.36771$ (Persentil ke-95 dari 80 sampel validasi normal).

### 6.2 Hasil Evaluasi Kuantitatif Terverifikasi
Evaluasi pada 870 sampel uji menghasilkan metrik luar biasa:
- **Image-level AUROC:** **99.73%** ($0.99734$)
- **Average Precision (AP):** **99.97%** ($0.99970$)
- **Akurasi Klasifikasi:** **98.16%**
- **Balanced Accuracy:** **94.00%**
- **Presisi Defek:** **98.73%**
- **Recall / Sensitivitas Defek:** **99.23%** (775 dari 781 defek terdeteksi)
- **Spesifisitas Normal:** **88.76%** (79 dari 89 normal lolos)
- **Skor F1:** **98.98%**
- **Laju Alarm Palsu (FPR):** **11.24%** (10 alarm palsu)
- **Laju Lolos Cacat (FNR):** **0.77%** (Hanya 6 defek mikro yang lolos)

---

## 7. Analisis Visual dan Lokalisasi Defek

Evaluasi visual pada 14 panel inspeksi membuktikan bahwa peta panas anomali 2D secara konsisten dan tajam mengonsentrasikan intensitas puncak pada area cacat fisik (retakan bilah, rongga udara, kelebihan sirip logam) tanpa supervisi masker piksel saat pelatihan. Area normal tetap berintensitas rendah (*cold*).

---

## 8. Keterbatasan Penelitian (*Methodological Limitations*)

1. **Ketiadaan Masker Piksel Terverifikasi:** Dataset resmi Kaggle tidak memiliki anotasi segmentasi piksel biner. Oleh karena itu, penelitian ini tidak mengklaim Pixel-level AUROC atau akurasi segmentasi kuantitatif.
2. **Karakteristik Komponen Tunggal:** Dataset hanya mengevaluasi satu jenis produk cor (impeller pompa celup). Generalisasi ke komponen cor lain (misal blok mesin atau katup pipa) memerlukan pengujian independen.
3. **Keseimbangan Uji:** Rasio sampel uji tidak seimbang (89 normal vs 781 defek). Metrik *Balanced Accuracy* (94.00%) dan *Average Precision* (99.97%) disertakan untuk melengkapi akurasi standar.

---

## 9. Rencana Riset Lanjutan (Fase Berikutnya)

Setelah membuktikan bahwa baseline PatchCore pada citra asli mencapai performa kuantitatif yang solid (AUROC 99.73%), rencana tahapan riset berikutnya adalah:
- **Analisis Ketahanan Model Terhadap Pergeseran Pencahayaan Terkontrol (*Illumination Robustness Analysis*):** Menguji ketahanan skor anomali terhadap variasi pencahayaan fisik industri yang disimulasikan (pencahayaan redup, sorot terang berlebih, dan gradien spasial).
- **Mitigasi Normalisasi Pencahayaan:** Mengkaji efektivitas algoritma pra-pemrosesan seperti CLAHE (*Contrast Limited Adaptive Histogram Equalization*) untuk menekan lonjakan alarm palsu (*False Positive Rate*) di bawah pergeseran domain.
