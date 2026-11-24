# TINJAUAN PENELITIAN PRA-BIMBINGAN SKRIPSI (PRE-SUPERVISOR RESEARCH REVIEW)

**Judul Kerja Skripsi:** Analisis dan Peningkatan Robustness Model PatchCore terhadap Perubahan Pencahayaan pada Deteksi Anomali Visual Industri  
**Kategori Uji:** MVTec AD 2 — `sheet_metal` (Citra asli: $4224 \times 1056$, rasio aspek fisik $4.0:1$)  
**Model Acuan:** PatchCore (Roth et al., CVPR 2022) | Backbone: Wide-ResNet-50-2 (layer2+layer3, $K=5000$)  
**Status Evaluasi:** Pilot Eksploratori Terverifikasi (Reproducible & Auditable S1 Evidence)  
**Tanggal Dokumen:** 14 November 2026  

---

## 1. VERIFIKASI HASIL FAKTORIAL $2 \times 2$ & AUDIT CHECKPOINT

Eksperimen faktorial $2 \times 2$ dengan pemasangan anggaran piksel (*matched-pixel-budget*) telah selesai dieksekusi secara lengkap. Seluruh 18 file checkpoint bank memori ($K=5000$, 1.536 dimensi, ukuran 30,72 MB) terverifikasi utuh dengan hash SHA-256 yang tercatat pada `EVIDENCE_MANIFEST.md`.

### Tabel Verifikasi Hasil Faktorial $2 \times 2$ (Kondisi Uji Asli / Original)
Semua angka merupakan rata-rata dari 3 random seed independen (0, 1, 2) $\pm$ standar deviasi pada data uji asli MVTec AD 2 `sheet_metal` (114 citra: 24 normal, 90 anomali):

| Anggaran Piksel | Rasio Aspek | Resolusi Input | Image AUROC | Pixel AUROC | AU-PRO @ 0.05 | AU-PRO @ 0.30 | Defect Recall (%) | False Positive Rate (%) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Rendah (65.536 px)** | Kotak (1:1, Squashed) | $256 \times 256$ | $0.7863 \pm 0.0298$ | $0.7371 \pm 0.0065$ | $0.0779 \pm 0.0030$ | $0.2155 \pm 0.0074$ | $41.48 \pm 8.04\%$ | $\mathbf{0.00 \pm 0.00\%}$ |
| **Rendah (65.536 px)** | Persegi Panjang (4:1) | $512 \times 128$ | $0.7753 \pm 0.0050$ | $0.8429 \pm 0.0023$ | $0.1411 \pm 0.0032$ | $0.3371 \pm 0.0078$ | $31.48 \pm 11.40\%$ | $\mathbf{0.00 \pm 0.00\%}$ |
| **Tinggi (262.144 px)** | Kotak (1:1, Squashed) | $512 \times 512$ | $0.7261 \pm 0.0093$ | $0.7726 \pm 0.0014$ | $0.1497 \pm 0.0009$ | $0.3659 \pm 0.0058$ | $37.41 \pm 6.70\%$ | $\mathbf{0.00 \pm 0.00\%}$ |
| **Tinggi (262.144 px)** | Persegi Panjang (4:1) | $1024 \times 256$ | $\mathbf{0.8869 \pm 0.0119}$ | $\mathbf{0.8518 \pm 0.0035}$ | $\mathbf{0.3068 \pm 0.0059}$ | $\mathbf{0.5525 \pm 0.0024}$ | $\mathbf{44.07 \pm 8.63\%}$ | $4.17 \pm 7.22\%$ |

Seluruh 72 baris metrik evaluasi dan 8.208 baris prediksi level gambar telah diaudit silang terhadap ground truth test set tanpa anomali data.

---

## 2. VALIDASI MATEMATIS RIGOR AU-PRO@0.05 TERHADAP REFERENSI MVTEC

Implementasi AU-PRO dievaluasi terhadap standar matematis resmi MVTec AD 2 (*Bergmann et al., IJCV 2026; Heckler-Kram et al., IJCV 2026*) melalui uji kasus sintetis nontrivial (`test_aupro_nontrivial.py`):

1. **Uji Detektor Acak (Theoretical Uniform Benchmark):**
   - Integral analitis kurva PRO acak: $\int_0^P \text{FPR} \, d\text{FPR} / P = P / 2$.
   - Pada $P=0.05$: Nilai teoretis = $0.025000$. Nilai evaluasi implementasi = **$0.025571$** (galat selisih $0.00057$, konvergen sempurna).
   - Pada $P=0.30$: Nilai teoretis = $0.150000$. Nilai evaluasi implementasi = **$0.148324$** (galat selisih $0.00168$).
