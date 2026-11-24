# Outline Presentasi Bimbingan Skripsi (5 Slide)
**Topik:** Analisis dan Peningkatan Robustness Model PatchCore terhadap Perubahan Pencahayaan pada Deteksi Anomali Visual Industri

---

### Slide 1: Latar Belakang & Urgensi Masalah Industri
- **Peralihan Riset:** Melanjutkan konsep *domain shift* dari riset akustik (MIMII DUE) ke Computer Vision industri pada citra manufaktur riil.
- **Problem Praktis di Pabrik:** Sistem inspeksi visual otomatis sering menghasilkan alarm palsu (*false positive*) ketika lampu pabrik diganti, redup, atau sudut pencahayaan bergeser.
- **Landasan Literatur:** Paper MVTec AD 2 (IJCV 2026) mendokumentasikan penurunan signifikan performa model deteksi anomali di bawah pergeseran pencahayaan.

---

### Slide 2: Metodologi PatchCore & Protokol Anti-Leakage
- **Arsitektur Model (Roth et al., CVPR 2022):** Ekstraksi patch fitur multi-skala (layer2 + layer3 `wide_resnet50_2`), perataan lokal $3 \times 3$, dan reduksi coreset minimax facility location.
- **Protokol Tanpa Kebocoran (Zero-Leakage):**
  - Hanya citra *normal train* yang membentuk memori representasi.
  - Ambang batas keputusan ($\tau$) dikalibrasi secara ketat hanya dari persentil ke-95 citra *normal validation*.
  - Citra uji publik sama sekali tidak digunakan untuk kalibrasi maupun penentuan hiperparameter.
- **Kontrol Kapasitas Memori Adil:** Membatasi ukuran memory bank $K = 5000$ secara identik antara model baseline dan varian teraugmentasi.

---

### Slide 3: Desain Eksperimen Berpasangan (Paired Stress-Test)
- **Kondisi Pengujian Berpasangan:** Mengevaluasi citra uji yang sama di bawah 4 kondisi: `original`, `dark_075`, `bright_125`, dan `spatial_gradient`.
- **Indikator Kegagalan Terukur:**
  - Pergeseran skor anomali citra normal ($\Delta s$).
  - Tingkat pembalikan keputusan (*flip rate*) dari normal diterima menjadi alarm palsu ditolak.
  - Dampak terhadap *defect recall* pada cacat nyata.
- **Preservasi Cacat Mikro:** Menggunakan downsampling berbasis max-pooling agar goresan tipis tidak terhapus.

---

### Slide 4: Rencana Komparasi Tiga Varian (A vs B vs C)
- **Varian A (`patchcore_original`):** Baseline murni dari citra normal tanpa augmentasi.
- **Varian B (`patchcore_global`):** Pembentukan memori bank dengan variasi intensitas global terang/gelap ($K=5000$).
- **Varian C (`patchcore_spatial`):** Pembentukan memori bank dengan variasi gradien spasial horizontal ($K=5000$).
- **Analisis Trade-Off:** Memastikan penurunan false alarm tidak mengorbankan sensitivitas deteksi cacat asli.

---

### Slide 5: Status Terkini, Batasan, & Pertanyaan Bimbingan
- **Status Teknis:** 18 unit test validasi teknis dan anti-leakage lulus 100%; implementasi siap dieksekusi.
- **Status Data:** Menunggu ekstraksi dataset resmi MVTec AD 2 `sheet_metal` (137 train, 19 val, 114 test).
- **Pertanyaan untuk Dosen Pembimbing:**
  1. Apakah lingkup pengujian satu kategori tantangan reflektif (`sheet_metal`) sudah disetujui untuk milestone preliminary pilot?
  2. Apakah perlu menambahkan pengujian lintas kategori (misal: `fabric` untuk permukaan tekstur)?
