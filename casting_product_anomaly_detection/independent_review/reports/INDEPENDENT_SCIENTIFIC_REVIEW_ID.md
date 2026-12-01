# Tinjauan ilmiah independen penelitian deteksi anomali produk cor

Sesi dimulai 30 November dan diselesaikan 1 Desember 2026 (Asia/Taipei). Ruang lingkup: EXP001, AUDIT002, EXP002, dan EXP003. Nama direktori `004_illumination_shift_stress_test` merujuk kepada **EXP003**, bukan izin menjalankan EXP004.

## 1. Ringkasan eksekutif

**Angka utama penelitian dapat dipercaya sebagai hasil pada benchmark historis ini; beberapa penjelasan ilmiahnya belum dapat dipercaya pada tingkat kepastian yang dinyatakan.** Perhitungan independen dari prediksi EXP001 menghasilkan AUROC 0,997338474, AP 0,999701134, TN=79, FP=10, FN=6, dan TP=775. EXP003 benar-benar memuat 870 ID citra × 15 kondisi unik, tanpa pasangan ID–kondisi ganda atau hilang. Perubahan besar pada FPR dan AUROC bukan kesalahan menghitung persentase.

Namun, penelitian belum membuktikan bahwa penyebabnya adalah dua mekanisme yang berbeda, bahwa clipping merupakan penyebab utama keruntuhan, bahwa perbedaan fotometrik berasal dari akuisisi, atau bahwa fitur yang digunakan model benar-benar merupakan cacat fisik. Masker yang disebut *foreground* ternyata memilih hampir semua piksel sudut latar dan membuang bagian gelap objek. Perbedaan implementasi terhadap PatchCore resmi juga lebih luas daripada penghilangan density reweighting.

Temuan tambahan yang penting adalah bahwa kandidat kemiripan train–test terutama mengubah estimasi false alarm: membuang secara deskriptif 15 citra uji yang terhubung ke kandidat kuat mengubah AUROC hanya menjadi 0,997093, tetapi FPR naik menjadi 13,51%. Sebaliknya, rendahnya FNR pada kondisi ekstrem tidak menunjukkan kemampuan inspeksi yang tetap berguna: tiga kondisi menolak **semua 870 citra**, menghasilkan balanced accuracy 50% walaupun F1 masih 94,61%.

Saya menyetujui arah penelitian sebagai **studi diagnostik eksploratori tentang pemeringkatan, distribusi skor, dan transfer ambang pada satu detektor berbasis memori fitur di bawah perturbasi fotometrik digital**. Materi layak dibawa ke pembimbing sekarang dengan koreksi klaim. Proposal layak bersyarat. Kesimpulan akhir skripsi belum layak dalam bentuk dokumentasi saat ini. Tidak ada alasan yang telah terbukti untuk langsung mengganti dataset atau membangun arsitektur baru.

## 2. Independensi reviewer dan batas kerja

Penilaian ini tidak mengadopsi kesimpulan AUDIT002 sebagai kebenaran awal. Sumber diperiksa pada tingkat kode, CSV, citra asli, checkpoint, peta tersimpan, dan literatur primer. Seluruh keluaran reviewer berada dalam `independent_review`. Tidak ada pelatihan, pencarian hiperparameter, perubahan split, koreksi artefak lama, CLAHE, atau EXP004.

Seluruh 1.300 citra sumber didekode dan dihitung hash-nya secara independen; inspeksi visual dilakukan pada sampel dan panel terpilih, bukan pemeriksaan metalurgi semua komponen. Hasil inferensi checkpoint diperiksa terbatas pada enam citra. Reviewer **tidak** mengulangi konstruksi bank 350 citra; kesetaraan dua bank yang sudah tersimpan diuji langsung. Ketidakpastian ini membatasi kata “reproduksi independen penuh”. Proses dan batas masing-masing pemeriksaan tercatat dalam `REVIEW_EXECUTION_LOG.md` dan manifes bukti.

## 3. Rekonstruksi alur penelitian

```mermaid
flowchart TD
 A[Kaggle versi 2 melalui kagglehub] --> B[Ekstraksi lokal dua koleksi]
 B --> C[Manifest 8648 citra dan pemeriksaan hash]
 C --> D[Hanya casting_512x512: 519 normal dan 781 defek]
 D --> E[Shuffle normal seed 42: train 350, validation 80, test 89]
 D --> F[Seluruh 781 defek masuk test]
 E --> G[PIL RGB, resize bilinear 256, tensor, normalisasi ImageNet]
 G --> H[WRN50-2 V1 beku: layer2 dan layer3]
 H --> I[Upsample layer3, concatenate, AvgPool2d 3x3]
 I --> J[358400 patch 1536 dimensi]
 J --> K[Proyeksi Gaussian 128, greedy farthest first, bank 5000]
 K --> L[Exact 1-NN L2, maksimum 1024 skor patch]
 E --> M[P95 skor 80 normal validasi]
 L --> N[EXP001: 870 prediksi dan visualisasi]
 M --> N
 N --> O[AUDIT002: hash, kandidat kemiripan, reproduksi A dan B]
 N --> Q[EXP002: statistik citra dan diagnostik fotometrik]
 Q --> S[Interpretasi perbedaan kelas dan sensitivitas]
 O --> T[EXP003: bank dan threshold tetap]
 S --> T
 F --> T
 T --> U[14 perturbasi digital dan satu referensi pada 870 citra]
 U --> V[AUROC, FPR, FNR, transisi, bootstrap berpasangan]
 V --> W[Interpretasi historis: dua rezim dan clipping]
 W --> X[Review ini: pisahkan deskripsi terukur dari mekanisme belum teridentifikasi]
```

