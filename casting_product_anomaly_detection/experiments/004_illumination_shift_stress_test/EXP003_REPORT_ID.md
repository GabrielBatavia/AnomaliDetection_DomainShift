# LAPORAN EKSPERIMEN EXP003: UJI STRES PERGESERAN PENCAHAYAAN TERKONTROL
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Experiment ID:** `EXP003_CONTROLLED_ILLUMINATION_SHIFT_STRESS_TEST`  
**Direktori Artefak:** [experiments/004_illumination_shift_stress_test/](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/)  
**Status Benchmark:** Uji Stres Kovariat Sintetis Berpasangan pada Test Set Historis `EXP001` ($n=870$)  

---

## 1. Protokol Eksperimen yang Dibekukan (*Frozen Protocol*)

Sesuai ketentuan ilmiah, seluruh komponen referensi dibekukan sebelum evaluasi citra tergeser:
- **Model & Checkpoint:** Checkpoint `EXP001` terverifikasi (`WideResNet50-2`, `layer2+layer3`, `256x256`, Coreset $K=5.000$ / rasio efektif $1{,}395\%$, jarak 1-NN $L_2$), dengan `memory_bank_sha256` terkonfirmasi identik via `AUDIT002` Reproduksi A & B ([checkpoint_provenance.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/checkpoint_provenance.json)).
- **Ambang Batas Keputusan Tetap:** $\tau = 2.367706$ (persentil ke-95 dari 80 citra validasi normal asli; tanpa kalibrasi ulang per kondisi).
- **Skala Peta Panas Bersama:** `vmin = 1.17`, `vmax = 3.79` (dibekukan dari peta validasi normal).
- **Keterbatasan Domain:** Dataset Kaggle tidak memiliki label domain pencahayaan nyata antar-pabrik. Seluruh 15 kondisi merupakan **simulasi pergeseran pencahayaan sintetis** (*controlled photometric perturbations*) pada citra $512\times 512$ di memori sebelum preprocessing standar.
- **Uji Pendahuluan (*Smoke Test*):** Lolos pada 10 citra validasi normal dengan ekuivalensi identitas (`max_diff = 0.000116` vs `EXP001` dan `0.0` pada `reference_1.00` di batch=32).

---

## 2. Perbandingan Kinerja Lintas Kondisi ([condition_metrics.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/condition_metrics.csv))

| Keluarga | Parameter | Image AUROC | $\Delta$AUROC | FPR (%) | $\Delta$FPR (pp) | FNR (%) | $\Delta$FNR (pp) | Balanced Acc (%) | Flip Rate (%) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Reference** | **1.00** | **0.99734** | $0.00000$ | **11.24%** | $0.00$ | **0.77%** | $0.00$ | **94.00%** | $0.00\%$ |
| **Brightness** | 0.60 | 0.99623 | $-0.00111$ | **43.82%** | **$+32.58$** | 0.26% | $-0.51$ | **77.96%** | 3.79% |
| **Brightness** | 0.75 | 0.99737 | $+0.00003$ | **19.10%** | **$+7.87$** | 0.51% | $-0.26$ | **90.19%** | 1.26% |
| **Brightness** | 0.90 | 0.99735 | $+0.00001$ | 8.99% | $-2.25$ | 0.64% | $-0.13$ | 95.19% | 0.58% |
| **Brightness** | 1.10 | **0.87357** | **$-0.12377$** | **49.44%** | **$+38.20$** | 0.64% | $-0.13$ | **74.96%** | 4.02% |
| **Brightness** | 1.25 | **0.49320** | **$-0.50414$** | **100.00%** | **$+88.76$** | 0.00% | $-0.77$ | **50.00%** | 9.77% |
| **Brightness** | 1.40 | **0.42535** | **$-0.57198$** | **100.00%** | **$+88.76$** | 0.00% | $-0.77$ | **50.00%** | 9.77% |
| **Gamma** ($\gamma<1$ terang) | 0.70 | 0.99551 | $-0.00183$ | 8.99% | $-2.25$ | 0.90% | $+0.13$ | 95.06% | 1.03% |
| **Gamma** | 0.85 | 0.99705 | $-0.00029$ | 6.74% | $-4.49$ | 0.77% | $0.00$ | 96.25% | 0.46% |
| **Gamma** | 1.15 | 0.99741 | $+0.00007$ | 11.24% | $0.00$ | 0.64% | $-0.13$ | 94.06% | 0.58% |
| **Gamma** ($\gamma>1$ gelap) | 1.40 | 0.99669 | $-0.00065$ | **17.98%** | **$+6.74$** | 0.38% | $-0.38$ | **90.82%** | 1.03% |
| **Contrast** | 0.70 | 0.99832 | $+0.00098$ | 10.11% | $-1.12$ | 0.51% | $-0.26$ | 94.69% | 1.26% |
| **Contrast** | 0.85 | **0.99842** | $+0.00108$ | **3.37%** | **$-7.87$** | 0.77% | $0.00$ | **97.93%** | 1.03% |
| **Contrast** | 1.15 | **0.95098** | **$-0.04635$** | **80.90%** | **$+69.66$** | 0.13% | $-0.64$ | **59.49%** | 7.70% |
| **Contrast** | 1.30 | **0.86799** | **$-0.12935$** | **100.00%** | **$+88.76$** | 0.00% | $-0.77$ | **50.00%** | 9.77% |