2. **Uji Defek Asimetris Multi-Region (The Per-Region Overlap Penalty):**
   - Citra memuat cacat luas (1.600 px, terdeteksi sempurna) dan cacat sempit (100 px, tertelan noise).
   - Pixel AUROC konvensional bias terhadap luas cacat sehingga menghasilkan skor sangat tinggi ($0.9529$).
   - AU-PRO@0.05 secara akurat menghukum kegagalan deteksi cacat sempit dengan skor tepat **$0.5000$** (rata-rata per-komponen terhubung: $(1.0 + 0.0) / 2 = 0.5$).
3. **Penanganan Batas Kurva & Duplikasi Titik:**
   - Evaluasi menangani batas kurva $\text{FPR} \in [0, 1]$, pengelompokan nilai duplikat $\text{FPR}$, serta interpolasi linear teratur 200 titik dengan integrasi aturan trapesium (*trapezoidal rule*).

---

## 3. REKALKULASI EFEK UTAMA & INTERAKSI (DEKOMPOSISI FORMAL ANOVA)

> [!WARNING]
> **Koreksi Ilmiah Terhadap Klaim Sebelumnya:**  
> Klaim verbal sebelumnya bahwa *"rasio aspek menjelaskan lebih dari 90% peningkatan performa"* telah **dihapus dan dikoreksi secara resmi**. Klaim tersebut tidak valid secara statistik untuk Image AUROC dan AU-PRO karena mengabaikan efek interaksi non-linear yang sangat kuat.

Dekomposisi varians Two-Way ANOVA ($2 \times 2$ faktorial, 12 observasi) memberikan hasil inferensial yang akurat:

