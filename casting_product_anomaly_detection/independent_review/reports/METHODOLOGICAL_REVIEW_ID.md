# Tinjauan metodologi, desain, dan statistik

## Apa yang dapat diestimasi

Estimand studi ini ialah kinerja kondisional satu pipeline dan satu pembagian citra. EXP003 mengestimasi perubahan pada citra yang sama setelah operasi digital tertentu. Ia bukan sampel 15 lingkungan industri independen. Ada 89 normal dan 781 defek yang diamati berulang, dengan identitas komponen tidak diketahui. Satu normal mengubah FPR 1,1236 percentage point; satu defek mengubah FNR 0,1280 point. Karena itu fluktuasi kecil FNR dan FPR tidak memiliki resolusi yang sama.

Normal-only cocok untuk pertanyaan novelty detection dan membolehkan seluruh defek dialokasikan ke test. Klaim bahwa memakai defek saat training selalu melanggar dasar inspeksi industri terlalu umum; itu pilihan paradigma penelitian ini. Backbone sendiri sudah dilatih dengan label ImageNet. Yang normal-only ialah pembentukan bank target dan kalibrasi, bukan sejarah semua pembelajaran jaringan.

Pemisahan menurut citra dengan seed42 reproduktibel tetapi tidak acak menurut komponen atau batch. Kandidat pHash tidak memberikan identitas fisik; tidak ada alasan menjadikan semua edge sebagai group ground truth. `candidate_graph_summary.csv` memperlihatkan transitive grouping yang hilang dari hitungan pasangan lama. Strong graph maksimal empat citra; broad graph maksimal 19 dan lintas-label. Sensitivitas broad graph sengaja merupakan stress bound yang berpresisi rendah, bukan koreksi benchmark yang lebih benar.

## P95 dan ketidakpastian

P95 linear dari 80 nilai mempunyai indeks zero-based 75,05, yaitu interpolasi X76 dan X77. Empat skor di atas threshold pada validasi bukan jaminan bahwa FPR populasi tepat 5%. Untuk X76, tail probability terdistribusi Beta(5,76), dan untuk X77 Beta(4,77) di bawah sampling IID kontinu. Tail threshold interpolasi terletak di antara keduanya. Ini memberi batas prediktif beta-binomial sekitar 0,0603–0,1165 untuk ≥10 false alarm pada 89 normal baru. Asumsi ini sendiri belum terjamin secara fisik.

Bootstrap reviewer 20.000 resample dari skor validasi tersimpan menghasilkan CI95 threshold [2,32928;2,48583]. Jika endpoint itu **hanya untuk deskripsi** diterapkan pada test yang sama, FPR bervariasi 16,85% sampai 1,12%. Ini bukan pemilihan threshold terbaik; tidak ada parameter eksperimen diganti. Bootstrap tail pada n=80 dibatasi cakupan nilai observasi dan tidak menjamin return level ekstrem. Kebijakan 5% harus dijustifikasi sebagai pilihan toleransi, bukan klaim kelayakan ekonomi industri.

Fisher validasi versus test tersedia sebagai deskripsi pada JSON, tetapi tidak dipakai sebagai uji konfirmasi: jumlah rejection validasi dibentuk oleh kalibrasi yang sama sehingga bukan sampel Bernoulli independen pada threshold eksternal. P-binomial 0,0135 di bawah “FPR tepat 5% diketahui” juga tidak membuktikan domain shift; perhitungan order statistic lebih sesuai dengan proses kalibrasi aktual.

## Metrik, prevalensi, dan cakupan uji

`recomputed_condition_metrics.csv`, `metric_comparison.csv`, dan `all_metric_differences_review.csv` merekomputasi confusion matrix, AUROC, AP, accuracy, balanced accuracy, precision, recall, specificity, F1, FPR/FNR, flip, dan seluruh delta pada tabel kondisi. `metric_and_integrity_checks.json` memeriksa label, ID dan kelengkapan. Angka desimal versus persen dibedakan; delta FPR dalam pp ialah 100×selisih fraksi, bukan relative percentage increase. FP 10→39 adalah +32,58 pp atau 3,9 kali, bukan kenaikan 32,58% relatif.

Imbalance tidak secara mekanis menaikkan AUROC, karena AUROC membandingkan pasangan antar kelas. Namun komposisi dan kesulitan kelas tetap menentukan estimand, sedangkan jumlah normal kecil memengaruhi varians. AP, precision, F1, dan accuracy sangat dipengaruhi proporsi defek. Precision hypotetis dihitung dengan pi×TPR/[pi×TPR+(1−pi)×FPR]. Tabel prevalensi tidak mengukur pabrik dan mengasumsikan class-conditional rates dapat ditranspor.