---

## 3. Analisis Perubahan Skor Berpasangan & Transisi Keputusan

Berdasarkan [paired_score_changes.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/paired_score_changes.csv), [prediction_transitions.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/prediction_transitions.csv), [statistical_results.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/statistical_results.csv), dan [confidence_intervals.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/004_illumination_shift_stress_test/confidence_intervals.csv):

1. **Divergensi Tajam antara AUROC dan Ambang Batas Tetap pada Peredupan (*Darkening*, Outcome A):**
   - Pada `brightness_0.60`, AUROC hampir tidak berubah ($0.99623$, 95% CI $\Delta\text{AUROC} = [-0.00334, +0.00102]$), tanpa piksel jenuh (*clipping* $= 0.0$).
   - Namun secara berpasangan, skor citra **normal** naik sistematis sebesar $\Delta = +0.11449$ (95% CI $[+0.1040, +0.1245]$, Wilcoxon $p_{\text{Holm}} = 3.57 \times 10^{-15}$), sementara skor **defektif** praktis stagnan ($\Delta = -0.00766$). Akibatnya, **29 citra normal TN berubah menjadi FP** (McNemar $p_{\text{Holm}} = 3.35 \times 10^{-8}$), melambungkan FPR dari $11.24\%$ ke **$43.82\%$**.
   - Fenomena serupa muncul pada `brightness_0.75` (FPR $19.10\%$, 8 TN$\to$FP baru) dan `gamma_1.40` (FPR $17.98\%$, 6 TN$\to$FP baru).

2. **Keruntuhan Asimetris pada Pencerahan Multiplikatif & Kontras Tinggi (*Highlight/Shadow Clipping*, Outcome A + B):**
   - Pada `brightness_1.10`, hanya **$4.10\%$** piksel normal yang ter-clip di batas atas (`1.0`), namun sudah cukup menjatuhkan AUROC sebesar $-0.12377$ ($0.99734 \to 0.87357$, 95% CI $[-0.1821, -0.0762]$) dan mendorong **34 TN$\to$FP baru** (FPR $49.44\%$).
   - Pada `brightness_1.25` dan `brightness_1.40`, proporsi piksel normal yang ter-clip di `1.0` melonjak menjadi **$23.42\%$** dan **$38.16\%$** (dibanding $11.56\%$ dan $24.00\%$ pada defektif). Karena skor normal naik jauh lebih ekstrem ($\Delta = +1.202$ dan $+1.510$) daripada defektif ($\Delta = +0.301$ dan $+0.539$), distribusi skor normal **melampaui** skor defektif sehingga AUROC runtuh di bawah acak ($0.49320$ dan $0.42535$) dengan **FPR $100\%$** (seluruh 89 citra normal ditolak).
   - Pada `contrast_1.15` dan `contrast_1.30`, *clipping* pada piksel gelap ($4.82\%$ dan $11.55\%$) dan tepi terang mendorong 62 dan 79 TN$\to$FP baru (FPR $80.90\%$ dan $100.00\%$; AUROC turun ke $0.95098$ dan $0.86799$).

