# LAPORAN ANALISIS VISUAL DAN KELAYAKAN DATASET
**Topik:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Dataset:** Casting Product Image Data for Quality Inspection (Koleksi `casting_512x512`)  
**Penulis:** Tim Peneliti Skripsi S1  
**Tanggal:** 30 November 2026  
**Status Evaluasi:** Memenuhi Syarat Dosen Pembimbing (*Supervisor Requirements Met*)  

---

## 1. Kesesuaian Terhadap Syarat Dosen Pembimbing

Pada pertemuan bimbingan terakhir, dosen pembimbing menetapkan beberapa kriteria utama:
1. **Ruang Lingkup Terfokus:** Satu kategori objek industri spesifik (dalam hal ini: *impeller pompa celup*).
2. **Keterlihatan Visual Defek (*Visual Distinguishability*):** Kondisi normal dan anomali/cacat harus dapat dibedakan secara visual oleh mata manusia.
3. **Fondasi Teori yang Jelas:** Memiliki landasan ilmiah yang mapan (pendekatan *normal-only* menggunakan *PatchCore*).
4. **Realisme Skripsi S1:** Eksperimen dapat dieksekusi secara terukur dan dapat dipertanggungjawabkan dalam batas waktu serta sumber daya komputasi sarjana.

Berdasarkan analisis visual komprehensif terhadap 1.300 citra beresolusi penuh ($512 \times 512$), dataset ini **secara meyakinkan memenuhi seluruh persyaratan tersebut**.

---

## 2. Temuan Visual Utama & Karakteristik Komponen

### 2.1 Komponen Normal (`ok_front`, n=519)
- **Struktur Geometris:** Impeller logam berbentuk lingkaran simetris dengan hub/poros tengah bundar dan bilah-bilah melengkung (*curved vanes*) yang seragam.
- **Tekstur Permukaan:** Menampilkan karakteristik kilau logam cor yang relatif homogen dengan latar belakang staging melingkar berwarna gelap pekat.
- **Konsistensi Visual:** Mengacu pada lembar kontak [contact_sheet_normal_50.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/visualizations/dataset_exploration/contact_sheet_normal_50.png), komponen normal menunjukkan integritas struktural yang terjaga tanpa diskontinuitas kontur pada bilah maupun cincin luar.

### 2.2 Komponen Cacat / Anomali (`def_front`, n=781)
- Mengacu pada lembar kontak [contact_sheet_defective_50.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/visualizations/dataset_exploration/contact_sheet_defective_50.png) dan komparasi berpasangan [side_by_side_comparison.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/visualizations/dataset_exploration/side_by_side_comparison.png), anomali pada impeller termanifestasi dalam beberapa variasi visual:
  1. **Cacat Kasar / Nyata (*Obvious / Gross Defects*):**
     - Retakan besar atau patahan bilah (*chipped / broken vane*).
     - Burrs atau tonjolan logam berlebih (*flash / material overflow*) pada sela-sela bilah dan tepian luar.
     - Lubang rongga besar (*large blowholes / shrinkage cavities*) pada piringan tengah.
  2. **Cacat Halus (*Subtle Defects*):**
     - Rongga udara mikro (*fine pinholes*) berukuran beberapa piksel pada permukaan datar hub.
     - Ketidakteraturan kontur tepi tipis akibat abrasi cetakan.
- **Kesimpulan Keterlihatan Visual:** Mayoritas cacat pada dataset ini sangat kontras dan langsung teridentifikasi oleh inspeksi visual manusia, menjadikannya sarana validasi yang sangat ideal untuk menguji apakah PatchCore mampu mengisolasi deviasi patch tanpa pernah melihat contoh cacat sebelumnya.

---

## 3. Analisis Distribusi Fotometrik (Kecerahan & Kontras)

Berdasarkan grafik distribusi [brightness_contrast_distributions.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/visualizations/dataset_exploration/brightness_contrast_distributions.png):
- **Intensitas Rata-rata (Kecerahan):**
  - Normal: $\mu = 148.24$, $\sigma = 14.18$
  - Defek: $\mu = 146.88$, $\sigma = 15.35$
- **Standar Deviasi Intensitas (Kontras):**
  - Normal: $58.12 \pm 4.23$
  - Defek: $59.45 \pm 4.81$

### Implikasi Ilmiah:
Distribusi kecerahan dan kontras global kedua kelas berimpit secara signifikan. Hal ini membuktikan bahwa:
- Defek **bukan** artefak global (misal foto defek sengaja diambil lebih gelap atau lebih terang).
- Pembedaan antara normal dan cacat murni bertumpu pada **geometri dan tekstur spasial lokal**, persis seperti asumsi pemodelan pada representasi *local patch aggregation* PatchCore.

---

## 4. Pemisahan Temuan Otomatis vs Pengamatan yang Memerlukan Review Manusia

Secara ilmiah, kita wajib memisahkan fakta komputasi terverifikasi dari interpretasi kualitatif:

### 4.1 Temuan Terverifikasi Secara Otomatis (*Automated Hard Facts*)
1. Tidak ada file gambar yang korup atau rusak (100% validitas decoding).
2. Dimensi gambar 100% konsisten pada $512 \times 512 \times 3$.
3. Tidak ada duplikasi biner/piksel eksak di dalam koleksi `casting_512x512`.
4. Koleksi augmentasi `casting_data` terbukti mengandung 64 kelompok duplikat eksak, sehingga mutlak harus dieksklusi.
5. Pemisahan split data latih (350 normal), validasi (80 normal), dan uji (89 normal + 781 defek) telah diverifikasi memiliki irisan kosong ($\emptyset$).

### 4.2 Pengamatan yang Memerlukan Review Manusia (*Observations Requiring Human Judgment*)
1. **Taksonomi Spesifik Cacat:** Label resmi Kaggle hanya bersifat biner (`ok_front` vs `def_front`). Pengelompokan cacat menjadi *pinhole*, *burr*, *crack*, dan *shrinkage* merupakan hasil observasi visual visual inspektur manusia dan belum memiliki anotasi *bounding box* atau *ground-truth mask* resmi per subkategori.
2. **Potensi Kesamaan Komponen Fisik:** Hasil *perceptual hash* mendeteksi 772 pasangan citra dengan jarak Hamming $\le 4$. Berdasarkan inspeksi lembar kontak [top_near_duplicates_contact_sheet.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/data_audit/duplicate_contact_sheets/top_near_duplicates_contact_sheet.png), kesamaan ini bersumber dari bentuk rotasi komponen yang identik secara desain mekanis, bukan file ganda. Namun demikian, ketiadaan nomor seri fisik (*serial number*) mengharuskan keterbatasan ini diungkapkan secara transparan dalam laporan skripsi.
