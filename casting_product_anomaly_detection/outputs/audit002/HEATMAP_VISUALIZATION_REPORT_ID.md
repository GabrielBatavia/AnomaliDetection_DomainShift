# LAPORAN KOREKSI VISUALISASI PETA PANAS ANOMALI (AUDIT002)
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Audit ID:** `AUDIT002`  
**Konfigurasi Skala Tetap:** [heatmap_scale_config.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/heatmap_scale_config.json)  
**Manifes Panel Terkoreksi:** [corrected_heatmap_manifest.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/corrected_heatmaps/corrected_heatmap_manifest.csv)  

---

## 1. Masalah pada Visualisasi EXP001 Sebelumnya

Pada skrip `run_baseline_experiment.py` di `EXP001`, setiap peta panas anomali dinormalisasi secara independen per citra menggunakan rumus:
$$\tilde{H}_i = \frac{H_i - \min(H_i)}{\max(H_i) - \min(H_i) + 10^{-8}}$$

Normalisasi per-citra semacam ini menimbulkan distorsi interpretasi visual lintas citra (*misleading cross-image comparison*):
- Citra normal (*True Negative* atau *False Positive* tipis) yang hanya memiliki puncak jarak $2.2$–$2.5$ tetap direntangkan menjadi warna merah tua maksimal ($1.0$), sehingga secara visual tampak seolah-olah memiliki anomali seberat cacat parah ($>4.4$).
- Sebaliknya, perbandingan antara kondisi pencahayaan asli dan kondisi tergeser (*shifted illumination*) menjadi tidak bermakna apabila setiap kondisi merentang ulang batas warna maksimumnya.

---

## 2. Protokol Skala Warna Tetap Bersama (*Frozen Shared Color Scale*)

Untuk mengoreksi masalah tersebut secara ilmiah tanpa mengubah angka mentah `EXP001`:
1. Kami mengekstraksi seluruh peta anomali mentah ($32\times 32$ patch distances) dan peta ter-interpolasi yang dihaluskan Gaussian ($\sigma = 4.0$, resolusi $256\times 256$) dari **80 citra validasi normal** sebelum menyentuh citra uji.
2. Statistik peta terhaluskan validasi normal ($n=80$):
   - $\min = 0.6410$, $P_1 = 1.1652$, median $= 1.7126$, $P_{95} = 1.9615$, $P_{99} = 2.0426$, $\max = 2.3492$.
   - (Sebagai pembanding, pada grid patch mentah $32\times 32$ sebelum penghalusan Gaussian: $\min = 0.3244$, median $= 1.7436$, $P_{99} = 2.1531$, $\max = 2.5627$).
3. Kami membekukan batas skala warna bersama (*frozen shared limits*) menggunakan colormap `jet`:
   - **`vmin` = $1.17$** ($P_1$ peta terhaluskan validasi normal).
   - **`vmax` = $3.79$** ($\approx 1.6 \times \tau_{\text{val}}$, dengan $\tau_{\text{val}} = 2.36771$).

### Perbedaan Grid Patch Mentah vs Peta Terhaluskan
Setiap panel kini menampilkan **kolom terpisah** antara:
- **Kolom 3 (*Raw Patch Grid $32\times 32$*):** Jarak Euclidean 1-NN mentah per patch tanpa interpolasi atau blur. Nilai maksimum grid ini tepat sama dengan skor anomali tingkat citra (*image-level anomaly score*).
- **Kolom 4 (*Smoothed Map $256\times 256$*):** Peta hasil interpolasi bilinear dan *Gaussian smoothing* ($\sigma=4.0$). Operasi *smoothing* sedikit meredam puncak lonjakan satu-patch, sehingga nilai maksimum peta terhaluskan umumnya sedikit lebih rendah daripada skor mentah citra.
- **Dokumentasi *Clipping*:** Piksel di atas $3.79$ atau di bawah $1.17$ dicatat secara eksplisit jumlahnya pada judul panel dan kolom `clipped_high_pixels` / `clipped_low_pixels` di [corrected_heatmap_manifest.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/corrected_heatmaps/corrected_heatmap_manifest.csv).

---

## 3. Ringkasan Temuan dari 28 Panel Terkoreksi

Seluruh 28 panel telah dirender ke [outputs/audit002/corrected_heatmaps/](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/corrected_heatmaps/):
1. **True Positives (4 panel representatif, `TP_rep/`):**
   - `cast_def_0_1188` ($\text{score}=4.4640$, 439 piksel ter-clip $>3.79$) dan `cast_def_0_25` ($\text{score}=4.4214$, 56 piksel $>3.79$) menampilkan *hotspot* merah pekat terkonsentrasi tepat pada sirip cor berlebih (*flash/burr*) dan gompal bilah.
2. **True Negatives (4 panel representatif, `TN_rep/`):**
   - Seluruh permukaan komponen dan latar belakang berada pada rentang biru-cyan rendah ($1.17$–$2.23$), tidak ada titik merah palsu.
3. **Seluruh 10 Historical False Positives (`FP_all/`):**
   - Skor berada tepat tipis di atas ambang batas ($2.3710$ hingga $2.5203$). Dengan skala warna bersama, terlihat jelas bahwa peta anomali mereka tetap didominasi warna biru-dingin dengan hanya satu-dua bercak hijau-kuning tipis di area tepi atau refleksi permukaan — tidak menyerupai cacat besar.
   - Teramati pula secara visual bahwa beberapa sampel FP (mis. `cast_ok_0_1192`) memiliki latar belakang abu-abu jauh lebih terang dibandingkan sampel gelap rata-rata.
4. **Seluruh 6 Historical False Negatives (`FN_all/`):**
   - Skor berada di rentang $2.2538$ hingga $2.36764$ (kasus `cast_def_0_1567` hanya terpaut $0.00007$ di bawah $\tau = 2.36771$). Tidak ada saturasi di atas $3.79$ ($0$ piksel ter-clip).
5. **Sampel Dekat Ambang Batas (4 panel, `Near_Thresh/`):**
   - Memperlihatkan transisi kontinu skor patch di sekitar $\tau = 2.3677$.

---

## 4. Batasan Klaim Lokalisasi

Sesuai protokol integritas riset, **kami tidak mengklaim akurasi lokalisasi defek secara kuantitatif** (seperti Pixel-level AUROC atau IoU) karena koleksi utama Kaggle `casting_512x512` tidak menyediakan *ground-truth pixel defect masks* yang terverifikasi. Peta panas di atas digunakan semata-mata sebagai instrumen diagnostik kualitatif untuk memeriksa pola respons fitur PatchCore.