3. **Mengapa `gamma_0.70` (Mencerahkan Tanpa *Clipping*) Tetap Tangguh?**
   - Berbeda dengan `brightness_1.10`–`1.40`, `gamma_0.70` menaikkan kecerahan rata-rata dari $0.548$ ke $0.638$ (lebih tinggi dari `brightness_1.10` $0.602$) **dengan nol *highlight clipping* tambahan** (`clipped_high = 0.0`) sekaligus sedikit menurunkan kontras global ($0.236 \to 0.221$). Hasilnya, AUROC bertahan di **$0.99551$** dan FPR justru turun tipis ke **$8.99\%$**.
   - Penurunan kontras ringan (`contrast_0.85`) bahkan menurunkan FPR menjadi **$3.37\%$** (7 FP berubah kembali menjadi TN, Balanced Accuracy naik ke $97.93\%$). Hal ini konsisten secara arah dengan temuan `EXP002` bahwa kontras tinggi berasosiasi positif dengan skor anomali PatchCore.

4. **Ketahanan Sensitivitas Defek (FNR):**
   - Tidak ada satu pun kondisi yang menyebabkan kegagalan massal lolosnya produk cacat (*missed defects*). FNR tertinggi hanya $0.90\%$ (`gamma_0.70`, +2 TP$\to$FN). Masalah operasional sepenuhnya bersifat **inflasi alarm palsu satu arah (*one-sided FPR explosion*)**.

---

## 4. Evaluasi Hipotesis Eksperimen (H1–H5)

| Hipotesis | Status Empiris | Bukti Terverifikasi |
| :--- | :---: | :--- |
| **H1:** Transformasi intensitas mengubah skor anomali PatchCore | **DIDUKUNG** | Pergeseran skor berpasangan signifikan secara statistik ($p_{\text{Holm}} < 10^{-8}$) pada hampir semua kondisi non-identitas. |
| **H2:** FPR pada threshold tetap meningkat pada beberapa transformasi | **DIDUKUNG KUAT** | FPR melonjak dari $11.24\%$ ke $43.82\%$ (`b=0.60`), $49.44\%$ (`b=1.10`), $80.90\%$ (`c=1.15`), hingga $100\%$ (`b>=1.25`, `c=1.30`). |
| **H3:** Beberapa transformasi menurunkan sensitivitas deteksi defek | **TIDAK DIDUKUNG** | FNR tetap $\le 0.90\%$ di seluruh 15 kondisi; jumlah TP$\to$FN maksimal hanya 2 dari 781 citra (`gamma_0.70`). |
| **H4:** Ranking AUROC tetap stabil walau kinerja threshold tetap merosot | **DIDUKUNG SEBAGIAN (TERGANTUNG REZIM)** | Berlaku jelas pada peredupan tanpa *clipping* (`brightness_0.60`: AUROC $0.99623$ vs FPR $43.82\%$), namun **gagal** saat *clipping* memicu keruntuhan AUROC pada `brightness >= 1.10` dan `contrast >= 1.15`. |
| **H5:** Arah & besaran efek berbeda antara kelas normal dan defek | **DIDUKUNG KUAT** | Pada `brightness_0.60`, normal naik $+0.114$ sedangkan defek $-0.008$; pada `brightness_1.40`, normal naik $+1.510$ vs defek $+0.539$. |
