# PANDUAN NARASI PRESENTASI BIMBINGAN SKRIPSI (SPEAKING SCRIPT)

**Topik Skripsi:** Analisis dan Peningkatan Robustness Model PatchCore terhadap Perubahan Pencahayaan pada Deteksi Anomali Visual Industri  
**Kategori Uji:** MVTec AD 2 — `sheet_metal` (Citra $4224 \times 1056$, rasio aspek fisik $4.0:1$)  
**Target Audiens:** Dosen Pembimbing Skripsi S1  
**Perkiraan Durasi:** 10 – 12 Menit  
**Gaya Komunikasi:** Ilmiah, objektif, transparan, berbasis data statistik, dan santun akademis  

---

## PEMBUKAAN (0:00 – 1:00)

> *"Selamat pagi / siang, Bapak/Ibu Dosen Pembimbing.*
> 
> *Terima kasih banyak atas waktu dan kesempatan yang diberikan pada sesi bimbingan hari ini. Pada pertemuan kali ini, saya ingin memaparkan perkembangan penelitian skripsi saya yang berjudul **'Analisis dan Peningkatan Robustness Model PatchCore terhadap Perubahan Pencahayaan pada Deteksi Anomali Visual Industri'**.*
> 
> *Fokus utama saya pada fase ini adalah melakukan audit saintifik yang ketat, memverifikasi keterulangan (reprodusibilitas) model, serta mengevaluasi secara kritis hasil eksperimen awal pada kategori benda kerja memanjang di dataset MVTec AD 2, yaitu `sheet_metal`. Seluruh eksperimen yang saya laporkan hari ini telah dibekukan dalam bentuk checkpoint memori dan log inferensi yang dapat diaudit secara independen tanpa ada fabrikasi data."*

---

## SLIDE 1: Latar Belakang Masalah & Karakteristik Data MVTec AD 2 `sheet_metal` (1:00 – 2:45)

> *"Baik, kita masuk ke Slide pertama mengenai latar belakang dan karakteristik data.*
> 
> *Seperti yang kita ketahui, PatchCore yang diperkenalkan oleh Roth et al. pada CVPR 2022 adalah salah satu metode deteksi anomali tanpa supervisi yang menjadi acuan standar industri saat ini karena performanya yang tinggi tanpa memerlukan pelatihan bobot ulang (training-free feature memory bank).*
> 
> *Namun, sebagian besar literatur mengevaluasi PatchCore pada dataset MVTec AD generasi pertama, di mana seluruh citra adalah bujur sangkar simetris ($1:1$) dengan kondisi pencahayaan laboratorium yang seragam.*
> 
> *Ketika kita beralih ke dataset standar industri terbaru, yaitu **MVTec AD 2** yang dirilis oleh Heckler-Kram et al. pada tahun 2026, kita dihadapkan pada realitas industri yang sesungguhnya. Salah satu kategori paling menantang adalah **`sheet_metal`**, yaitu inspeksi permukaan lembaran logam industri.*
> 
> *Citra asli dari kamera industri pada kategori ini memiliki resolusi $4224 \times 1056$ piksel dengan rasio aspek memanjang $4:1$. Permasalahan metodologis kritis yang saya temukan pada implementasi pustaka standar—seperti Anomalib—adalah mereka langsung memampatkan citra ini menjadi bujur sangkar $256 \times 256$ secara isotropik.*
> 
> *Artinya, sumbu horizontal ditekan sebesar $16.5$ kali lipat, sedangkan sumbu vertikal hanya $4.1$ kali lipat. Secara geometri konvolusional, receptive field lingkaran simetris $3 \times 3$ dari backbone Wide-ResNet-50 terdistorsi menjadi elips gepeng yang sangat pipih pada bidang fisik benda kerja.*
> 
> *Dari sini muncul pertanyaan mendasar: apakah kesulitan PatchCore dalam mendeteksi anomali pada kategori ini disebabkan oleh representasi fitur anomali yang lemah, ataukah akibat perancu distorsi geometris dari prapemrosesan bujur sangkar standar? Inilah yang mendasari investigasi saya selanjutnya."*

---

## SLIDE 2: Desain Eksperimen Faktorial Terkontrol $2 \times 2$ (2:45 – 4:30)