Pemilihan satu objek dan normal-only dijustifikasi oleh tujuan S1 dan inspeksi novelty. Pembagian 350/80/89 adalah keputusan praktis untuk menyediakan validasi, bukan hasil analisis daya statistik. WRN50-2 dan lapisan menengah mempunyai dasar literatur. Input 256, bank 5.000, dan proyeksi 128 merupakan pilihan implementasi/komputasi; tidak ada bukti bahwa konfigurasi itu optimal. P95 memberi sasaran false alarm nominal yang mudah dipahami tetapi tidak disertai kebutuhan biaya inspeksi. Dokumen keputusan menyebutkannya sebelum tahap uji dalam urutan prosedur, namun tidak tersedia protokol pra-registrasi yang membuktikan seluruh pilihan ditetapkan sebelum hasil dilihat.

EXP002 dan pertanyaan lanjutan jelas muncul setelah inspeksi hasil test EXP001. EXP003 membekukan checkpoint dan threshold sebelum kondisi tergeser, tetapi pembekuan itu tidak mengembalikan status test sebagai konfirmasi yang belum pernah dilihat. Lihat `tables/decision_origins.csv` untuk klasifikasi keputusan.

## 4. Pertanyaan penelitian yang sesungguhnya

Pertanyaan yang sudah dijawab ialah: **bagaimana skor, urutan normal–defek, dan keputusan pada ambang normal validasi berubah ketika piksel JPEG dari citra yang sama ditransformasikan secara global?** Ini bermakna karena AUROC yang baik tidak menjamin alarm palsu stabil. Dataset satu kategori cukup untuk pertanyaan terbatas tersebut dan sesuai kemampuan komputasi S1.

Pertanyaan tentang generalisasi domain pencahayaan pabrik, penyebab bias akuisisi, atau efektivitas mitigasi belum dijawab. Judul yang lebih sesuai dengan bukti yang sudah ada ialah *Analisis Stabilitas Skor dan Ambang Deteksi Anomali Berbasis Simplified PatchCore terhadap Perturbasi Fotometrik Sintetis pada Citra Impeller Cor*. Ini penyempitan klaim, bukan pergantian topik.

Penelitian tidak harus menambah metode. Justru melanjutkan pengembangan sebelum membatasi pertanyaan berisiko membuat studi terlalu luas: audit dataset, implementasi, causal explanation, kalibrasi, dan mitigasi menjadi lima target sekaligus.

## 5. Tinjauan implementasi teknis

Pipeline aktual konsisten secara internal: backbone WRN50-2 `IMAGENET1K_V1` dibekukan, input RGB 256, hook layer2/layer3, grid 32×32, deskriptor 1.536, dan 1-NN Euclidean diikuti maksimum patch. Pemeriksaan enam input menghasilkan bentuk `[6,1024,1536]`; buffer batch normalization tetap, parameter tidak membutuhkan gradien. Pada 40 query terhadap seluruh 5.000 vektor bank, beda maksimum `cdist` float32 dengan perhitungan langsung float64 sekitar 4,47×10⁻⁶. Tidak ada bukti kesalahan jarak yang cukup besar untuk menjelaskan keruntuhan AUROC.

Klasifikasi **Simplified PatchCore** dapat diterima jika didefinisikan eksplisit. Sebutan reproduksi setia tidak tepat. Repositori resmi melakukan patchification tiap lapisan, penyelarasan patch, dan adaptive pooling deskriptor; kode lokal menginterpolasi fitur dahulu lalu melakukan pooling spasial setelah concatenation. Kedua operasi tidak identik, termasuk di bagian interior fixture sintetis. Perbedaan metrik fitur dapat memengaruhi kepekaan fotometrik, sehingga hasil tidak boleh digeneralisasi ke seluruh implementasi PatchCore.

Ada nuansa yang luput pada audit sebelumnya: paper memuat reweighting skor citra, tetapi jalur default repositori resmi yang diperiksa juga memakai nearest-neighbor scoring tanpa rumus softmax tersebut; backend default FAISS `IndexFlatL2` bersifat exact dan mengembalikan jarak kuadrat. Jadi “tidak ada reweighting” dan “menggunakan exact search” bukan bukti tunggal ketidaksetiaan terhadap kode resmi. Perbedaan feature construction tetap material. Pembahasan terinci beserta rujukan terdapat dalam `TECHNICAL_REVIEW_ID.md`.

Kelemahan perangkat lunak yang dikonfirmasi adalah provenance guard yang menerima bank termodifikasi dalam fixture karena hanya membandingkan metadata tertentu. Bank historis sendiri cocok dengan digest tersimpan dan identik antara EXP001 dan ReproB. Kelemahan guard **tidak berarti bank historis rusak**. Loader juga mengubah nama/layers dari checkpoint tanpa membangun ulang backbone/hook dan tanpa memvalidasi kecocokan konstruksi; pada konfigurasi penelitian yang cocok hal ini tidak terbukti memengaruhi hasil.

