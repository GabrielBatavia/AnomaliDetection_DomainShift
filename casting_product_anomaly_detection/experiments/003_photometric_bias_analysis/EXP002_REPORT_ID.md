# LAPORAN EKSPERIMEN EXP002: INVESTIGASI BIAS FOTOMETRIK DAN HUBUNGANNYA DENGAN SKOR PATCHCORE
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Experiment ID:** `EXP002_PHOTOMETRIC_BIAS_INVESTIGATION`  
**Direktori Artefak:** [experiments/003_photometric_bias_analysis/](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/003_photometric_bias_analysis/)  
**Status Benchmark:** Analisis Diagnostik Eksploratori pada Test Set Historis `EXP001`  

---

## 1. Definisi Fitur & Protokol Ekstraksi

Seluruh statistik fotometrik diekstraksi dari 1.300 citra asli `casting_512x512` dalam rentang intensitas keabuan $I \in [0, 255]$ (menggunakan kanal `L` PIL, mengingat audit `AUDIT002` membuktikan bahwa ketiga kanal RGB pada seluruh 1.300 citra adalah identik). Sebagai pembanding tambahan yang bebas kebocoran uji, ambang segmentasi *foreground* sederhana dikalibrasi murni menggunakan median ambang Otsu pada 350 citra latih normal ($T_{\text{Otsu, train}} = 116.0 / 255$).

---

## 2. Jawaban atas Lima Pertanyaan Riset (RQ1–RQ5)

### RQ1: Apakah citra normal dan defek memiliki perbedaan karakteristik fotometrik global yang sistematis?
**Ya — terdapat perbedaan kecerahan dan kontras global yang sangat jelas.**  
Laporan sebelumnya sempat mencatat angka yang tidak akurat ($148{,}24$ vs $146{,}88$). Perhitungan independen yang terverifikasi pada [class_statistics.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/003_photometric_bias_analysis/class_statistics.csv) dan [statistical_tests.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/003_photometric_bias_analysis/statistical_tests.csv) mengonfirmasi temuan penelaahan independen:

| Fitur Fotometrik (Rentang 0–255) | Normal ($n=519$) Mean $\pm$ SD | Defektif ($n=781$) Mean $\pm$ SD | Selisih ($\Delta$) | Cohen's $d$ | Rank-Biserial $r$ | Welch $p_{\text{Holm}}$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Mean Intensity (Kecerahan)** | $148.953 \pm 9.064$ | $138.557 \pm 8.568$ | $+10.397$ | **$+1.186$** | $-0.602$ | $5.12 \times 10^{-79}$ |
| **RMS Contrast (Intensity SD)** | $62.450 \pm 3.613$ | $59.784 \pm 5.517$ | $+2.666$ | **$+0.550$** | $-0.374$ | $7.51 \times 10^{-24}$ |
| **Bright Pixel Prop ($>200$)** | $0.256 \pm 0.103$ | $0.134 \pm 0.115$ | $+0.122$ | **$+1.106$** | $-0.596$ | $1.66 \times 10^{-75}$ |
| **Dark Pixel Prop ($<50$)** | $0.129 \pm 0.020$ | $0.143 \pm 0.019$ | $-0.014$ | **$-0.712$** | $+0.374$ | $7.96 \times 10^{-32}$ |
| **Foreground Mean ($I \ge 116$)** | $180.526 \pm 9.066$ | $170.280 \pm 11.631$ | $+10.246$ | **$+0.959$** | $-0.584$ | $3.52 \times 10^{-62}$ |

*Catatan Ketidakpastian:* Uji t Welch dan Mann-Whitney U mengasumsikan independensi antar-sampel; karena terdapat 63 kandidat *repeated capture* (`AUDIT002`), nilai-p harus dibaca sebagai indikator deskriptif eksploratori, bukan bukti kausalitas. Namun, besaran efek (*effect size*) Cohen's $d = 1.186$ menunjukkan pergeseran distribusi yang nyata secara praktis, baik pada citra utuh maupun area *foreground* komponen ($d = 0.959$).

---