> *"Melangkah ke Slide kedua, saya ingin menjelaskan rancangan eksperimen yang saya gunakan untuk menjawab pertanyaan tersebut secara terisolasi.*
> 
> *Dalam metodologi riset, jika kita langsung membandingkan resolusi $256 \times 256$ dengan resolusi proporsional $1024 \times 256$, kita sebenarnya mengubah dua variabel sekaligus: rasio aspek dan jumlah piksel total. Resolusi $1024 \times 256$ memiliki empat kali lebih banyak piksel (262 ribu piksel) dibandingkan $256 \times 256$ (65 ribu piksel). Ini adalah perancu metodologis (confounding factor).*
> 
> *Untuk memisahkan kedua pengaruh tersebut secara definitif, saya merancang **eksperimen faktorial $2 \times 2$ dengan pemasangan anggaran piksel (matched pixel budget)**.*
> 
> *Desain ini memiliki dua sumbu:*
> 1. *Pada **Anggaran Piksel Rendah** (65.536 piksel), kita membandingkan Citra Bujur Sangkar $256 \times 256$ (terdistorsi gepeng $1:1$) melawan Citra Persegi Panjang $512 \times 128$ (rasio aspek fisik $4:1$ terjaga).*
> 2. *Pada **Anggaran Piksel Tinggi** (262.144 piksel), kita membandingkan Citra Bujur Sangkar $512 \times 512$ (terdistorsi gepeng $1:1$) melawan Citra Persegi Panjang $1024 \times 256$ (rasio aspek fisik $4:1$ terjaga).*
> 
> *Untuk menjaga validitas internal, saya menerapkan protokol kontrol yang sangat ketat:*
> - *Backbone dibekukan identik: Wide-ResNet-50-2 layer 2 dan layer 3.*
> - *Kapasitas subsampling coreset dibekukan tepat pada $K = 5.000$ vektor untuk semua varian model.*
> - *Setiap kondisi diulang pada **3 random seed independen (Seed 0, 1, 2)** untuk mengukur variabilitas stokastik algoritma k-Center Greedy.*
> - *Seluruh ambang batas klasifikasi ($\tau_{P95}$) dikalibrasi secara murni pada data validasi normal tanpa melihat label data uji (zero data leakage).*
> - *Seluruh 18 model checkpoint berhasil disimpan utuh dengan hash verifikasi SHA-256."*

---

## SLIDE 3: Temuan Empiris Terverifikasi & Analisis Varians (Two-Way ANOVA) (4:30 – 7:00)

> *"Pada Slide ketiga, saya menyajikan temuan empiris yang telah diverifikasi secara matematis beserta analisis variasinya.*
> 
> *Mari kita perhatikan tabel hasil evaluasi pada data uji asli MVTec AD 2:*
> 
> *Pertama, jika kita isolasi pengaruh rasio aspek pada anggaran piksel yang sama rendahnya (65 ribu piksel), mengubah $256 \times 256$ menjadi $512 \times 128$ langsung meningkatkan **Pixel AUROC dari $0.7371$ menjadi $0.8429$**—melonjak lebih dari 10 persen poin—dan menggandakan metrik **AU-PRO@0.05 dari $0.0779$ menjadi $0.1411$**.*
> 
> *Kedua, fenomena yang sangat menarik terjadi ketika kita menaikkan resolusi bujur sangkar dari $256 \times 256$ ke $512 \times 512$. Logika umum mengasumsikan resolusi lebih tinggi akan meningkatkan akurasi. Namun pada kenyataannya, **Image AUROC justru anjlok dari $0.7863$ ke $0.7261$ (merosot $-0.0602$)**. Mengapa demikian? Karena pada citra terkompresi $4:1$, memperbanyak patch yang terdistorsi menciptakan 4.096 patch noise anisotropic yang memicu false alarm pada batas citra.*
> 
> *Sebaliknya, ketika kita menaikkan resolusi dengan mempertahankan rasio aspek $4:1$ ($1024 \times 256$), performa mencapai puncaknya:*
> - *Image AUROC melompat ke **$0.8869$**.*
> - *Pixel AUROC mencapai **$0.8518$**.*
> - *Dan metrik lokalisasi industri yang paling ketat, yaitu **AU-PRO@0.05, meroket hampir empat kali lipat (3.9×), dari $0.0779$ ke $0.3068$**.*
> 
> *Untuk menguji signifikansi statistik temuan ini, saya menjalankan dekomposisi formal **Two-Way ANOVA**:*
> - *Sebelumnya ada interpretasi awal yang terlalu menyederhanakan bahwa 'rasio aspek menjelaskan 90% performa'. Hal tersebut telah saya audit dan saya koreksi secara resmi. Berdasarkan ANOVA, pada Image AUROC, kontributor terbesar bukanlah efek utama tunggal, melainkan **efek interaksi ($A \times B$) yang menjelaskan $51.19\%$ varians total** ($F=77.77, p < 0.0001$). Artinya, manfaat peningkatan resolusi bergantung mutlak pada apakah rasio aspeknya terjaga atau tidak.*
> - *Sementara itu, pada **Pixel AUROC**, rasio aspek terbukti menjelaskan **$92.31\%$ varians kuadrat** ($F=1647.72, p < 0.0001$). Ini membuktikan secara matematis bahwa ketepatan lokalisasi piksel ditentukan oleh keutuhan geometri receptive field.*
> - *Pada **AU-PRO@0.05**, kedua faktor berkontribusi seimbang: Rasio Aspek menyumbang $42.62\%$ dan Anggaran Piksel menyumbang $49.50\%$ varians ($p < 0.0001$)."*