## 6. Validitas dataset

Verifikasi citra menghasilkan tepat 519 normal, 781 defek, resolusi 512×512, JPEG RGB dengan kanal identik, nol kegagalan decoding, dan nol duplikat piksel/file di koleksi utama. Semua hash file cocok dengan split manifest. Dengan demikian normal-only secara label dan pengecualian `casting_data` didukung secara langsung.

Citra memperlihatkan komponen berbentuk bundar, cavity gelap di tengah, serta latar luar yang sering terang. Posisi, ukuran proyeksi, arah guratan permukaan, dan refleksi bervariasi. Beberapa citra berlabel defek memperlihatkan lubang atau ketidakteraturan tepi yang terlihat, tetapi label biner bukan diagnosis metalurgi. Goresan, bercak, cavity gelap, atau pantulan tidak boleh otomatis diberi nama kelas cacat tertentu. Sejumlah normal juga mempunyai tekstur dan bercak. Tanpa penilaian ahli, keandalan label per citra dan batas variasi normal belum dapat dipastikan.

Dokumentasi tentang LED overhead stabil, permukaan staging gelap nonreflektif, metode casting tertentu, dan citra “uncompressed” terlalu pasti. File nyata JPEG; tidak tersedia metadata kamera, sesi, batch, exposure, lampu, atau ID komponen. Jumlah 1.300 ialah **jumlah citra**, bukan jumlah komponen unik. Tidak ada bukti yang cukup untuk menyatakan seluruh koleksi 512 benar-benar bebas proses augmentasi hanya karena folder diberi label demikian. Sumber publik mendeskripsikannya sebagai tidak teraugmentasi, tetapi silsilah setiap capture belum tersedia. Hubungan sumber-ke-turunan seluruh koleksi 300 dan 512 belum dipetakan.

Eksklusi koleksi 300 masuk akal untuk mengurangi ambiguitas keturunan dan mencampur protokol. Namun, eksklusi itu bukan bukti bahwa semua ketergantungan sudah hilang. Seluruh defek boleh hanya berada pada test dalam protokol one-class; pembagian acak normal berbasis citra tetap tidak menjamin pemisahan komponen atau batch.

Dataset mendukung evaluasi diskriminasi tingkat citra dan stress test digital. Dataset memberi **indikasi** stabilitas threshold dalam sampel terbatas. Dataset tidak menetapkan generalisasi antarpabrik/kamera, reliabilitas inspeksi operasional, atau ketepatan lokalisasi tanpa anotasi piksel yang divalidasi. Dataset anotasi eksternal yang berasal dari Kaggle sama juga tidak otomatis menjadi konfirmasi independen.

## 7. Statistik dan rancangan eksperimen

Unit berpasangan EXP003 adalah 870 citra sumber. Angka 13.050 adalah jumlah inferensi, bukan ukuran sampel independen. Pembagian kelas, ID, nonfinite score, aturan `>=`, dan kelengkapan produk Kartesius diverifikasi secara independen. Tabel kondisi berisi 17 baris plotting karena referensi diulang untuk tiga keluarga, tetapi hanya ada 15 kondisi unik.

Bootstrap EXP003 mempertahankan pasangan dan melakukan sampling terpisah normal/defek dengan benar. CI-nya bersyarat pada satu bank, split, preprocessing, dan konfigurasi. CI tidak mencakup variasi seed pelatihan, pemilihan split, atau pengambilan komponen fisik. Holm diterapkan pada empat keluarga uji berukuran 14, bukan satu koreksi global semua 56 uji. Itu dapat dibela bila keluarga dijustifikasi; justifikasi sebelumnya tidak rinci. CI per kondisi tidak merupakan pita simultan.

Wilcoxon signed-rank memerlukan perhatian pada simetri distribusi selisih untuk interpretasi sebagai shift lokasi. Banyak nilai p kecil tidak membuktikan efek penting atau mekanisme. McNemar menggunakan discordant counts yang benar. Uji ulang dari skor CSV dapat berbeda sedikit akibat pembulatan dan ties; temuan besar tidak berubah.

Kesalahan `point_estimate = mean(bootstrap replicates)` dikonfirmasi pada `run_exp003_illumination_shift.py:577`. CI percentile masih merupakan interval statistik yang dimaksud, tetapi angka titik harus dibedakan dari bootstrap mean. Pada brightness 0,60, ΔFPR observasi 0,3258427, sedangkan tabel mencetak 0,32520. Ini kesalahan pelaporan, bukan keruntuhan seluruh analisis.

## 8. Penilaian EXP001

AUROC 99,7338% meyakinkan sebagai pemisahan kelas pada test yang tersedia. AP tinggi juga benar. Namun 781/870=89,77% test berlabel defek; precision, AP, accuracy, dan F1 tidak mencerminkan prevalensi pabrik. Bahkan prediksi “semua defek” memperoleh accuracy 89,77% dan F1 94,61% pada test ini.

