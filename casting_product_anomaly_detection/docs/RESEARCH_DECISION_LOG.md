# RESEARCH DECISION LOG (CATATAN KEPUTUSAN RISET)
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Penyusun:** Peneliti Skripsi S1  
**Tanggal:** 30 November 2026  

---

## 1. Keputusan 1: Pemilihan Dataset Casting Product (Impeller Pompa Celup)
- **Konteks:** Riset awal meneliti *domain shift* pada sinyal akustik menggunakan MIMII DUE. Berdasarkan hasil bimbingan dosen pembimbing, topik diarahkan ke *industrial computer vision*. Eksperimen awal pada MVTec AD 2 `sheet_metal` dinilai terlalu kompleks untuk lingkup sarjana S1.
- **Alternatif yang Dipertimbangkan:** KolektorSDD2, AeBAD-S, MVTec AD Metal Nut, Casting Product Image Data.
- **Keputusan:** Memilih **Casting Product Image Data for Quality Inspection** (Ravirajsinh Dabhi, Kaggle).
- **Rasional Ilmiah:** Komponen yang diuji adalah *impeller pompa celup* (komponen manufaktur riil berputar berpresisi tinggi), bukan produk makanan atau benda konsumsi non-industri. Defek cacat cor (lubang gas, retakan, sirip logam) memiliki interpretasi fisik yang jelas, memenuhi instruksi pembimbing untuk membatasi objek pada 1 kategori yang terisolasi dan dapat dianalisis secara visual.

---

## 2. Keputusan 2: Penggunaan Eksklusif Koleksi Tidak Teraugmentasi (`casting_512x512`)
- **Konteks:** Dataset resmi menyediakan dua koleksi: `casting_512x512` (1.300 citra, resolusi $512 \times 512$) dan `casting_data` (7.348 citra augmentasi sintesis, resolusi $300 \times 300$).
- **Keputusan:** Menggunakan **hanya koleksi `casting_512x512`**. Mengisolasi dan mengeksklusi total koleksi `casting_data`.
- **Rasional Ilmiah:**
  1. *Preservasi Resolusi:* Resolusi $512 \times 512$ menjaga fitur tekstur mikro (rongga *pinhole* mikro) yang terdegradasi pada resolusi $300 \times 300$.
  2. *Pencegahan Kebocoran Data (Data Leakage):* Audit kami menemukan **64 kelompok duplikat eksak** pada koleksi `casting_data` akibat rotasi sintesis yang tersebar antara folder `train/` dan `test/`. Menggunakan `casting_512x512` menjamin integritas evaluasi murni tanpa kebocoran data tersembunyi.

---

## 3. Keputusan 3: Penerapan Paradigma Pembelajaran Sampel Normal Murni (*Normal-Only Learning*)
- **Konteks:** Memilih antara klasifikasi biner terawasi (*supervised binary classification*) dan deteksi anomali tanpa supervisi (*unsupervised anomaly detection*).
- **Keputusan:** Menerapkan protokol **Normal-Only Learning**.
- **Rasional Ilmiah:**
  Pada lini manufaktur riil, distribusi jenis cacat masa depan tidak terbatas (*open-world novelty*), dan jumlah produk cacat sangat langka. Menggunakan citra cacat saat pelatihan melanggar asumsi dasar inspeksi otomatis industri. Bank memori model hanya boleh dibangun dari citra normal (`ok_front`).

---

## 4. Keputusan 4: Pemilihan Arsitektur PatchCore
- **Konteks:** Memilih arsitektur anomali antara metode rekonstruksi (Autoencoder, GAN), densitas aliran normalisasi (FastFlow), atau representasi memori patch (PatchCore).
- **Keputusan:** Mengadopsi **PatchCore** (Roth et al., CVPR 2022) dengan backbone WideResNet50-2.
- **Rasional Ilmiah:**
  PatchCore menggabungkan fitur multiskala `layer2` dan `layer3` dengan *minimax greedy coreset subsampling*. Metode ini tidak memerlukan pelatihan jaringan generatif yang rawan *mode collapse*, menghasilkan skor anomali deterministik berbasis jarak terdekat $L_2$, dan menyediakan peta panas anomali 2D yang dapat diinterpretasikan secara langsung.

---

## 5. Keputusan 5: Kebutuhan Himpunan Validasi Normal Terpisah
- **Konteks:** Sebagian besar publikasi benchmark akademis menggabungkan seluruh sampel normal sisa ke dalam data uji.
- **Keputusan:** Membagi sampel normal menjadi **350 Train Normal, 80 Validation Normal, dan 89 Test Normal** (+ 781 Test Defective).
- **Rasional Ilmiah:**
  Sistem inspeksi industri membutuhkan data validasi normal independen untuk mengukur dispersi skor nominal unseen dan menentukan ambang batas keputusan operasional $\tau$ sebelum sistem dideploy ke lini produksi.

---

## 6. Keputusan 6: Larangan Keras Optimasi Threshold Menggunakan Data Uji (*No Test-Peeking*)
- **Konteks:** Banyak *codebase* publik dan notebook Kaggle menentukan threshold optimal dengan menyapu nilai F1-score tertinggi pada test set (*post-hoc test threshold tuning*).
- **Keputusan:** **Melarang keras optimasi threshold menggunakan label data uji**.
- **Rasional Ilmiah:**
  Menyesuaikan ambang batas menggunakan label uji adalah bentuk penipuan ilmiah (*data leakage / test-set peeking*) yang menghasilkan estimasi performa optimis palsu. Kami mengalibrasi threshold secara ketat menggunakan **persentil ke-95 dari skor validasi normal**.

---

## 7. Keputusan 7: Penundaan Eksperimen Pergeseran Pencahayaan (*Illumination Shift*)
- **Konteks:** Riset jangka panjang laboratorium adalah ketahanan model terhadap pergeseran domain (*illumination shift*).
- **Keputusan:** Menunda simulasi pergeseran pencahayaan dan memfokuskan fase ini pada pembentukan **baseline murni yang defensif dan terverifikasi**.
- **Rasional Ilmiah:**
  Sebelum menguji degradasi performa di bawah perturbasi pencahayaan buatan, kita wajib membuktikan bahwa model mampu mencapai akurasi optimal pada kondisi orisinal. Tanpa baseline yang teruji, klaim mengenai efek *domain shift* tidak memiliki landasan komparasi yang valid.