---

## SLIDE 4: Dekonstruksi Efek Spatial Illumination Augmentation (7:00 – 8:45)

> *"Beralih ke Slide keempat, saya ingin membahas secara kritis mengenai usulan metode **Spatial Illumination Augmentation**.*
> 
> *Pada hipotesis awal proposal, kita merancang augmentasi pencahayaan berbasis gradien spasial untuk meningkatkan representasi patch normal agar lebih kebal terhadap domain shift pencahayaan.*
> 
> *Namun, sebagai peneliti yang menjunjung tinggi etika dan kejujuran ilmiah, saya menemukan dua fakta penting yang harus saya sampaikan secara transparan:*
> 
> *Pertama, **Spatial Augmentation tidak meningkatkan performa diskriminasi Image AUROC pada resolusi proporsional**. Pada resolusi $1024 \times 256$, Image AUROC model Original adalah $0.8869$, sedangkan model Spatial adalah $0.8812$ (selisih kecil $\Delta = -0.0057$ yang berada dalam variasi acak). Keunggulan awal Spatial pada $256 \times 256$ ternyata sebagian besar merupakan efek samping regularisasi spasial terhadap distorsi batas lembaran logam gepeng.*
> 
> *Kedua, ada trade-off berupa kenaikan False Positive Rate. Karena kita memasukkan variasi patch iluminasi sintetis ke dalam memori berkapasitas tetap $K=5000$, patch sintetis ini bersaing dengan patch normal murni. Akibatnya, nilai ambang batas validasi $\tau$ bergeser naik, dan false alarm pada citra normal naik dari $4.17\%$ menjadi $9.72\%$.*
> 
> *Akan tetapi, apakah Spatial Augmentation tidak memiliki manfaat? Jawabannya: memiliki manfaat yang sangat nyata, tetapi bukan pada skor rata-rata, melainkan pada **stabilitas stokastik (inter-seed reproducibility)**.*
> 
> *Pada model Original $1024 \times 256$, Defect Recall memiliki simpangan baku yang cukup lebar antar-seed acak, yaitu $\pm 8.63\%$. Ketika Spatial Augmentation diterapkan, simpangan baku tersebut **terpangkas hingga menjadi $\pm 0.64\%$ saja**. Ini menunjukkan bahwa augmentasi pencahayaan berhasil **mereduksi ketidakstabilan stokastik coreset sebesar $92\%$**, membuat sistem inspeksi industri menjadi jauh lebih konsisten dan tidak bergantung pada keberuntungan pemilihan seed awal."*

---

## SLIDE 5: Keterbatasan Metodologis & Kerentanan Kondisi Iluminasi (8:45 – 10:00)