Dengan asumsi citra IID, bootstrap stratifikasi reviewer 3.000 kali memberi CI95 AUROC sekitar [0,99507;0,99917]. FPR 10/89 memiliki interval Wilson [6,22%;19,46%]; FNR 6/781 sekitar [0,35%;1,67%]. Ini ketidakpastian yang cukup besar untuk klaim alarm palsu. Potensi pengulangan capture membuat CI IID bersifat bersyarat dan mungkin optimistis.

Pada **skenario prevalensi hipotetis** defek 1%, memakai TPR/FPR terukur yang dianggap tetap menghasilkan precision sekitar 8,19% dan rejection rate 12,12%; pada prevalensi 0,1%, precision sekitar 0,88%. Ini ilustrasi Bayes, bukan estimasi terukur kinerja pabrik. Perubahan prevalensi di pabrik dapat disertai perubahan distribusi gambar sehingga asumsi transport ini belum tentu berlaku.

Threshold P95 dari 80 normal menggunakan interpolasi linear default: posisi antara order statistic ke-76 dan ke-77. Dari skor CSV lima desimal diperoleh 2,367703; threshold presisi penuh audit 2,3677060485 dan file EXP001 2,36771. Tidak ada keputusan test yang berubah pada perbedaan pembulatan ini. Bootstrap threshold dari skor tersedia memberi [2,32928;2,48583]. Itu bukan izin memilih threshold baru.

FPR validasi 4/80 sebagian ditentukan oleh konstruksi quantile. Menguji 10/89 seolah threshold populasi 5% telah diketahui menghasilkan p satu sisi 0,0135 tetapi mengabaikan ketidakpastian kalibrasi. Perhitungan prediktif order statistic IID yang membatasi quantile linear memberi peluang sekitar 6,03%–11,65% untuk sedikitnya 10 FP pada 89 citra baru. Karena itu sampling variation adalah penjelasan yang masuk akal; baseline FPR saja belum membuktikan pergeseran domain validasi–test. Pengulangan capture tetap membatasi asumsi IID.

## 9. Penilaian AUDIT002

Kekuatan audit lama nyata: memisahkan artefak, memeriksa data dan checkpoint, mencatat kandidat kemiripan, serta memperbaiki perbandingan skala heatmap. Reviewer mengonfirmasi langsung bahwa dua bank tersimpan berukuran `[5000,1536]` identik, seluruh 5.000 vektor unik, dan digest bank `aeeb755b…881cc31` cocok. Hash split, manifest, dan dua source files yang ada dalam provenance ReproB cocok dengan berkas sekarang.

ReproB dalam kode membangun bank baru dari loader 350 normal sebelum membandingkannya dengan EXP001; tidak ditemukan jalur memuat bank perantara sebagai pengganti fit. Itu mendukung determinisme lokal, tetapi tidak membuktikan bahwa run historis benar-benar dieksekusi persis seperti source saat ini tanpa catatan proses yang tidak dapat diubah. Pengulangan algoritma yang sama dapat mengulang kelemahan yang sama. Backbone tidak tertanam di checkpoint awal; reviewer memverifikasi hash penuh bobot cache saat ini dan prefix resminya, bukan identitas bobot pada waktu historis yang tidak direkam.

Pemeriksaan ulang pHash independen menghasilkan **772 pasangan yang persis sama**, dengan 310 cross-split dan 148 train–test. Klasifikasi 63 “strong candidate” menggunakan batas SSIM/MAE/cosine heuristik; bukan pengukuran sensitivitas/spesifisitas identifikasi komponen. Rotasi baru diperiksa setelah gate pHash ≤4, sehingga capture yang lolos gate tidak ditinjau. SSIM tinggi dapat berasal dari desain identik; SSIM rendah juga tidak meniadakan komponen yang sama dengan sudut berbeda.

Graf kandidat kuat memiliki 48 komponen terhubung nontrivial, maksimum empat citra; 15 test normal terhubung train. Graf semua kandidat mempunyai 190 komponen nontrivial, maksimum 19 citra, dan menghubungkan 99 test ke train, termasuk 35 defek melalui edge lintas-label. Graf kedua jelas terlalu longgar untuk dijadikan label komponen benar. Eksklusi dua skenario memberikan batas sensitivitas deskriptif: AUROC 0,997093/FPR 13,51% dan AUROC 0,995174/FPR 16,00%. Bukan split baru, bukan validasi independen, dan bukan estimasi bias yang pasti.

## 10. Penilaian EXP002

Perbedaan mean 148,9534 versus 138,5565 dan Cohen d sekitar 1,1856 terverifikasi. Perhitungan ulang citra untuk mean, SD, entropy, dan mean subset `I>=116` cocok dengan CSV sampai galat pembulatan sekitar 5×10⁻⁶. Median Otsu normal latih dihitung kembali, tanpa data test. Rumus histogram, rentang, proporsi gelap/terang, pooling effect size, serta bootstrap mean/correlation diperiksa pada source; tidak semua interval lama diulang satu per satu.