### RQ2: Sejauh mana statistik fotometrik sederhana dapat membedakan normal dan defek tanpa *deep neural network*?
Tabel hasil pada [diagnostic_baseline_metrics.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/003_photometric_bias_analysis/diagnostic_baseline_metrics.csv) dievaluasi pada test set historis `EXP001` ($89$ normal, $781$ defek):

| Model Diagnostik / Baseline | Image AUROC | AP | Threshold (Val P95) | FPR | FNR | Balanced Acc | TN / FP / FN / TP |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Diagnostic A (`-mean_intensity`, Eksploratori)** | **0.81925** | 0.97318 | $-130.759$ | 0.01124 | 0.86684 | 0.56096 | 88 / 1 / 677 / 104 |
| **Diagnostic B (Brightness Z, Normal-Ref)** | **0.74887** | 0.95822 | $2.099$ | 0.02247 | 0.87452 | 0.55150 | 87 / 2 / 683 / 98 |
| **Diagnostic C (Contrast Z, Normal-Ref)** | **0.72533** | 0.95656 | $1.905$ | 0.13483 | 0.69270 | 0.58623 | 77 / 12 / 541 / 240 |
| **Diagnostic D (Mahalanobis `[Bright, Contr]` Normal-Ref)** | **0.77788** | 0.96567 | $2.476$ | 0.05618 | 0.71447 | 0.61468 | 84 / 5 / 558 / 223 |
| **PatchCore EXP001 Baseline** | **0.99734** | **0.99970** | $2.368$ | 0.11236 | **0.00768** | **0.93998** | 79 / 10 / 6 / 775 |

**Interpretasi Kritis:**
1. Nilai historis **AUROC $\approx 0.8192$** untuk skor kegelapan (`-mean_intensity`) terverifikasi secara persis ($0.81925$). Hal ini mengonfirmasi adanya **sinyal pembaur fotometrik (*photometric confounding signal*)** yang signifikan di dalam dataset Kaggle: citra defek rata-rata memang lebih gelap.
2. Namun, model berbasis statistik fotometrik murni **gagal total secara operasional** (Balanced Accuracy $55\%$–$61\%$, FNR $69\%$–$87\%$), jauh di bawah PatchCore (AUROC $0.99734$, Balanced Accuracy $94.00\%$, FNR $0.77\%$). Artinya, PatchCore menangkap informasi cacat struktural spasial yang jauh melampaui sekadar kecerahan rata-rata.

---

### RQ3 & RQ4: Apakah skor anomali PatchCore berasosiasi dengan statistik fotometrik, baik secara gabungan maupun terpisah per kelas?
Pemisahan korelasi per kelas di [correlation_results.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/003_photometric_bias_analysis/correlation_results.csv) mengungkap fenomena **Paradoks Simpson**:

1. **Korelasi Gabungan (*All Test*, $n=870$):**
   - `mean_intensity` vs `anomaly_score` bernilai **negatif** ($r = -0.1242, p = 0.00024$). Hal ini murni terjadi karena kelas defek kebetulan lebih gelap sekaligus berskor lebih tinggi.
2. **Di Dalam Kelas Normal Saja ($n=89$) — Tanpa Pembauran Kelas:**
   - `std_intensity` (kontras) berkorelasi **positif moderat** dengan skor PatchCore: **$r = +0.4256$** ($p = 3.22 \times 10^{-5}$, 95% CI $[0.236, 0.582]$; Spearman $\rho = +0.3243$).
   - `bright_pixel_prop_gt200`: **$r = +0.4216$** ($\rho = +0.4278, p = 2.9 \times 10^{-5}$).
   - `fg_mean_intensity`: **$r = +0.4121$** ($\rho = +0.4000, p = 0.00010$).
   - `mean_intensity`: $r = +0.2063$ ($p = 0.0524$; Spearman $\rho = +0.2106, p = 0.0476$).
3. **Di Dalam Kelas Defektif Saja ($n=781$):**
   - Tanda korelasi `mean_intensity` berbalik menjadi **positif**: $r = +0.1079$ ($p = 0.0025$).
   - `std_intensity` berkorelasi **positif konsisten**: **$r = +0.4139$** ($p = 1.12 \times 10^{-33}$, 95% CI $[0.356, 0.477]$).
   - `fg_mean_intensity`: **$r = +0.3932$** ($p = 2.78 \times 10^{-30}$).

