# Wawasan tambahan dari analisis sekunder

Semua analisis menggunakan skor/map historis. “Baru” berarti tambahan terhadap pembahasan proyek yang diperiksa, bukan klaim pertama di dunia. Seluruh wawasan berikut **deskriptif**, bersyarat pada sampel dan model. Tidak ada efek kausal internal detector yang diidentifikasi.

## I1. Ketergantungan kandidat lebih memengaruhi false alarm daripada headline AUROC

Observasi: 15 test normal yang terhubung train melalui 63 edge kandidat kuat semuanya TN baseline. Tanpa citra tersebut, FPR menjadi 10/74=13,51%, AUROC 0,997093 dibanding 0,997338. Prosedur: union-find pada edge kuat, tentukan komponen bersentuhan dengan train, lalu hitung metrik dari prediksi test tersisa. Bukti: `tables/candidate_graph_membership.csv`, `candidate_graph_summary.csv`, `leakage_sensitivity_existing_predictions.csv`.

Makna: robustnya AUROC terhadap eksklusi ini tidak berarti klaim normal acceptance bebas ketergantungan. Alternatif: citra-citra tersebut mungkin komponen berbeda yang kebetulan mudah, dan pemilihan berdasarkan kemiripan memang menyeleksi normal prototipikal. Confidence tinggi untuk aritmetika, rendah untuk identitas fisik/kausalitas. Relevansi S1: pisahkan kekuatan diskriminasi dari ketidakpastian error pada produk baik. Batas: test sudah dilihat; eksklusi bukan validasi baru atau split pengganti.

## I2. Ada normal yang berulang rentan, tetapi kegagalan tidak terbatas pada sepuluh FP awal

Observasi: setelah mengecualikan reference dan tiga kondisi semua-positif, 83/89 normal ditolak setidaknya sekali di 11 kondisi. Baseline FP ditolak rata-rata 8,50 kali, baseline TN 1,861 kali; Spearman baseline score–jumlah rejection +0,7713. Prosedur: pivot ID×condition, binarisasi pada tau tetap, hitung per-ID. Bukti: `evidence/new_insight_statistics.json`, `tables/individual_vulnerability.csv`, `figures/normal_rejection_matrix.png`.

Makna: ada komponen margin awal pada repeated alarms, tetapi narasi “beberapa foto buruk saja” tidak cukup. Alternatif: pemilihan sebelas kondisi masih memuat contrast1,15 dengan 72 FP; banyak kondisi berkorelasi dan bukan trial IID. Confidence tinggi secara deskriptif. Batas: hitungan bergantung pada grid parameter, bukan probabilitas gagal pabrik. Relevansi S1: tunjukkan trajektori citra serta denominator kelas, bukan rata-rata saja.

## I3. Kedekatan ambang memprediksi flip, tetapi tidak sama dengan sensitivitas skor

Observasi: korelasi baseline score dengan delta normal brightness1,40 sekitar −0,0130, walaupun score dengan frekuensi penolakan +0,7713. Pada brightness0,60 korelasi baseline–delta −0,3413; pada contrast1,15 −0,2791. Prosedur: korelasi Spearman per kelas atas delta per-ID; koreksi Holm eksploratori atas keluarga yang diuji. Bukti: `tables/sensitivity_associations.csv`.

Makna: citra dengan margin kecil mudah flip tanpa harus memiliki delta terbesar; severe drift juga terjadi pada citra yang semula nyaman di bawah ambang. Alternatif: korelasi baseline dengan selisih mempunyai mathematical coupling dan regression-to-mean; jangan menafsirkannya sebagai mekanisme perlindungan. Confidence tinggi pada angka, sedang pada ringkasan konseptual. Batas: inferensi p dibatasi candidate dependence dan seleksi eksploratori. Relevansi: gunakan istilah decision vulnerability dan score sensitivity secara berbeda.

## I4. FNR rendah dapat menyembunyikan kegagalan menyeluruh

Observasi: brightness1,25, brightness1,40, dan contrast1,30 semuanya memprediksi 870/870 sebagai defek: FNR0, FPR1, balanced accuracy0,5, accuracy0,897701 dan F1 0,946093. Contrast1,30 masih AUROC0,867988, sedangkan brightness1,40 AUROC0,425355. Prosedur: hitung confusion matrix dan pasangan ranking dari skor. Bukti: `tables/recomputed_condition_metrics.csv`.

Makna: high recall tidak membuktikan robustness; collapse keputusan dan collapse ranking adalah dua sumbu berbeda. Alternatif: penolakan semua mungkin berguna sebagai mode fail-safe dalam proses dengan inspeksi manual, tetapi biaya dan kebijakan fail-safe tidak diukur di sini. Confidence sangat tinggi. Batas: ini konsekuensi definisi metrik dan komposisi test, bukan temuan algoritmik baru. Relevansi: pertanyaan sidang yang kuat dan alasan melaporkan specificity/balanced accuracy.