Masalah besarnya adalah makna **foreground**. `gray >= 116` merupakan subset piksel berdasarkan intensitas, bukan segmentasi objek. Rata-rata 99,57% piksel di empat kotak sudut 32×32 terpilih. Panel reviewer memperlihatkan latar terang ikut masuk dan rongga/bilah gelap dikeluarkan. Karena anggota subset berubah dengan intensitas, statistik ini juga mempunyai selection effect. Temuan “perbedaan tetap terjadi di foreground komponen” tidak terbukti; yang benar ialah perbedaan tetap terjadi pada **subset piksel terang menurut ambang historis**.

Darkness AUROC 0,81925 benar sebagai diagnostik eksploratori dengan arah dipilih setelah melihat label test. Z-score brightness/contrast dan Mahalanobis dibangun dari statistik 350 normal latih dan P95 80 validasi; regularisasi covariance 10⁻⁶ menghindari singularitas, tetapi bukan metode shrinkage yang dituning. Perhitungan ulang dari fitur tersimpan menghasilkan pola hasil yang sama. Perbedaan performa dengan PatchCore membuktikan bahwa empat statistik tersebut tidak mereplikasi ranking PatchCore. Itu **tidak membuktikan** bahwa informasi tambahan pasti cacat struktural, sebab pola latar, ukuran objek, tekstur normal, atau artefak akuisisi juga mungkin dipakai.

Korelasi pooled mean intensity −0,1242, normal +0,2063, dan defek +0,1079 benar: pembalikan arah agregat terhadap kedua strata memang konsisten dengan pola Simpson. Namun hubungan normal lemah; Pearson p≈0,0524, Spearman p≈0,0476 belum dikoreksi dan tidak bertahan pada keluarga koreksi reviewer. Kontras lebih konsisten: Pearson +0,4256 normal dan +0,4139 defek. EXP002 mengoreksi uji perbedaan kelas dengan Holm tetapi **tidak** mengoreksi tabel korelasinya. Kausalitas akuisisi, confounding, dan shortcut learning tetap tidak teridentifikasi.

## 11. Penilaian EXP003

Transformasi dilakukan pada float32 [0,1] dari JPEG 512, secara independen per kondisi, sebelum pembulatan `np.round` ke uint8, PIL resize bilinear, ToTensor, dan normalisasi. Rumus brightness, gamma, dan contrast sesuai definisi. Tidak ditemukan transformasi kumulatif atau operasi pada tensor yang sudah dinormalisasi. Fixture sintetis dan 24 pemeriksaan identitas tensor dari enam citra × empat keluarga lolos dengan kesetaraan tepat.

Hasil besar terkonfirmasi: brightness 0,60 memberi FPR 39/89=43,82% dan AUROC 0,996231; brightness 1,40 memberi FPR 100% dan AUROC 0,425355; contrast 1,30 memberi FPR 100% tetapi AUROC masih 0,867988. **Keputusan semua-positif tidak sama dengan ranking acak.** Pada contrast 1,30 masih ada informasi ranking, walaupun ambang lama sama sekali tidak berguna. Sebaliknya brightness 1,40 mencakup pembalikan ranking lintas kelas yang tidak dapat dipulihkan hanya dengan menggeser ambang searah.

Satu selisih kecil transparan: contrast 0,70 dari CSV enam desimal menghasilkan AUROC 0,998309571, sedangkan tabel historis 0,99832. Ditemukan satu tie lintas kelas pada CSV; separuh pasangan bernilai 1/(2×89×781)=0,0000071933, konsisten dengan kehilangan urutan akibat pembulatan. Skor mentah lengkap tidak tersedia untuk membuktikan rekonstruksi persis. Selisih ini tidak mengubah interpretasi, tetapi klaim kecocokan semua angka sampai lima desimal terlalu kuat.

Statistik clipping mengukur `raw>1` dan `raw<0` sebelum kuantisasi. Statistik ini tidak sama dengan proporsi piksel input akhir yang bernilai 255/0: piksel asli yang jenuh, piksel tepat batas, pembulatan, dan resize dapat berbeda. SSIM/MAE dihitung pada float OpenCV resize sebelum kuantisasi, bukan tensor PIL yang benar-benar masuk model. Menyebutnya “exact input representation” keliru, meskipun bermanfaat sebagai diagnostik kualitas.

Keluarga transformasi belum disamakan tingkat keparahannya. Gamma 0,70 menghasilkan mean gabungan 0,63760, lebih terang daripada brightness 1,10 (0,60165), tetapi kontrasnya turun, bukan naik, dan clippingnya berbeda. Ini membantah penjelasan **mean brightness saja**, bukan membuktikan sebab clipping atau bahwa gamma secara intrinsik paling aman.

## 12. Interpretasi ilmiah

Dua pola metrik merupakan ringkasan deskriptif yang berguna, bukan dua mekanisme fisik yang telah diidentifikasi. Penjelasan yang lebih tepat memakai dua sumbu: **perubahan ranking** dan **perubahan posisi distribusi terhadap ambang sumber**. Perubahan kelas, ekor, varians, dan lokasi patch maksimum dapat terjadi bersamaan di sepanjang respons kontinu.