**Perbandingan Kelompok Outcome ([outcome_group_photometrics.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/experiments/003_photometric_bias_analysis/outcome_group_photometrics.csv)):**
- **FP ($n=10$) vs TN ($n=79$):** Kelompok FP memiliki kontras lebih tinggi (`std = 65.86` vs `62.64`), kecerahan *foreground* lebih tinggi (`186.84` vs `180.66`), dan proporsi piksel terang $>200$ lebih tinggi (`0.338` vs `0.257`).
- **FN ($n=6$) vs TP ($n=775$):** Ukuran sampel FN sangat kecil ($n=6$) sehingga tidak mendukung kesimpulan statistik; secara deskriptif, ke-6 sampel FN memiliki kecerahan sedikit lebih tinggi (`mean = 147.81` vs `138.48`) dan rentang kontras sangat sempit (`std = 59.09 ± 0.75`).

---

### RQ5: Apakah asosiasi ini menunjukkan faktor pembaur yang menuntut uji intervensi terkontrol (EXP003)?
**Ya — secara metodologis sangat diperlukan.** Asosiasi korelasional di atas membuktikan dua hal yang memicu pertanyaan kritis:
1. Terdapat pembauran fotometrik antar-kelas pada data observasional (`normal` lebih terang daripada `defective`).
2. Di dalam masing-masing kelas, peningkatan kontras dan intensitas *foreground* berasosiasi positif ($r \approx 0.40$–$0.43$) dengan kenaikan skor anomali PatchCore.

Namun, **korelasi observasional tidak dapat membuktikan ketergantungan kausal (*shortcut learning* atau sensitivitas pencahayaan)** karena citra yang lebih terang/kontras pada data asli bisa jadi juga memiliki tekstur permukaan atau karakteristik fisik yang berbeda. Eksperimen intervensi terkontrol pada **EXP003** wajib dilakukan dengan mengubah intensitas citra yang **sama persis** secara sintetis untuk menguji apakah perubahan pencahayaan benar-benar menggeser skor dan keputusan PatchCore.

---

## 3. Pemisahan Ketat Fakta, Hipotesis, & Penjelasan Alternatif

| Kategori Epistemik | Pernyataan Terkait EXP002 |
| :--- | :--- |
| **Observasi Terverifikasi** | Citra normal rata-rata lebih terang $+10.40$ poin dan memiliki kontras SD lebih tinggi $+2.67$ poin dibanding citra defektif; skor eksploratori `-mean_intensity` mencapai AUROC $0.81925$ namun FNR $86.68\%$. |
| **Asosiasi Statistik** | Di dalam kelas normal ($n=89$) maupun defektif ($n=781$) secara terpisah, `std_intensity`, `fg_mean_intensity`, dan `bright_pixel_prop_gt200` berkorelasi positif signifikan ($r \approx 0.39$–$0.43$) dengan skor PatchCore. |
| **Penjelasan Alternatif** | Perbedaan kecerahan antar-kelas pada dataset Kaggle dapat berasal dari perbedaan sesi akuisisi pabrik (*acquisition batch/day*), pengaturan lampu saat pengumpulan sampel cacat vs normal, refleksi permukaan kasar akibat cacat, atau perbedaan komposisi logam — bukan semata-mata efek dari cacat itu sendiri. |
| **Hipotesis yang Belum Terbukti** | Klaim bahwa PatchCore bergantung pada kecerahan sebagai *shortcut*, atau bahwa perubahan pencahayaan pasti merusak sensitivitas/spesifisitas operasional PatchCore. |
| **Pertanyaan untuk EXP003** | Jika objek fisik dipertahankan konstan dan hanya intensitas/kontras/gamma citra yang dimodifikasi secara terkontrol, apakah skor PatchCore bergeser, seberapa besar inflasi FPR/FNR pada $\tau$ tetap, dan apakah AUROC ikut turun? |
