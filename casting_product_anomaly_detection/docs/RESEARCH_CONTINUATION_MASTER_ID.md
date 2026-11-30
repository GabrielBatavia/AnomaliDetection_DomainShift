# DOKUMEN INDUK LANJUTAN RISET: AUDIT INDEPENDEN, BIAS FOTOMETRIK, DAN UJI STRES PENCAHAYAAN
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Judul Sementara Skripsi:** *Analisis Pengaruh Variasi Pencahayaan terhadap Stabilitas Anomaly Score PatchCore pada Deteksi Cacat Visual Komponen Casting Industri*  
**Tanggal:** 30 November 2026  

---

## 1. Konteks Riset & Persyaratan Pembimbing

Penelitian skripsi S1 ini merupakan kelanjutan peralihan topik dari deteksi anomali akustik (MIMII DUE) menuju *computer vision* industri pada komponen manufaktur tunggal (impeller pompa celup, koleksi tidak teraugmentasi `casting_512x512` berisi 519 citra normal dan 781 citra defektif). Metodologi yang diadopsi adalah pembelajaran berbasis sampel normal murni (*normal-only anomaly detection*): bank memori PatchCore dibangun dari 350 citra latih normal, ambang batas keputusan dikalibrasi pada 80 citra validasi normal (persentil ke-95), dan evaluasi dilakukan pada 870 citra uji (89 normal, 781 defek).

---

## 2. Ringkasan Hasil Audit Independen Baseline (`AUDIT002`)

1. **Integritas File, Kanal, & Rekomputasi Metrik:**
   - Seluruh 1.300 citra $512 \times 512$ valid (0 korup), berformat JPEG 3-kanal RGB dengan nilai piksel identik di ketiga kanal (`max_interchannel_pixel_diff = 0`).
   - Rekomputasi independen seluruh metrik `EXP001` cocok hingga 5 desimal (AUROC `0.99734`, AP `0.99970`, Akurasi `0.98161`, Balanced Accuracy `0.93998`, TN=79, FP=10, FN=6, TP=775).