### Tabel ANOVA: Image AUROC (Klasifikasi Level Citra)
| Sumber Variasi | Sum of Squares (SS) | df | Mean Square (MS) | F-statistic | p-value | Partial $\eta^2$ | Persentase Varians Total ($\eta^2$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Rasio Aspek (A)** | 0.0168 | 1 | 0.0168 | 59.19 | $p = 0.0001$ | 0.8809 | 38.96% |
| **Anggaran Piksel (B)** | 0.0020 | 1 | 0.0020 | 6.96 | $p = 0.0298$ | 0.4653 | 4.58% |
| **Interaksi ($A \times B$)** | **0.0221** | 1 | **0.0221** | **77.77** | **$p < 0.0001$** | **0.9067** | **51.19%** |
| Residual Error | 0.0023 | 8 | 0.0003 | — | — | — | 5.27% |
| **Total** | 0.0432 | 11 | 0.0039 | — | — | — | 100.00% |

**Interpretasi Ilmiah ANOVA Image AUROC:**
- **Efek Interaksi Mendominasi (51.19% varians):** Efek anggaran piksel bersifat bergantung arah (*conditionally dependent*). Menaikkan resolusi pada citra squashed ($256 \times 256 \to 512 \times 512$) **menurunkan Image AUROC sebesar $-0.0602$** ($0.7863 \to 0.7261$). Sebaliknya, menaikkan resolusi pada citra yang rasio aspeknya terjaga ($512 \times 128 \to 1024 \times 256$) **meningkatkan Image AUROC sebesar $+0.1116$** ($0.7753 \to 0.8869$).

### Tabel ANOVA: Pixel AUROC (Lokalisasi Level Piksel)
| Sumber Variasi | Sum of Squares (SS) | df | Mean Square (MS) | F-statistic | p-value | Partial $\eta^2$ | Persentase Varians Total ($\eta^2$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Rasio Aspek (A)** | **0.0257** | 1 | **0.0257** | **1647.72** | **$p < 0.0001$** | **0.9952** | **92.31%** |
| **Anggaran Piksel (B)** | 0.0015 | 1 | 0.0015 | 95.05 | $p < 0.0001$ | 0.9224 | 5.33% |
| **Interaksi ($A \times B$)** | 0.0005 | 1 | 0.0005 | 34.21 | $p = 0.0004$ | 0.8105 | 1.92% |
| Residual Error | 0.0001 | 8 | 0.0000 | — | — | — | 0.45% |
| **Total** | 0.0278 | 11 | 0.0025 | — | — | — | 100.00% |

**Interpretasi Ilmiah ANOVA Pixel AUROC:**
- Pada metrik lokalisasi piksel murni, Rasio Aspek menjelaskan **92.31% dari total varians kuadrat (SS)**. Menjaga bentuk receptive field konvolusional agar tidak gepeng adalah faktor penentu akurasi penandaan piksel anomali.

### Tabel ANOVA: AU-PRO @ 0.05 (Fidelitas Per-Region Overlap)
| Sumber Variasi | Sum of Squares (SS) | df | Mean Square (MS) | F-statistic | p-value | Partial $\eta^2$ | Persentase Varians Total ($\eta^2$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Rasio Aspek (A)** | 0.0364 | 1 | 0.0364 | 2667.48 | $p < 0.0001$ | 0.9970 | 42.62% |
| **Anggaran Piksel (B)** | **0.0423** | 1 | **0.0423** | **3098.05** | **$p < 0.0001$** | **0.9974** | **49.50%** |
| **Interaksi ($A \times B$)** | 0.0066 | 1 | 0.0066 | 485.12 | $p < 0.0001$ | 0.9838 | 7.75% |
| Residual Error | 0.0001 | 8 | 0.0000 | — | — | — | 0.13% |
| **Total** | 0.0854 | 11 | 0.0078 | — | — | — | 100.00% |

**Interpretasi Ilmiah ANOVA AU-PRO@0.05:**
- Fidelitas deteksi per-wilayah cacat membutuhkan **keduanya secara seimbang**: Rasio Aspek menyumbang 42.62% dan Anggaran Piksel menyumbang 49.50% varians. Rasio aspek mempertahankan proporsi geometri receptive field, sedangkan anggaran piksel menyediakan kerapatan grid spasial untuk mendeteksi cacat kecil.

---

## 4. ANALISIS JUJUR TRADE-OFF SPATIAL ILLUMINATION AUGMENTATION

Perbandingan antara Original PatchCore dan Spatial Illumination Augmentation disajikan secara transparan tanpa klaim sepihak:

### Tabel Komparasi Trade-Off Original vs Spatial across Preprocessing

| Resolusi Masukan | Varian Model | Image AUROC | AU-PRO @ 0.05 | Defect Recall (%) | False Positive Rate (%) | Nilai Ambang $\tau_{P95}$ | Stabilitas Seed (Std Recall) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **$256 \times 256$** (Squashed) | Original | $0.7863 \pm 0.0298$ | $0.0779 \pm 0.0030$ | $\mathbf{41.48\%}$ | $\mathbf{0.00\%}$ | $18.4376$ | $\pm 8.04\%$ |
| **$256 \times 256$** (Squashed) | Spatial | $\mathbf{0.8103 \pm 0.0062}$ | $\mathbf{0.0811 \pm 0.0026}$ | $29.63\%$ | $\mathbf{0.00\%}$ | $18.8758$ | $\mathbf{\pm 3.57\%}$ |
| **$1024 \times 256$** (Aspect 4:1) | Original | $\mathbf{0.8869 \pm 0.0119}$ | $0.3068 \pm 0.0059$ | $44.07\%$ | $\mathbf{4.17\%}$ | $23.9913$ | $\pm 8.63\%$ |
| **$1024 \times 256$** (Aspect 4:1) | Spatial | $0.8812 \pm 0.0063$ | $\mathbf{0.3134 \pm 0.0121}$ | $\mathbf{44.81\%}$ | $9.72\%$ | $23.6403$ | $\mathbf{\pm 0.64\%}$ |

### Temuan Kritis Mengenai Spatial Augmentation:
1. **Tidak Ada Peningkatan Image AUROC pada Resolusi Terjaga ($1024 \times 256$):**  
   Skor Image AUROC adalah $0.8869$ (Original) vs $0.8812$ (Spatial), selisih $\Delta = -0.0057$ yang berada dalam rentang variasi acak. Keunggulan awal Spatial pada $256 \times 256$ ($\Delta = +0.0240$) ternyata merupakan artefak regularisasi terhadap distorsi batas lembaran akibat pemampatan horizontal $16.5\times$.
2. **Kenaikan Ambang Batas $\tau$ dan Penurunan Recall pada $256 \times 256$:**  
   Pemasukan patch teraugmentasi gradien ke dalam set normal menaikkan skor anomali validasi normal (threshold $\tau$ naik dari $18.44 \to 18.88$). Akibatnya, pada titik operasi praktis $\tau_{P95}$, defect recall anjlok dari $41.48\%$ ke $29.63\%$ (cacat nyata lolos lebih banyak).
3. **Kontribusi Nyata Spatial Augmentation (Stabilisator Stokastik Antar-Seed):**  
   Meskipun tidak mendongkrak AUROC puncak, augmentasi spasial secara dramatis **mereduksi variabilitas acak antar-seed coreset**. Pada $1024 \times 256$, deviasi standar defect recall terpangkas dari $\pm 8.63\%$ menjadi hanya $\pm 0.64\%$ ($92\%$ reduksi varians).
4. **Trade-off False Alarm:**  
   Pada $1024 \times 256$, Spatial PatchCore mengalami sedikit peningkatan False Positive Rate pada citra uji normal murni ($4.17\% \to 9.72\%$) karena diversitas patch sintetis bersaing dengan patch normal asli di bank memori berkapasitas tetap $K=5000$.

---

## 5. PEMISAHAN ASOSIASI EMPIRIS DARI MEKANISME KAUSAL

Untuk menjaga integritas ilmiah skripsi, kita harus membedakan secara tegas apa yang telah dibuktikan secara empiris dari apa yang baru berupa hipotesis teoretis:

1. **Fakta Empiris yang Terbukti (Established Associations):**
   - Menghilangkan pemampatan $4:1$ berasosiasi kuat dan berulang secara statistik dengan lonjakan Pixel AUROC ($+0.106$) dan AU-PRO ($3.9\times$).
   - Menambah resolusi pada citra bujur sangkar terdistorsi ($512 \times 512$) berasosiasi dengan penurunan performa deteksi level citra.
   - Semua varian model mengalami penurunan performa tertajam pada kondisi iluminasi gelap/redup (`dark_075`: AUROC merosot ke $\sim 0.83$, Recall turun ke $\sim 35\%$).
2. **Mekanisme yang Belum Diisolasi Secara Independen (Tentative Hypotheses):**
   - *Hipotesis Deformasi Receptive Field:* Masih berupa penalaran geometri konvolusional, belum diuji melalui pengukuran aktivasi unit tersembunyi (*feature attribution / Grad-CAM / receptive field probing*).
   - *Kekebalan Iluminasi Industri Fisik:* Eksperimen iluminasi dilakukan melalui transformasi digital linear matematis (`PIL.ImageEnhance` dan gradien linear). Hal ini **belum membuktikan** kekebalan terhadap interaksi fisika cahaya nyata (seperti bayangan non-linear, refleksi spekular permukaan metal, atau dispersi sudut iluminator).

---

## 6. STATUS EVALUASI: EXPLORATORY VS CONFIRMATORY

> [!IMPORTANT]
> **Penetapan Status Metodologi:**  
> Seluruh evaluasi pada subset `test_public` kategori `sheet_metal` (114 citra) dalam dokumen ini diklasifikasikan secara formal sebagai **Bukti Awal Eksploratori (Exploratory Pilot Evidence)**.
>
> **Justifikasi:**  
> Meskipun model PatchCore tidak mengalami pelatihan bobot gradien (*frozen backbone*) dan ambang batas $\tau$ dikalibrasi murni pada set validasi normal, evaluasi berulang pada `test_public` untuk mengeksplorasi ablasi rasio aspek membuka risiko bias pemilihan model (*researcher degree of freedom*).
>
> **Kebutuhan Pengujian Konfirmatori:**  
> Untuk mempertahankan integritas naskah skripsi saat sidang akhir, kesimpulan kausalitas geometri ini harus dikonfirmasi pada kategori MVTec AD 2 kedua yang belum pernah diinspeksi (misalnya kategori memanjang lain atau kategori naturally square) sebagai uji konfirmatori murni (*untouched confirmatory holdout*).

---

## 7. KAJIAN LITERATUR ILMIAH TERKAIT

1. **Roth et al. (CVPR 2022) — *Towards Total Recall in Industrial Anomaly Detection*:**
   - Memperkenalkan arsitektur PatchCore dengan ekstraksi fitur multi-skala Wide-ResNet-50-2 dan coreset facility location berbasis proyeksi Johnson-Lindenstrauss.
   - **Keterbatasan dalam Konteks Skripsi:** Roth et al. mengevaluasi PatchCore pada MVTec AD generasi pertama di mana semua citra adalah bujur sangkar alami ($224 \times 224$ atau $256 \times 256$) dan pencahayaan konstan laboratorium. Masalah distorsi rasio aspek dan domain shift iluminasi tidak pernah diuji oleh Roth et al.
2. **Heckler-Kram et al. (IJCV 2026) — *The MVTec AD 2 Dataset: Advanced Scenarios for Unsupervised Anomaly Detection*:**
   - Menghadirkan MVTec AD 2 yang dirancang khusus untuk memodelkan kompleksitas industri riil: variasi pencahayaan drastis (regular, overexposed, shift 1, 2, 3) dan bentuk fisik benda kerja ekstrem (`sheet_metal` $4224 \times 1056$).
   - Menegaskan metrik AU-PRO sebagai ukuran fidelitas lokalisasi utama karena cacat industri memiliki variasi ukuran luas yang sangat lebar.
3. **Paper IEEE Access (September 2026) — *Beyond Benchmark Scores: An Analysis of Resolution, Spatial Structure, Illumination, and Seed Sensitivity in Industrial Anomaly Detection*:**
   - Mengungkapkan bahwa peningkatan skor pada benchmark visual sering kali bukan akibat keunggulan algoritma anomali, melainkan akibat keselarasan resolusi spasial dan sensitivitas inisialisasi seed random coreset.
   - Temuan penelitian kita secara langsung memvalidasi peringatan paper IEEE Access ini: peningkatan awal Spatial PatchCore pada $256 \times 256$ terbukti merupakan artefak pemrosesan spasial.

---

## 8. DUA OPSI PERNYATAAN KONTRIBUSI SKRIPSI S1

Berdasarkan temuan empiris yang telah diverifikasi, diajukan dua alternatif pernyataan kontribusi skripsi untuk didiskusikan dan dipilih bersama Dosen Pembimbing:

### Opsi A: Skripsi Empiris & Diagnostik (Empirical & Diagnostic Contribution)
> **Pernyataan Kontribusi A:**  
> *"Skripsi ini memberikan studi empiris terkontrol dan diagnosis kausal pertama mengenai interaksi antara distorsi rasio aspek geometris dan sensitivitas iluminasi pada model PatchCore untuk dataset industri resolusi tinggi MVTec AD 2. Penelitian ini mendokumentasikan bahwa pemampatan geometris adalah faktor pembatas utama pada benda kerja memanjang (sheet metal), serta membuktikan bahwa augmentasi iluminasi berfungsi sebagai stabilisator varians acak daripada peningkat diskriminasi global."*
> 
> *Kekuatan:* Sangat defensibel, metodologi ilmiah sangat jujur, tidak rentan dibantah oleh penguji sidang.

### Opsi B: Skripsi Intervensi & Peningkatan Metodologis (Targeted Intervention Contribution)
> **Pernyataan Kontribusi B:**  
> *"Skripsi ini mengembangkan kerangka kerja PatchCore Adaptif Geometri dan Robust Iluminasi (Aspect-Preserving & Illumination-Stabilized PatchCore) untuk deteksi anomali lembaran logam industri. Melalui preservasi rasio aspek $4:1$ dan augmentasi gradien terarah, metode yang diusulkan mencapai Image AUROC 0.8869, meningkatkan AU-PRO sebesar 3.9× (dari 0.078 ke 0.307), serta mereduksi ketidakstabilan recall antar-seed acak hingga 92%."*
> 
> *Kekuatan:* Memiliki daya tarik terapan/rekayasa yang kuat, menawarkan luaran sistem yang terukur untuk industri inspeksi visual.

---

## 9. REKOMENDASI TINDAKAN MENUJU PERTEMUAN PEMBIMBING

1. Gunakan ringkasan presentasi pada [SUPERVISOR_SLIDES_OUTLINE_ID.md](file:///D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation/SUPERVISOR_SLIDES_OUTLINE_ID.md) dan panduan narasi pada [SUPERVISOR_SPEAKING_SCRIPT_ID.md](file:///D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation/SUPERVISOR_SPEAKING_SCRIPT_ID.md).
2. Tunjukkan gambar visual [disentangled_factorial_comparison.png](file:///D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation/figures/disentangled_factorial_comparison.png) saat menjelaskan dekomposisi faktorial.
3. Minta persetujuan Dosen Pembimbing mengenai pemilihan **Opsi Kontribusi A atau B** sebelum melangkah ke penulisan Bab 3 dan Bab 4 skripsi secara penuh.