Bootstrap berpasangan lama menyamakan indeks reference–shift; resampling normal/defek terpisah tepat untuk mempertahankan jumlah kelas. Reviewer mengulangi 3.000 resample untuk empat kondisi utama dengan seed baru; hasil CI besar konsisten. Tidak semua 84 CI lama diulang karena tidak perlu untuk menyimpulkan correctness indexing dan pola efek. Semua observed estimates dibandingkan dengan bootstrap means yang disimpan. Pointwise CI dan Holm-adjusted p dapat memberi keputusan berbeda tanpa kontradiksi karena keluarga inferensinya berbeda.

Wilcoxon menguji distribusi selisih bertanda, bukan penyebab drift; interpretasi median location memerlukan kondisi simetri. Default membuang zero differences dan pemilihan metode p bergantung ties/n. Pembulatan enam desimal dapat mengubah ties. McNemar exact memakai discordant counts yang benar, terpisah menurut kelas. Uji Holm lama menggunakan empat keluarga 14; laporan harus menyebut batas keluarga dan status eksploratori. Banyak CI bootstrap bukan confidence band simultan.

EXP002 mempunyai dua keluarga masing-masing 18 Welch/MWU comparisons. Korelasi Pearson/Spearman memiliki raw p dan CI pointwise tanpa koreksi multiple testing. Reviewer menambah Holm pada keluarga pemeriksaan sendiri, bukan mengklaim mengganti seluruh keluarga historis. Asosiasi brightness normal yang dekat p=0,05 tidak kokoh; asosiasi kontras dan subset intensitas tinggi lebih konsisten. Sign rank-biserial `1−2U/(n0*n1)` berlawanan dengan normal-minus-defect Cohen d sesuai konvensi U pertama; itu persoalan arah pelaporan, bukan bug jika konvensi ditulis.

## Penjelasan alternatif yang ditimbang

| Penjelasan | Bukti mendukung | Bukti yang membatasi/menentang | Dapat dipisahkan sekarang? |
|---|---|---|---|
| Baseline hanya tampak baik karena kandidat train–test | 15 normal kandidat kuat semuanya TN | Eksklusi tetap AUROC 0,997093; broad exclusion 0,995174 | Tidak untuk semua dependensi, tetapi dominasi total oleh 15 ini tidak didukung |
| Acquisition batch menjelaskan photometric difference | Metadata batch tidak ada; mean kelas berbeda | Lubang/tekstur/ukuran juga dapat mengubah intensitas | Tidak |
| Model memakai brightness shortcut | Darkness AUROC 0,81925 dan output sensitif digital | Empat diagnostik jauh di bawah ranking model; brightness pooled/within berbeda | Tidak; reliance pada rata-rata semata tidak memadai |
| Clipping menyebabkan semua failure | Kondisi terang berat clipping tinggi dan ranking buruk | Darkening tanpa clipping menaikkan FPR; transformasi sekaligus mengubah kontras | Tidak; universal clipping explanation ditolak |
| Semua kegagalan hanya threshold | Contrast1,30 semua positif sementara AUROC0,868 | Brightness1,40 AUROC0,425 juga kehilangan arah ranking | Ditolak sebagai penjelasan tunggal |
| Gamma intrinsik aman | Empat gamma yang diuji mempertahankan AUROC tinggi | Severity tidak matched, preprocessing/dataset tunggal | Tidak |
| Implementasi lokal menentukan hasil | Feature construction berbeda material; max aggregator | Tidak ada uji pembanding official pipeline | Masuk akal, belum diketahui besarnya |
| Defect representation stabil | FNR tetap ≤0,90% dan 772 citra selalu positif | Median max absolute score drift defek0,4903; semua-positif pada tiga kondisi | Stabilitas keputusan terbukti; invariansi representasi tidak |
| Foreground mengontrol latar | Threshold ditentukan hanya dari train | 99,57% corner pixels terpilih, cavity objek dibuang | Klaim kontrol latar tidak didukung |

## Rancangan kontrol yang diusulkan, tidak dieksekusi

Untuk mekanisme clipping, perlukan pembandingan yang membatasi mean/contrast/tingkat kerusakan dan membedakan pre-quantization clipping, quantized saturation, serta kehilangan tekstur di ROI objek. Kontrol tidak boleh sekadar membandingkan gamma dengan brightness karena keduanya mengubah banyak statistik bersamaan. Untuk generalisasi komponen, perlukan identitas capture atau grouping yang tervalidasi; dataset turunan yang overlap tidak menyelesaikannya. Untuk robustness metode, perlukan implementasi/konfigurasi pembanding yang ditetapkan sebelum hasil, bukan mengganti detector diam-diam.

Semua ini adalah usulan bila pembimbing menganggapnya diperlukan. Studi S1 yang semata mendeskripsikan perilaku benchmark dapat selesai dengan pembatasan klaim dan koreksi dokumentasi, tanpa mengklaim telah menyelesaikan persoalan kausal yang lebih besar.
