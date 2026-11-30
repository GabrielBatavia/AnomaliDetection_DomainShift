# ANALISIS KESENJANGAN RISET (RESEARCH GAP ANALYSIS)
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Tanggal:** 30 November 2026  

---

## 1. Tinjauan Kritis Posisi Literatur Terkait

1. **Roth et al. (CVPR 2022) — *PatchCore*:**
   - Menetapkan arsitektur standar *memory-bank* dan *coreset subsampling* untuk deteksi anomali industri dengan evaluasi dominan berupa *image/pixel AUROC* pada kondisi pencahayaan konstan (MVTec AD), serta evaluasi F1 optimal pasca-uji (*post-hoc*). Belum mengkaji stabilitas operasional ambang batas tetap (*fixed validation-calibrated threshold*) ketika citra uji mengalami pergeseran fotometrik.
2. **Farady et al. (Sensors 2023) — *HIT-MiLF*:**
   - Telah meneliti transformasi *brightness*, *contrast*, *noise*, dan *shadow* pada dataset *Metal Casting* (MC) dan MVTec Metal-nut menggunakan *hierarchical image transformation* + GMM. Oleh karena itu, **kami tidak mengklaim sebagai studi pertama yang menguji variasi kecerahan/kontras pada produk cor**. Namun, Farady et al. berfokus pada arsitektur HIT-MiLF/GMM sebagai modul augmentasi pelatihan dan tidak membedah mekanisme kegagalan asimetris antara *non-clipping darkening* vs *highlight saturation clipping* pada skor jarak terdekat PatchCore serta tidak memisahkan efek bias kecerahan bawaan dataset (`normal` vs `defective`).
3. **Lim, Suh, & Hur (JKIIE 2025) — *Pixel-level Anomaly Detection for Casting Process*:**
   - Menggunakan dataset impeller casting turunan Kaggle dengan anotasi masker piksel baru (`Casting-impeller-dataset`) dan melaporkan AUROC tingkat citra PatchCore sebesar $99.4\%$ serta pixel AUROC $90.0\%$. Studi ini berfokus pada peningkatan resolusi lokalisasi melalui *transposed convolution* pada kondisi pencahayaan asli tanpa uji stres pergeseran pencahayaan maupun audit bias fotometrik antar-kelas. *(Catatan: Nilai AUROC $99.4\%$ pada studi Lim et al. dan $99.73\%$ pada `EXP001` kami tidak dapat dibandingkan langsung sebagai klaim keunggulan karena perbedaan split, anotasi, dan penyederhanaan implementasi).*
4. **Kwak & Lee (IJPEM-GT 2026) — *Dual-Encoder Generative Anomaly Detection*:**
   - Mengusulkan WGAN-GP *dual-encoder* pada permukaan cor untuk menangani tekstur kasar tanpa pengawasan, namun tidak mengevaluasi ketahanan ambang batas PatchCore terhadap pergeseran pencahayaan sintetis.

---

## 2. Kesenjangan Riset Spesifik yang Terkonfirmasi oleh Bukti EXP002 & EXP003

Berdasarkan bukti empiris dari `AUDIT002`, `EXP002`, dan `EXP003`, celah riset (*research gap*) yang spesifik, realistis untuk Skripsi S1, dan didukung data aktual adalah:

1. **Kesenjangan 1 — Pemisahan Dua Rezim Kegagalan Pencahayaan pada PatchCore:**
   - Literatur sering memperlakukan *"illumination shift"* sebagai satu kategori homogen. Eksperimen `EXP003` membuktikan adanya **dua rezim kegagalan yang berbeda secara fundamental** pada produk cor logam reflektif:
     - **Rezim 1 (*Threshold Calibration Drift without Ranking Collapse*):** Pada peredupan moderat hingga kuat tanpa saturasi (`brightness_0.60`, `0.75`, `gamma_1.40`), kemampuan ranking AUROC tetap $>0.996$, tetapi pergeseran skor asimetris pada citra normal melumpuhkan keputusan biner pada $\tau$ tetap (FPR naik dari $11.24\%$ menjadi $43.82\%$).
     - **Rezim 2 (*Clipped Saturation & Contrast Amplification Collapse*):** Pada pencerahan multiplikatif (`brightness >= 1.10`) dan penguatan kontras (`contrast >= 1.15`), komponen normal yang memang lebih terang mengalami *highlight/shadow clipping* jauh lebih berat, memicu fitur tekstur saturasi palsu sehingga baik AUROC maupun FPR runtuh drastis (AUROC $0.997 \to 0.425$, FPR $\to 100\%$).
2. **Kesenjangan 2 — Bias Fotometrik Bawaan Dataset & Asosiasi Kontras Intra-Kelas:**
   - `EXP002` membuktikan adanya perbedaan kecerahan sistematis antara kelas normal ($148.95$) dan defek ($138.56$, Cohen's $d=1.186$), sekaligus menunjukkan bahwa di dalam **masing-masing kelas secara terpisah**, kontras citra berkorelasi positif ($r \approx 0.42$) dengan skor anomali PatchCore — menjelaskan mengapa pengurangan kontras ringan (`contrast_0.85`) justru menurunkan FPR baseline dari $11.24\%$ menjadi $3.37\%$.

---

## 3. Penegasan Klaim Kebaruan yang Defensif

- Kami **tidak** mengklaim menjadi yang pertama menerapkan PatchCore pada dataset casting.
- Kami **tidak** mengklaim bahwa dataset Kaggle merepresentasikan variasi pencahayaan pabrik riil lintas kamera/pabrik.
- Kontribusi ilmiah yang diajukan berfokus pada **karakterisasi diagnostik dan analisis ketahanan operasional (*operational threshold & score stability*) PatchCore terhadap pergeseran fotometrik terkontrol dan bias kecerahan bawaan pada inspeksi impeller cor**.