2. **Reproduktibilitas Baseline (Reproduksi A & B):**
   - Inferensi ulang checkpoint `EXP001` menghasilkan 0 pembalikan prediksi (*max diff* $= 4.997 \times 10^{-6}$).
   - Konstruksi ulang bank memori dari nol menggunakan konfigurasi asli menghasilkan matriks `[5000, 1536]` yang **identik secara bitwise** (`max_abs_diff = 0.0`, `prediction_flips = 0`), kini dilengkapi verifikasi provenance kriptografis melalui [src/utils/provenance.py](file:///F:/SkripsiIndo/casting_product_anomaly_detection/src/utils/provenance.py).
3. **Klasifikasi Implementasi (*Simplified PatchCore*):**
   - Implementasi aktual memiliki rasio coreset efektif **$1{,}395\%$** ($5.000 / 358.400$, karena `target_capacity=5000` menimpa `coreset_ratio=0.1`) dan menggunakan skoring **1-NN $L_2$ murni** tanpa *density reweighting* $b=9$ dari Roth et al. (2022).
4. **Kandidat Duplikat Dekat & Lisensi:**
   - Tidak terdeteksi duplikat eksak internal (*no detected exact-duplicate leakage*). Namun, dari 772 kandidat pHash ($d_H \le 4$), 50 pasangan lintas-label terkonfirmasi sebagai komponen berbeda dengan cacat nyata, sedangkan di antara pasangan normal-normal terdapat **15 kandidat kuat *repeated capture* lintas train–test** ($\text{SSIM}_0$ hingga `0.9405`). Karena ketiadaan ID fisik komponen, independensi komponen fisik tidak dapat diklaim secara konklusif.
   - API Kaggle mengonfirmasi lisensi resmi **`CC BY-NC-ND 4.0`** (melarang distribusi citra termodifikasi).
5. **Koreksi Peta Panas:**
   - Normalisasi per-citra pada `EXP001` diganti dengan skala warna tetap bersama yang dibekukan dari 80 peta validasi normal (`vmin = 1.17`, `vmax = 3.79`) di [outputs/audit002/corrected_heatmaps/](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/corrected_heatmaps/).

---

## 3. Investigasi Bias Fotometrik (`EXP002`)

1. **Perbedaan Fotometrik Antar-Kelas:**
   - Citra normal rata-rata lebih terang secara signifikan ($148.953 \pm 9.064$) dibanding citra defektif ($138.557 \pm 8.568$; selisih $+10.40$, Cohen's $d = 1.186$, Welch $p_{\text{Holm}} = 5.12 \times 10^{-79}$), dan perbedaan tetap bertahan pada area *foreground* komponen ($180.53$ vs $170.28$, $d = 0.959$).
2. **Baseline Diagnostik Fotometrik:**
   - Skor eksploratori `-mean_intensity` menghasilkan **AUROC `0.81925`**, mengonfirmasi keberadaan sinyal pembaur fotometrik. Namun pada ambang validasi persentil ke-95, kinerjanya lumpuh (FNR `86.68%`, Balanced Accuracy `56.10%`). Model referensi normal berbasis Mahalanobis `[brightness, contrast]` hanya mencapai AUROC `0.77788` (Balanced Accuracy `61.47%`).
3. **Asosiasi Skor PatchCore Intra-Kelas:**
   - Korelasi gabungan negatif ($r = -0.1242$) merupakan efek pembauran antar-kelas. Di dalam kelas normal ($n=89$) dan defektif ($n=781$) secara terpisah, **kontras (`std_intensity`) dan kecerahan *foreground* berkorelasi positif kuat dengan skor PatchCore** ($r = +0.4256$ pada normal; $r = +0.4139$ pada defektif).

---

## 4. Metodologi & Hasil Uji Stres Pergeseran Pencahayaan (`EXP003`)

Menggunakan checkpoint dan ambang batas tetap terverifikasi ($\tau = 2.367706$), seluruh 870 citra uji historis dievaluasi secara berpasangan di bawah 15 kondisi transformasi sintetis (Brightness $\alpha \in [0.60, 1.40]$, Gamma $\gamma \in [0.70, 1.40]$, Contrast $\beta \in [0.70, 1.30]$):

1. **Rezim 1 — Pergeseran Ambang Batas pada Peredupan Tanpa *Clipping* (`Outcome A`):**
   - Pada `brightness_0.60`, AUROC bertahan di `0.99623` ($\Delta = -0.00111$, 95% CI $[-0.00334, +0.00102]$), tetapi skor normal naik berpasangan sebesar $+0.11449$ ($p_{\text{Holm}} = 3.57 \times 10^{-15}$), mendorong 29 TN menjadi FP sehingga **FPR naik dari $11.24\%$ ke $43.82\%$** ($\Delta = +32.58$ pp).
2. **Rezim 2 — Keruntuhan Asimetris Akibat Saturasi *Clipping* & Amplifikasi Kontras (`Outcome A + B + C`):**
   - Pada `brightness_1.10`, $4.10\%$ piksel normal ter-clip di `1.0`, menurunkan AUROC ke `0.87357` dan menaikkan FPR ke `49.44%`. Pada `brightness_1.25` dan `1.40`, clipping normal mencapai $23.42\%$–$38.16\%$ dengan lonjakan skor normal $+1.202$ s.d. $+1.510$, meruntuhkan **AUROC menjadi `0.49320` dan `0.42535`** dengan **FPR `100.00%`**.
   - Penguatan kontras `contrast_1.15` dan `1.30` menaikkan FPR menjadi `80.90%` dan `100.00%` (AUROC `0.95098` dan `0.86799`).
3. **Kontras terhadap Gamma Tanpa *Clipping* & Pengurangan Kontras:**
   - `gamma_0.70` (mencerahkan tanpa clipping) mempertahankan AUROC `0.99551` dan FPR `8.99%`; `contrast_0.85` bahkan menekan FPR baseline menjadi **`3.37%`** (AUROC `0.99842`).
4. **Ketahanan Sensitivitas Defek (FNR):**
   - Di semua 15 kondisi, FNR tetap $\le 0.90\%$ (hipotesis H3 tidak didukung). Kegagalan operasional sepenuhnya berbentuk **inflasi alarm palsu (*FPR explosion*)**.

---

## 5. Interpretasi Ilmiah, Penjelasan Alternatif, & Keterbatasan

- **Penjelasan Alternatif Bias `EXP002`:** Perbedaan kecerahan antar-kelas kemungkinan berasal dari kondisi akuisisi tidak terkontrol (sesi pengambilan foto normal vs defek yang terpisah), bukan semata-mata perubahan fisik cacat.
- **Status Eksploratori Benchmark:** Seluruh evaluasi pada test set historis 870 citra bersifat **eksploratori** karena test set tersebut telah diinspeksi.
- **Simulasi Sintetis vs Dunia Nyata:** Transformasi piksel pada `EXP003` adalah uji stres kovariat sintetis dan tidak memodelkan perubahan spektral lampu nyata, arah bayangan 3D, maupun *auto-exposure* kamera pabrik.
- **Ketidakpastian Statistik:** Hanya terdapat 89 citra normal uji (15 di antaranya memiliki kandidat *repeated capture* lintas train–test), sehingga interval kepercayaan FPR cukup lebar (mis. 95% CI $\Delta\text{FPR}$ pada `b=0.60`: $[+23.60\%, +42.70\%]$).

---

## 6. Pertanyaan Riset Terbarui & Rekomendasi Langkah Berikutnya

- **Pertanyaan Riset Terbarui:** *Bagaimana menstabilkan skor anomali dan ambang batas keputusan PatchCore terhadap peredupan tanpa saturasi serta amplifikasi kontras/kliping pada inspeksi komponen cor reflektif tanpa mengorbankan sensitivitas deteksi cacat?*
- **Langkah Berikutnya (`EXP004` — Menunggu Persetujuan):** Menguji pra-pemrosesan normalisasi fotometrik atau penyelarasan intensitas yang hanya menggunakan statistik normal latih/validasi, serta menambahkan uji sensitivitas *group-aware* atas 63 kandidat *repeated capture* dan/atau dataset konfirmasi eksternal independen.