Perturbasi JPEG ialah intervensi digital yang diketahui, sehingga perubahan output dapat diatribusikan kepada seluruh pipeline transformasi yang diterapkan. Akan tetapi kontribusi internal clipping versus kontras, baseline brightness versus geometri, atau pooling versus backbone tidak terpisahkan. Untuk membedakannya diperlukan kontrol dengan tingkat perubahan sebanding, pengukuran di ROI objek yang benar, dan desain yang mengisolasi komponen transformasi. Ini **usulan kontrol**, tidak dijalankan dalam review.

Multiplikasi piksel JPEG 1,40 tidak berarti lampu fisik bertambah 40%. Encoding, tone mapping, exposure, sensor noise, spektrum, bayangan lokal, dan pantulan 3D tidak dimodelkan. Normalisasi ImageNet pada grayscale menghasilkan tiga affine transforms berbeda dari kanal sama; perubahan intensitas diperbesar menurut 1/std kanal dan melewati CNN nonlinear. Ini sumber sensitivitas yang masuk akal, bukan bukti penyebab empiris spesifik.

## 13. Penjelasan alternatif terkuat

Performa baseline dapat dipengaruhi regularitas dataset atau ketergantungan capture. Sensitivitas eksklusi kandidat tidak menghapus AUROC tinggi, sehingga “seluruh hasil hanya kebocoran” tidak didukung. Namun tidak ada metadata batch yang dapat menyingkirkan penjelasan regularitas akuisisi.

Keruntuhan terang dapat merupakan interaksi detektor tertentu dengan transformasi destruktif, bukan kegagalan umum PatchCore. Input memang kehilangan informasi pada clipping; pada saat sama mean/contrast/respons fitur berubah. Darkening 0,60 tanpa clipping juga menaikkan FPR, sehingga clipping bukan penjelasan universal seluruh masalah.

Perbedaan brightness kelas bisa disebabkan cacat yang nyata, proporsi area objek, kondisi permukaan, atau sesi foto. Kesamaan tanda antar kelompok dan perubahan digital tidak dapat memilih satu penyebab asal. Rendahnya FNR bisa berasal dari margin awal yang besar dan kecenderungan memprediksi positif, bukan defect invariance. Tabel penjelasan alternatif yang memisahkan bukti mendukung/menentang tersedia dalam `METHODOLOGICAL_REVIEW_ID.md`.

## 14. Wawasan ilmiah tambahan

Pertama, ketergantungan kandidat kuat memengaruhi estimasi false alarm lebih jelas daripada AUROC. Kelima belas citra yang dikeluarkan dalam sensitivitas semuanya TN baseline, sehingga penyebut normal menyusut tanpa mengurangi FP. Ini layak dibahas dalam tesis sebagai keterbatasan distribusi referensi normal, tanpa mengubah split.

Kedua, alarm palsu mempunyai komponen kerentanan berulang tetapi tidak hanya berasal dari sepuluh FP awal. Mengeluarkan tiga kondisi semua-positif dan kondisi referensi, 83/89 normal pernah ditolak pada sebelas kondisi tersisa. FP awal ditolak rata-rata 8,50/11 kondisi, TN awal 1,86/11. Korelasi Spearman baseline score dengan jumlah penolakan +0,771 menunjukkan margin awal terkait keputusan, bukan otomatis sensitivitas perubahan skor.

Ketiga, stabilitas keputusan defek menutupi variasi skor: 772/781 defek selalu ditolak, tetapi median maksimum perubahan absolut skor melintasi kondisi sekitar 0,4903. Tidak tepat menyebut representasi defek stabil hanya karena FNR rendah. Keempat, perubahan skor normal akibat brightness 0,60 dan contrast 1,15 hanya berkorelasi Spearman sekitar +0,117; satu urutan “citra sensitif terhadap semua pencahayaan” tidak menjelaskan semuanya.

Kelima, subset map menunjukkan lokasi respons maksimum bisa berpindah sementara skor berubah sedikit. Contoh defek `cast_def_0_5001`: maksimum raw patch berpindah (27,18) ke (18,26), skor 3,12548 ke 3,24164 saat darkening. Contoh `cast_ok_0_5728` memiliki raw maximum di atas ambang setelah darkening tetapi smoothed map maximum hanya 2,22452, tetap di bawah ambang citra. Ini menunjukkan threshold citra tidak boleh dipakai sebagai threshold probabilitas piksel. Seluruh wawasan ini deskriptif dan pemilihan map bersifat ilustratif; rincian prosedur, alternatif, dan batasnya terdapat di `SCIENTIFIC_INSIGHTS_ID.md`.

## 15. Literatur dan kebaruan

Farady dkk. (2023) sudah menggunakan koleksi casting 1.300 citra, transformasi brightness/contrast dalam HIT, dan pengujian data nonideal; jadi tidak tepat menggambarkannya sekadar augmentasi latih tanpa pengujian korupsi. Paper dan repo PatchCore juga perlu dibedakan. Lim dkk. (2025) memasukkan PatchCore sebagai pembanding; metode utama mereka memodifikasi EfficientAD, bukan memodifikasi PatchCore dengan transposed convolution. Kwak dan Lee (2026) memakai protokol generatif dan threshold dengan contoh normal serta defek, sehingga angka hasilnya tidak dapat dibandingkan langsung dengan P95 normal-only studi ini. Sumber primer dan batas akses dirinci dalam [tinjauan gap](RESEARCH_GAP_REVIEW_ID.md).