> *"Pada Slide kelima, saya menyajikan evaluasi kerentanan model terhadap perubahan pencahayaan ekstrem serta keterbatasan penelitian ini.*
> 
> *Ketika model diuji pada kondisi pencahayaan terpasang, performa relatif stabil pada kondisi terang (`bright_125`). Namun, kelemahan fatal terdeteksi pada kondisi **gelap atau redup (`dark_075`)**.*
> 
> *Pada kondisi redup ini, Image AUROC seluruh varian model merosot ke kisaran $0.83 - 0.84$. Yang lebih kritis, **Defect Recall anjlok drastis ke angka $35.5\%$**. Artinya, sebanyak 58 dari 90 citra cacat gagal dideteksi pada titik operasi ambang batas. Hal ini disebabkan oleh fitur pretrained Wide-ResNet-50 yang kehilangan daya tangkap kontras lokal pada permukaan logam ketika pencahayaan turun di bawah batas tertentu.*
> 
> *Selain itu, ada batasan metodologis penting yang saya dokumentasikan:*
> 1. *Pemisahan klaim empiris dan klaim kausal: lonjakan metrik akibat rasio aspek adalah asosiasi empiris yang terbukti berulang. Namun, penjelasan mekanistik mengenai deformasi receptive field masih berupa hipotesis geometri yang belum diisolasi melalui inspeksi aktivasi neuron.*
> 2. *Transformasi pencahayaan yang kami uji saat ini masih berbasis transformasi digital matematis, belum mencakup fisika optik non-linear seperti refleksi spekular metalik murni.*
> 3. *Seluruh evaluasi pada subset 114 citra `test_public` ini secara metodologis harus kita tandai sebagai **Bukti Awal Eksploratori (Exploratory Pilot Evidence)**, karena evaluasi berulang membuka potensi bias peneliti."*

---

## SLIDE 6: Rencana Tindak Lanjut & Diskusi Kontribusi Skripsi (10:00 – 11:30)

> *"Sebagai penutup pada Slide keenam, saya ingin mendiskusikan arah kontribusi skripsi saya ke depan bersama Bapak/Ibu Pembimbing.*
> 
> *Berdasarkan bukti empiris dan audit mendalam yang telah saya lakukan, saya merumuskan **dua opsi pernyataan kontribusi skripsi** untuk dipertimbangkan:*
> 
> * **Opsi A: Kontribusi Empiris dan Diagnostik (Sangat Direkomendasikan)**  
>   *Fokus skripsi adalah studi empiris terkontrol dan diagnosis kausal pertama mengenai interaksi antara distorsi rasio aspek geometris dan sensitivitas iluminasi pada model PatchCore untuk dataset industri resolusi tinggi MVTec AD 2. Skripsi ini membuktikan bahwa distorsi prapemrosesan adalah faktor pembatas utama dan membuktikan peran augmentasi sebagai stabilisator varians stokastik.*  
>   *Kelebihan Opsi A adalah integritas ilmiahnya sangat kuat, metodologinya jujur, dan tidak rentan terhadap serangan atau sanggahan penguji sidang.*
> 
> * **Opsi B: Kontribusi Intervensi Rekayasa Terarah**  
>   *Fokus skripsi adalah pengembangan kerangka kerja PatchCore Adaptif Geometri dan Stabilisasi Iluminasi untuk deteksi lembaran logam industri. Melalui preservasi rasio $4:1$ dan augmentasi terarah, sistem mencapai AUROC $0.8869$, melipatgandakan AU-PRO sebesar $3.9\times$, dan menstabilkan variasi recall sebesar $92\%$.*  
>   *Kelebihan Opsi B adalah memiliki nilai terapan industri yang jelas dan terukur.*
> 
> *Untuk langkah konfirmatori berikutnya, saya berencana menjalankan pengujian konfirmatori murni (*untouched holdout*) pada kategori MVTec AD 2 kedua untuk memvalidasi apakah efek rasio aspek ini konsisten pada kategori objek lainnya.*
> 
> *Demikian presentasi perkembangan penelitian skripsi saya. Saya sangat mengharapkan masukan, kritik, dan arahan dari Bapak/Ibu Dosen Pembimbing, khususnya terkait pemilihan Opsi Kontribusi A atau B agar penulisan naskah Bab 3 dan Bab 4 dapat saya tuntaskan dengan landasan ilmiah yang kuat.*
> 
> *Terima kasih banyak, waktu dan tempat saya kembalikan kepada Bapak/Ibu Pembimbing."*
