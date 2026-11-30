# LAPORAN EVALUASI VISUAL BASELINE PATCHCORE (EXP001)
**Topik:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Eksperimen:** `EXP001_PATCHCORE_ORIGINAL_BASELINE`  
**Model:** PatchCore (WideResNet50-2, `layer2` + `layer3`, Coreset $K=5000$)  
**Ambang Batas Kalibrasi:** $\tau = 2.36771$ (Persentil ke-95 Validasi Normal)  
**Tanggal:** 30 November 2026  

---

## 1. Ringkasan Kuantitatif Baseline

Eksperimen baseline dievaluasi pada 870 citra uji tidak teraugmentasi (`casting_512x512`: 89 normal, 781 defek):
- **Image-level AUROC:** **99.73%** ($0.99734$)
- **Average Precision (AP):** **99.97%** ($0.99970$)
- **Akurasi Klasifikasi:** **98.16%**
- **Balanced Accuracy:** **93.99%**
- **Sensitivitas / Recall Defek:** **99.23%** (775 dari 781 produk cacat terdeteksi)
- **Spesifisitas Normal:** **88.76%** (79 dari 89 produk normal lolos)
- **Laju Lolos Cacat (*False Negative Rate*):** **0.77%** ($6 / 781$)
- **Laju Alarm Palsu (*False Positive Rate*):** **11.24%** ($10 / 89$)

---

## 2. Analisis Panel Inspeksi Visual

Empat belas panel inspeksi visual komprehensif beresolusi tinggi telah di-render di direktori [outputs/visualizations/baseline/](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/visualizations/baseline/). Setiap panel menyajikan 4 kolom komparasi:
1. Citra Asli ($512 \times 512$).
2. Citra Masukan Model Ter-resize ($256 \times 256$) dengan label ground-truth.
3. Peta Panas Anomali 2D (*Heatmap Continuous Scale*) dengan nilai skor anomali terhadap ambang batas $\tau$.
4. *Overlay* Peta Panas pada Komponen Asli dengan status keputusan.

---

### 2.1 Analisis True Positives (TP — Produk Cacat Terdeteksi Akurat)
- **Contoh Sampel:** `cast_def_0_1188` (Skor: $4.4143 \gg \tau$), `cast_def_0_25` (Skor: $3.8912$).
- **Karakteristik Visual Heatmap:**
  - Peta panas anomali 2D secara otomatis mengonsentrasikan intensitas puncaknya (*hotspots* berwarna merah terang) persis di atas lokasi defek fisik.
  - Pada cacat patahan bilah (*chipped vane*) dan lubang gas (*blowholes*), patch fitur lokal menghasilkan jarak Euclidean yang melonjak drastis ($>3.5$) terhadap bank memori normal.
  - Bagian impeller yang utuh tetap dingin (*cold / biru pekat*), membuktikan bahwa PatchCore tidak sekadar menebak acak, melainkan mengenali deviasi struktural lokal secara spasial.

---

### 2.2 Analisis True Negatives (TN — Produk Normal Lolos Jaminan Mutu)
- **Contoh Sampel:** `cast_ok_0_100` (Skor: $2.1415 < \tau$), `cast_ok_0_200` (Skor: $2.1890$).
- **Karakteristik Visual Heatmap:**
  - Keseluruhan permukaan impeller berwarna biru gelap homogen tanpa adanya konsentrasi nilai anomali lokal.
  - Seluruh patch fitur lokal berhasil dicocokkan dengan tetangga terdekat di bank memori $\mathcal{M}_{\text{core}}$ pada jarak aman di bawah ambang batas $\tau = 2.36771$.

---

### 2.3 Analisis False Positives (FP — Alarm Palsu pada Produk Normal, n=10)
- Dari 89 citra normal pada test set, terdapat 10 sampel yang menghasilkan skor sedikit di atas ambang batas $\tau$ ($2.37 \le S \le 2.52$).
- **Investigasi Visual Penyebab:**
  1. **Pantulan Cahaya Berlebih (*Specular Glare*):** Pada area hub poros tengah beberapa impeller normal, sudut pantulan cahaya LED menciptakan titik putih sangat terang (*hotspot saturation*) yang tidak ada pada sampel latih, memicu deviasi fitur konvolusi.
  2. **Batasan Staging / Ring Boundary:** Sedikit pergeseran posisi impeller yang menyentuh batas cincin staging luar menyebabkan patch tepi menangkap kontras gelap-terang yang tidak lazim.
- **Konteks Industri:** Laju alarm palsu $11.2\%$ pada lini manufaktur merupakan *trade-off* konservatif yang lebih aman daripada meloloskan produk cacat ke konsumen, namun tetap menjadi target perbaikan pada tahap rekayasa ketahanan pencahayaan berikutnya.

---

### 2.4 Analisis False Negatives (FN — Cacat yang Lolos, n=6)
- Dari 781 produk cacat, hanya 6 citra ($0.77\%$) yang memperoleh skor di bawah ambang batas $\tau$ ($2.28 \le S < 2.36$).
- **Investigasi Visual Penyebab:**
  - Cacat pada sampel-sampel ini berupa rongga mikro (*ultra-fine pinholes*) berukuran diameter $\approx 1-2$ piksel pada area permukaan dengan tekstur kasar alami.
  - Saat citra di-resize dari $512 \times 512$ menjadi $256 \times 256$, operasi downsampling interpolasi bilinear memperhalus kontras cacat mikro tersebut, sehingga rata-rata fitur patch lokal pada jendela $3 \times 3$ teredam oleh piksel normal di sekitarnya.
- **Rekomendasi Skripsi:** Mempertahankan resolusi asli $512 \times 512$ pada penelitian lanjutan berpotensi mengeliminasi 6 kasus lolos ini secara total.

---

## 3. Batasan Metodologis Peta Panas (*Heatmap Localization Disclosure*)

Sesuai kaidah integritas ilmiah:
1. Peta panas yang dihasilkan PatchCore membuktikan **kemampuan lokalisasi kualitatif** yang sangat tajam dan dapat diinterpretasikan secara langsung oleh dosen pembimbing.
2. Namun demikian, **kami secara tegas tidak mengklaim metrik Pixel-level AUROC atau akurasi segmentasi numerik**, karena dataset resmi Kaggle tidak menyediakan *ground-truth mask* piksel terverifikasi.
3. Klaim performa penelitian ini difokuskan secara jujur dan defensif pada tingkat citra (**Image-level AUROC 99.73%** dan **Average Precision 99.97%**).