Literatur lebih luas tentang MVTec-C dan MVTec AD 2 sudah mempelajari robustness serta perubahan pencahayaan; karya 2026 juga secara eksplisit membedakan threshold sumber dan ranking. Karena itu kontribusi saat ini paling tepat **karakterisasi empiris serta analisis kegagalan pada implementasi dan dataset tertentu**, bukan algoritme baru atau penemuan pertama dua mekanisme. Studi analitis seperti ini dapat bermakna untuk S1 apabila penjelasan teorinya akurat, bukti dapat diperiksa, dan batas generalisasinya konsisten.

## 16. Kesalahan yang dikonfirmasi

Kesalahan yang jelas meliputi label point estimate bootstrap, menyamakan foreground dengan objek, klaim teori P95 menjamin false alarm unseen, klaim coreset optimal/convex hull, serta gambaran latar/format citra yang bertentangan dengan citra asli. Dokumentasi awal menyimpan mean/SD fotometrik yang salah dan klaim zero leakage, meskipun laporan baru telah mencabut sebagian. Keterangan “equivalent pooling except borders” dalam audit lama tidak benar. Rincian kutipan asli, path, baris, tingkat keparahan, dan rumusan pengganti ada dalam `CLAIM_VERIFICATION_MATRIX.csv` dan `FINDINGS_REGISTER.csv`.

Tidak ditemukan bukti error label, pembalikan kelas, duplikasi baris EXP003, atau salah rumus metrik yang membatalkan hasil utama. Tidak ada temuan CRITICAL terkonfirmasi yang merusak angka eksperimen. Sebagian **klaim sentral kausal** berstatus NOT ESTABLISHED; ini masalah ilmiah MAJOR, bukan bukti bahwa seluruh hasil numerik palsu.

## 17. Kekhawatiran metodologis yang belum terjawab

ID komponen, batch, acquisition setting, hubungan setiap citra 300 dengan sumber 512, validasi ahli atas label, dan representativitas factory masih tidak diketahui. Tidak diketahui apakah konfigurasi implementasi lain memberi respons yang sama; tidak dilakukan pembandingan baru. Tidak diketahui apakah clipping primer atau hanya penanda severity. Riwayat pemilihan parameter sebelum test tidak dapat dipastikan dari timestamps dan narasi saja. Kebaruan global belum terbukti oleh pencarian terbatas dan tidak boleh dinyatakan sebagai fakta negatif universal.

## 18. Kekuatan yang terverifikasi

Pemisahan normal-only, kalibrasi tanpa label defek, penyimpanan prediksi individual, pembekuan model/threshold, desain berpasangan, pelaporan FPR/FNR, serta pengungkapan keterbatasan test historis adalah fondasi yang baik. Keberanian audit lama mencabut zero leakage dan mengklasifikasikan ulang model juga meningkatkan ketertelusuran. Kekuatan tersebut perlu dipertahankan tanpa memberi label bahwa penelitian sudah tanpa cacat.

## 19. Kesiapan skripsi S1

**Presentasi kemajuan: siap**, dengan membawa hasil review dan memisahkan fakta dari hipotesis. **Proposal formal: layak bersyarat**, setelah objek kajian dan judul dipersempit, literatur diperbaiki, serta unit inferensi dan batas ketergantungan dijelaskan. **Kesimpulan akhir: belum siap seperti saat ini**, karena narasi sebab, teori, dan generalisasi masih berlebihan; tidak berarti harus menambah model. Kecukupan studi analitis untuk kelulusan tetap keputusan pembimbing/program studi.

Mahasiswa harus dapat menjelaskan selisih ranking dan ambang, arti normal-only pada backbone pretrained, persentil sampel kecil, keterbatasan grayscale dan JPEG, serta mengapa heatmap bukan bukti lokalisasi. Kemampuan mempertahankan rumus yang tidak dijalankan justru tidak membantu. Dokumen kesiapan dan 25 tanya-jawab mendampingi laporan ini.

## 20. Rekomendasi terprioritas

Sebelum bimbingan, gunakan pernyataan hasil yang telah diverifikasi, sebut model secara tepat, tampilkan dua sumbu ranking–threshold, tunjukkan masker foreground yang sebenarnya, dan ungkapkan sensitivitas kandidat kemiripan. Semua ini dapat dilakukan dengan dokumen review tanpa mengubah sejarah eksperimen.

Sebelum naskah akhir, revisi teori pooling, stride, coreset, probabilitas heatmap, dan quantile; bedakan observed estimate dengan bootstrap mean; rapikan semua klaim lama yang masih bertentangan; tulis literatur dengan unit evaluasi dan protokol pembanding yang benar. Perubahan sumber asli tersebut merupakan pekerjaan yang **direkomendasikan**, bukan dieksekusi reviewer.

Sebelum eksperimen masa depan diizinkan, tetapkan pertanyaan yang masih perlu dijawab, batas klaim, pemilihan data pengembangan versus konfirmasi, kriteria komponen, definisi severity, dan target false alarm yang mempunyai alasan praktis. Jangan menganggap anotasi turunan Kaggle otomatis independen. Jika mekanisme clipping ingin diklaim, usulkan kontrol yang benar-benar mengisolasi perubahan informasi dan respons fitur. Tidak satu pun langkah eksperimen itu dijalankan sekarang.