## I5. Defek yang tetap positif belum tentu memiliki skor atau peta stabil

Observasi: 772/781 defek tetap positif pada seluruh kondisi, tetapi median maksimum perubahan absolut skor per defek sekitar0,490316. Pada map defek `cast_def_0_5001`, brightness0,60 mengubah raw maksimum3,125479→3,241645 dan lokasi(27,18)→(18,26). Prosedur: hitung range perubahan skor per-ID pada 15 kondisi, lalu bandingkan raw grid tersimpan. Bukti: `individual_vulnerability.csv`, `stored_map_diagnostics.csv`, delapan NPZ historis.

Makna: operational recall, invariansi skor, dan kestabilan spasial berbeda. Alternatif: dua patch abnormal sama-sama sah dapat bergantian menjadi maksimum, dan sedikit beda max tidak membuktikan lokasi yang baru salah. Confidence tinggi pada contoh, rendah untuk prevalensi perubahan peta seluruh populasi. Batas: delapan panel dipilih campuran random dan extreme/flip; bukan sampel localization ground truth. Relevansi: hindari menyimpulkan feature invariance dari FNR.

## I6. Jejak clipping berkaitan dengan sensitivitas normal, tetapi belum menunjukkan sebab

Observasi: pada brightness1,40 normal, delta score berkorelasi Spearman +0,4853 dengan brightness asli dan +0,5861 dengan clip_high (Holm eksploratori masing-masing sekitar8,76×10⁻⁵ dan1,16×10⁻⁷). Korelasi delta normal brightness0,60 versus contrast1,15 hanya+0,1173. Prosedur: join ID dengan fitur EXP002 dan kolom kualitas EXP003, hitung asosiasi per kelas. Bukti: `sensitivity_associations.csv`, `new_insight_statistics.json`.

Makna: respons tidak cukup dijelaskan satu ranking kerentanan universal; kondisi terang mempunyai asosiasi severity yang bisa diteliti. Alternatif: clipping, brightness, geometri, serta latar saling terkait dan delta dihitung dari fitur maksimum. Confidence sedang untuk pola eksploratori, tidak kausal. Batas: koreksi p tidak mengatasi confounding atau component dependence. Relevansi: hipotesis yang spesifik lebih berguna daripada pernyataan “clipping terbukti”.

## I7. Perbaikan contrast0,85 belum menjadi metode mitigasi tervalidasi

Observasi: FPR10/89→3/89, dengan tujuh FP→TN dan nol TN→FP. Pada kelas defek satu TP→FN diimbangi satu FN→TP sehingga FNR agregat tidak berubah. Exact McNemar normal raw p0,015625, tetapi Holm keluarga14 memberi0,125. Bootstrap pointwise ΔFPR CI reviewer [−0,13483;−0,02247] tidak identik keluarga inferensinya dengan p teradjust. Prosedur: hitung discordant counts dari prediksi berpasangan dan baca keluarga koreksi historis. Bukti: `prediction_transitions_review.csv`, `secondary_checks.json`, `paired_bootstrap_review.csv`.

Makna: hasil menjanjikan secara deskriptif tidak membenarkan memilih parameter “terbaik” pada test. Alternatif: perubahan yang nyata mungkin kurang bertenaga setelah correction karena hanya89 normal; p>0,05 bukan bukti tidak ada efek. Confidence tinggi untuk counts dan status eksploratori. Batas: parameter telah diamati; memakainya untuk menetapkan mitigasi adalah test-driven selection. Relevansi: alasan ilmiah berhenti sebelum EXP004.

## I8. Apa yang disebut foreground sebenarnya memberi bukti tentang subset intensitas

Observasi: train Otsu median116 benar, tetapi mask I≥116 memasukkan99,57% corner pixels pada empat sudut32×32 dan membuang rongga gelap. Prosedur: decode semua citra, terapkan persis mask historis, hitung indikator sudut; inspeksi tiga contoh mask. Bukti: `foreground_corner_diagnostic.csv`, `figures/foreground_mask_review.png`.

Makna: photometric difference pada fg_mean tidak membuktikan efek berada di permukaan objek. Alternatif: sebagian sudut mungkin tersentuh objek pada gambar berukuran besar, sehingga corner statistic bukan pixelwise object ground truth; contoh visual tetap menunjukkan kegagalan isolasi. Confidence tinggi untuk salah penafsiran mask, terbatas untuk berapa persen mask merupakan background. Relevansi: koreksi konseptual besar tanpa perlu menambah eksperimen segmentasi.