## 21. Putusan independen dan jawaban akhir

Matriks terstruktur memberikan putusan untuk 20 klaim wajib dan klaim dokumentasi tambahan. Berikut jawaban langsung atas delapan belas pertanyaan akhir.

1. **Kelemahan teknis paling serius:** untuk kesimpulan umum tentang PatchCore, feature construction berbeda material dan sebelumnya dinyatakan setara. Untuk keandalan perangkat lunak, checkpoint/provenance tidak mengikat dan memvalidasi seluruh state yang menentukan prediksi. Tidak ada bukti bug jarak besar pada konfigurasi yang digunakan.
2. **Kelemahan metodologis paling serius:** mekanisme dan generalisasi dibaca dari satu test historis tanpa identitas komponen/domain atau kontrol yang memisahkan clipping, kontras, dan mean. Ini membatasi validitas inferensi, walaupun paired digital effect nyata.
3. **Hasil paling meyakinkan:** pada bank/threshold sama, darkening 0,60 menaikkan FP 10→39 sementara AUROC tetap sekitar 0,996. Hal itu membuktikan perbedaan kegunaan ranking dengan ambang tetap pada sampel yang sama.
4. **Kesimpulan paling tidak defensibel:** “dua mekanisme berbeda secara fundamental terbukti” dan “clipping adalah sebab primer”. Kedua pernyataan melampaui variabel yang dimanipulasi dan diukur.
5. **Wawasan yang terlewat:** kandidat kuat terutama memengaruhi FPR; serta semua-positif masih terlihat baik menurut F1 di test yang dominan defek. Ini lebih relevan secara operasional daripada tambahan angka akurasi.
6. **Sifat kegagalan:** kombinasi perilaku nyata pipeline, ketidakstabilan ambang, perubahan ranking yang asimetris, serta kerusakan informasi pada kondisi tertentu. Implementasi dapat memengaruhi besarnya efek; belum terbukti bahwa efeknya merupakan artefak kesalahan kode.
7. **Apakah dapat dibedakan:** ranking versus keputusan dapat dibedakan dari prediksi; kontribusi kausal clipping, fitur, objek/latar, dan desain implementasi belum dapat dipisahkan.
8. **Dataset masih tepat:** ya untuk karakterisasi terbatas satu kategori dan stress test digital S1; tidak cukup untuk klaim domain generalization industri nyata atau localization accuracy.
9. **Implementasi masih dapat diterima:** ya sebagai detektor fitur-memori Simplified PatchCore yang dibekukan dan dijelaskan apa adanya. Tidak tepat diperlakukan sebagai hasil umum seluruh PatchCore.
10. **Gap kredibel:** sebagai kontribusi empiris spesifik, masuk akal; sebagai topik baru robustness, mekanisme baru, atau belum pernah diteliti, belum kredibel. Literature positioning perlu diperbarui.
11. **Klaim yang dapat dibuat hari ini:** normal-only terverifikasi secara label, AUROC baseline tinggi pada benchmark ini, perbedaan fotometrik terukur, dan beberapa perturbasi digital mengubah skor/FPR/ranking secara besar.
12. **Klaim yang harus dihindari:** bebas kebocoran fisik, terbukti acquisition bias/shortcut, heatmap tervalidasi cacat, threshold menjamin FPR pabrik, gamma intrinsik aman, dua sebab fundamental, atau industrial deployment readiness.
13. **Siap bimbingan:** ya. Bawa angka, interval, contoh kegagalan, dan ketidakpastian; jangan menunda diskusi demi mengejar mitigasi.
14. **Jika reviewer menjadi pembimbing:** arah diagnostik disetujui dengan ruang lingkup dan klaim diperbaiki. Persetujuan itu tidak mencakup EXP004.
15. **Sebelum eksperimen lanjutan:** perbaiki definisi model, pertanyaan, arti foreground, protokol test historis, penanganan kandidat komponen, definisi severity, dan target inferensi. Tentukan bukti apa yang diperlukan untuk membedakan hipotesis.
16. **Interpretasi independen:** penelitian ini tentang stabilitas keputusan dari model referensi normal ketika representasi input digital bergeser, bukan pembuktian fisika pencahayaan produk cor.
17. **Alternatif terhadap narasi lama:** respons kontinu, spesifik pipeline dan kelas, mempunyai setidaknya dua dimensi evaluasi. Dua kategori metrik membantu penjelasan, tetapi tidak menetapkan dua proses sebab-akibat terpisah.
18. **Yang hilang jika langsung mitigasi:** kejelasan masalah yang sedang diperbaiki. Angka dapat meningkat karena threshold/test reuse atau penyesuaian pada corruption tertentu, sementara identitas komponen, arti feature response, dan kontribusi ilmiah tetap tidak jelas.

**Putusan keseluruhan: SUPPORTED WITH LIMITATIONS untuk hasil eksperimen sebagai studi eksploratori; NOT ESTABLISHED untuk narasi mekanisme kausal serta generalisasi industri.**
