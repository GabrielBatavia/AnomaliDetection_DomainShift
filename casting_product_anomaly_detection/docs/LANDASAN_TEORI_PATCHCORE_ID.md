# LANDASAN TEORI ILMIAH: DETEKSI ANOMALI PRODUK CASTING DENGAN PATCHCORE
**Mata Kuliah / Tugas Akhir:** Skripsi Sarjana S1 Informatika / Teknik Komputer  
**Topik Penelitian:** Industrial Computer Vision, Visual Anomaly Detection, Domain Robustness  
**Penulis:** Tim Peneliti Skripsi S1  
**Tanggal:** 30 November 2026  

---

## 1. Inspeksi Visual Otomatis pada Industri Manufaktur (*Industrial Visual Inspection*)

Dalam paradigma industri manufaktur modern (*Smart Manufacturing* / Industri 4.0), jaminan mutu (*Quality Assurance* - QA) komponen mekanis berpresisi tinggi memegang peranan krusial. Inspeksi visual tradisional yang bertumpu pada operator manusia memiliki keterbatasan fundamental: kelelahan sensorik (*visual fatigue*), subjektivitas penilai, ketidakkonsistenan antar-operator, serta keterbatasan kecepatan lini produksi massal.

Oleh karena itu, sistem inspeksi visual otomatis (*Automated Optical Inspection* - AOI) berbasis *computer vision* dan *deep learning* dikembangkan untuk mendeteksi deviasi mikroskopis maupun makroskopis pada permukaan komponen mekanik secara *real-time*, objektif, dan deterministik.

---

## 2. Karakteristik Cacat Cor (*Industrial Casting Defects*) pada Impeller Pompa Celup

Objek uji dalam penelitian ini adalah **impeller pompa celup** (*submersible pump impeller*), komponen hidrolik berputar yang diproduksi melalui proses pengecoran logam (*metal casting*, baik *die casting* maupun *sand casting*).

Proses pengecoran logam rentan terhadap ketidaksempurnaan metalurgi dan termodinamika pendinginan:
1. **Blowholes & Gas Porosity:** Rongga udara atau gas yang terperangkap di dalam cairan logam saat pembekuan, meninggalkan lubang halus (*pinholes*) atau rongga permukaan.
2. **Shrinkage Cavities:** Penyusutan volume logam yang tidak merata saat transisi fase cair ke padat, memicu ceruk permukaan atau retakan mikro (*micro-cracks*).
3. **Burrs & Flash:** Kelebihan logam cair yang merembes keluar melalui celah cetakan (*parting line*) dan membeku sebagai sirip tajam yang tidak diinginkan.
4. **Vane Deformity / Chipping:** Gompal, retak, atau distorsi geometri pada bilah (*vanes*) impeller yang berakibat fatal pada dinamika aliran fluida dan memicu kavitasi destruktif saat dioperasikan.

Karakteristik visual cacat cor sering kali sangat terlokalisasi, berdimensi kecil (skala beberapa piksel), dan tertanam di atas tekstur logam yang memiliki kekasaran permukaan (*surface roughness*) inheren.

---

## 3. Klasifikasi Terawasi (*Supervised Classification*) versus Deteksi Anomali (*Anomaly Detection*)

Secara metodologis, terdapat dikotomi tajam antara klasifikasi terawasi dan deteksi anomali:

### 3.1 Keterbatasan Klasifikasi Terawasi (*Supervised Binary Classification*)
Pendekatan klasifikasi biner konvensional membutuhkan distribusi sampel berlabel untuk kedua kelas: kelas normal ($y=0$) dan kelas defek ($y=1$). Pada lingkungan industri riil, pendekatan ini menghadapi kegagalan mendasar:
- **Kelangkaan Sampel Defek (*Extreme Class Imbalance*):** Lini produksi modern memiliki tingkat cacat sangat rendah ($<1\%$). Mengumpulkan ribuan citra defek membutuhkan waktu dan biaya yang prohibitif.
- **Asumsi Dunia Tertutup (*Closed-World Assumption*):** Pengklasifikasi biner hanya dapat mengenali bentuk cacat yang pernah dilihat saat pelatihan. Bentuk cacat baru (*unseen defect types*) berisiko tinggi diklasifikasikan secara keliru sebagai produk normal (*false negatives*).

### 3.2 Keunggulan Deteksi Anomali Tanpa Supervisi (*Unsupervised Anomaly Detection*)
Deteksi anomali memformulasikan inspeksi kualitas sebagai permasalahan **pembelajaran satu kelas (*one-class learning*)** atau estimasi kebaruan (*novelty detection*). Model hanya mempelajari manifold geometri data nominal ($y=0$). Setiap observasi yang menyimpang secara signifikan dari distribusi representasi nominal secara otomatis diidentifikasi sebagai anomali, tanpa perlu mendefinisikan seluruh kemungkinan variasi cacat di muka.

---

## 4. Pembelajaran Berbasis Sampel Normal Murni (*Normal-Only Learning Protocol*)

Protokol ilmiah *normal-only learning* menuntut pemisahan absolut pada tahap pelatihan:
$$\mathcal{D}_{\text{train}} = \{ x_i \in \mathcal{X} \mid y_i = 0 \}_{i=1}^{N_{\text{train}}}$$
Di mana:
- Seluruh citra dalam himpunan latih $\mathcal{D}_{\text{train}}$ berlabel murni normal ($ok\_front$).
- **Haram menyertakan citra cacat** ($def\_front$) ke dalam pembentukan bank representasi maupun penyesuaian bobot jaringan.
- Ambang batas keputusan ($\tau$) tidak boleh disentuh oleh citra uji (*test set*), melainkan harus dikalibrasi secara eksklusif menggunakan himpunan validasi normal $\mathcal{D}_{\text{val}}$.

---

## 5. Ekstraksi Representasi Fitur Konvolusional (*CNN Feature Extraction*)

Jaringan Saraf Tiruan Konvolusional (*Convolutional Neural Networks* - CNN) yang dipra-latih pada dataset skala besar (ImageNet-1K) bertindak sebagai ekstraktor deskriptor visual yang luar biasa tangguh. Lapisan-lapisan konvolusional awal menangkap fitur primitif (tepi, gradien, tekstur mikro), sedangkan lapisan-lapisan tengah dan akhir menangkap struktur spasial semantik tingkat tinggi.

Diberikan sebuah citra masukan $x \in \mathbb{R}^{H \times W \times C}$, jaringan backbone $\phi$ memetakan citra menjadi kumpulan peta aktivasi fitur (*feature map*) pada kedalaman lapisan konvolusi $l$:
$$\phi_l(x) \in \mathbb{R}^{H_l \times W_l \times C_l}$$
Di mana $H_l = \frac{H}{2^l}$, $W_l = \frac{W}{2^l}$, dan $C_l$ adalah jumlah kanal fitur pada lapisan $l$.

---

## 6. Backbone Neural Network Pra-Latih (*Pretrained Wide-ResNet-50-2*)

Arsitektur PatchCore secara resmi mengadopsi **Wide-ResNet-50-2** (*Zagoruyko & Komodakis, 2016*) sebagai *feature extractor*:
- **Alasan Pemilihan Wide-ResNet:** Menggandakan lebar kanal (*channel width factor* $k=2$) pada blok residual menghasilkan kapasitas representasi fitur yang jauh lebih kaya dibandingkan ResNet-50 standar tanpa perlu menambah kedalaman jaringan (*depth*), sehingga mengurangi degradasi gradien dan degradasi resolusi spasial.
- **Pemanfaatan Bobot ImageNet:** Pengetahuan generik tentang tekstur permukaan benda padat, kontur geometris, dan reflektansi cahaya telah terkristalisasi di dalam bobot konvolusi, sehingga tidak memerlukan *fine-tuning* terawasi pada target domain.

---

## 7. Representasi Fitur Patch Lokal Multiskala (*Local Patch-Level Representations*)

Fitur piksel individual pada lapisan dalam kehilangan resolusi spasial, sementara fitur lapisan awal terlalu lokal dan rentan *noise*. PatchCore menyelesaikan dilema ini melalui **agregasi patch tetangga (*neighborhood patch aggregation*)** pada lapisan menengah `layer2` dan `layer3`:

1. Ekstraksi fitur dari lapisan konvolusi $l \in \{2, 3\}$.
2. Untuk menyelaraskan resolusi spasial antar lapisan, peta aktivasi dari lapisan yang lebih dalam di-interpolasi secara bilinear agar memiliki dimensi spasial yang sama dengan lapisan yang lebih dangkal:
   $$\tilde{\phi}_3(x) = \text{BilinearResize}(\phi_3(x), \text{size}=(H_2, W_2))$$
3. Penggabungan representasi (*concatenation*) menghasilkan peta fitur multiskala berdimensi kanal $C_{\text{total}} = C_2 + C_3 = 512 + 1024 = 1536$:
   $$\Phi(x) = [\phi_2(x) \mathbin{\Vert} \tilde{\phi}_3(x)] \in \mathbb{R}^{H_2 \times W_2 \times 1536}$$
4. Untuk setiap lokasi spasial $(h, w)$, sebuah fitur patch lokal $p_{(h,w)}$ diekstraksi menggunakan operasi *Adaptive Average Pooling* pada jendela ketetanggaan berukuran $p_s \times p_s$ (default $3 \times 3$):
   $$m(h, w) = \text{AvgPool}_{3\times 3}(\Phi(x))_{(h, w)} \in \mathbb{R}^{1536}$$

Himpunan seluruh patch dari sebuah citra normal $x_i$ didefinisikan sebagai:
$$\mathcal{P}(x_i) = \{ m_i(h, w) \mid h \in \{1, \dots, H_2\}, w \in \{1, \dots, W_2\} \}$$

---

## 8. Pembentukan Bank Memori PatchCore (*PatchCore Memory Bank*)

Bank memori nominal lengkap $\mathcal{M}_{\text{full}}$ dibangun dengan menggabungkan seluruh fitur patch dari seluruh citra pelatihan normal $\mathcal{D}_{\text{train}}$:
$$\mathcal{M}_{\text{full}} = \bigcup_{x_i \in \mathcal{D}_{\text{train}}} \mathcal{P}(x_i)$$

Jika terdapat $N_{\text{train}} = 350$ citra latih, dengan resolusi input $256 \times 256$, grid fitur spasial `layer2` memiliki dimensi $32 \times 32 = 1.024$ patch per citra.
Jumlah total patch dalam bank memori mentah adalah:
$$|\mathcal{M}_{\text{full}}| = 350 \times 1.024 = 358.400 \text{ vektor fitur} \in \mathbb{R}^{1536}$$

Penyimpanan dan pencarian *nearest neighbor* terhadap $358.400$ vektor fitur berdimensi $1.536$ pada setiap citra uji menimbulkan beban komputasi dan memori yang sangat tinggi saat inferensi.

---

## 9. Subsampling Coreset Greedy Minimax (*Minimax Greedy Coreset Subsampling*)

Untuk mereduksi redundansi representasi tanpa mengorbankan cakupan geometris ruang fitur nominal, PatchCore menerapkan algoritma **Greedy Minimax Coreset Subsampling**.

Tujuannya adalah menemukan subset $\mathcal{M}_{\text{core}} \subset \mathcal{M}_{\text{full}}$ dengan ukuran tereduksi $|\mathcal{M}_{\text{core}}| = \lceil \gamma \cdot |\mathcal{M}_{\text{full}}| \rceil$ (di mana rasio subsampling $\gamma = 0.1$, mereduksi $90\%$ data) yang meminimalkan jarak maksimum dari sembarang titik di $\mathcal{M}_{\text{full}}$ ke titik terdekat di $\mathcal{M}_{\text{core}}$ (*minimax facility location objective*):
$$\mathcal{M}_{\text{core}} = \arg \min_{\mathcal{S} \subset \mathcal{M}_{\text{full}}, |\mathcal{S}|=K} \max_{m \in \mathcal{M}_{\text{full}}} \min_{s \in \mathcal{S}} \| m - s \|_2$$

### Prosedur Iteratif Algoritma Greedy:
1. Inisialisasi $\mathcal{M}_{\text{core}} = \{ m_1 \}$, di mana $m_1$ dipilih secara acak (dengan seed tetap 42) dari $\mathcal{M}_{\text{full}}$.
2. Pada setiap langkah iterasi $k \in \{2, \dots, K\}$:
   $$m^* = \arg \max_{m \in \mathcal{M}_{\text{full}} \setminus \mathcal{M}_{\text{core}}} \left( \min_{s \in \mathcal{M}_{\text{core}}} \| m - s \|_2 \right)$$
   Tambahkan $m^*$ ke dalam $\mathcal{M}_{\text{core}}$:
   $$\mathcal{M}_{\text{core}} \leftarrow \mathcal{M}_{\text{core}} \cup \{ m^* \}$$
3. Berhenti saat $|\mathcal{M}_{\text{core}}| = K$.

Prosedur ini menjamin bahwa seluruh sudut dan permukaan batas (*convex hull*) dari distribusi fitur normal terwakili secara optimal dalam ruang kompak.

---

## 10. Metrik Jarak Nearest-Neighbor dan Pembobotan Densitas Lokal

Diberikan sebuah citra uji $x^*$, ekstraksi fitur patch menghasilkan himpunan $\mathcal{P}(x^*)$.
Untuk setiap patch uji $p \in \mathcal{P}(x^*)$, jarak terdekat ke bank memori nominal dihitung menggunakan jarak Euclidean ($L_2$ norm):
$$s^*(p) = \min_{m \in \mathcal{M}_{\text{core}}} \| p - m \|_2$$
Dan tetangga terdekatnya dinotasikan sebagai $m^* = \arg \min_{m \in \mathcal{M}_{\text{core}}} \| p - m \|_2$.

### Pembobotan Densitas Lokal (*Local Density Reweighting*):
PatchCore memperhitungkan bahwa titik-titik di area ruang fitur yang renggang memiliki ketidakpastian jarak yang lebih tinggi. Skor anomali disesuaikan dengan mempertimbangkan $b$ tetangga terdekat dari $m^*$ di dalam $\mathcal{M}_{\text{core}}$ (default $b=9$):
$$w = 1 - \frac{\exp(\| p - m^* \|_2)}{\sum_{j=1}^{b} \exp(\| p - m_j \|_2)}$$
Skor patch berbobot adalah:
$$s(p) = w \cdot s^*(p)$$

Jika implementasi inferensi menggunakan jarak $L_2$ murni tanpa bobot softmax, nilai tersebut merupakan aproksimasi $s^*(p)$, yang wajib didokumentasikan secara transparan.

---

## 11. Penetapan Skor Anomali Tingkat Citra (*Image-Level Anomaly Scoring*)

Skor anomali keseluruhan untuk citra uji $x^*$ ditentukan oleh nilai maksimum dari skor patch di seluruh lokasi spasial:
$$S(x^*) = \max_{p \in \mathcal{P}(x^*)} s(p)$$

Logika perumusan ini sangat solid untuk industri: jika terdapat satu saja patch permukaan yang mengalami cacat fatal (misal sebuah lubang *pinhole* atau retakan bilah), skor patch tersebut akan melonjak tinggi, sehingga seluruh komponen dinyatakan sebagai produk cacat (*defective*), meskipun bagian impeller lainnya normal.

---

## 12. Lokalisasi Anomali dan Peta Panas 2D (*Anomaly Localization & Heatmaps*)

Selain skor tingkat citra, PatchCore menghasilkan peta anomali piksel 2D untuk mengarahkan perhatian operator pada area cacat:
1. Setiap lokasi grid $(h, w)$ pada resolusi $H_2 \times W_2$ memiliki skor patch $s(p_{(h, w)})$.
2. Matriks skor 2D ini diinterpolasi secara bilinear (*Bilinear Upsampling*) hingga mencapai resolusi citra asli $H \times W$.
3. Operasi penghalusan Gaussian (*Gaussian Smoothing Filter*) dengan kernel $\sigma = 4$ diaplikasikan untuk menghasilkan peta probabilitas anomali spasial yang kontinu:
   $$\mathcal{A}(x^*)(i, j) = \text{GaussianBlur}(\text{BilinearUpsample}(S_{\text{patch}}))_{(i, j)}$$
4. Nilai peta anomali dinormalisasi ke rentang $[0, 1]$ dan dipetakan ke dalam skema warna (*colormap*, misal `jet` atau `inferno`) untuk menghasilkan representasi visual *heatmap overlay*.

---

## 13. Ambang Batas Keputusan (*Decision Threshold Calibration Protocol*)

Untuk mengonversi skor anomali kontinu $S(x^*)$ menjadi keputusan biner operasional:
$$\hat{y}(x^*) = \begin{cases} 1 \ (\text{Defective}), & \text{jika } S(x^*) \ge \tau \\ 0 \ (\text{Normal}), & \text{jika } S(x^*) < \tau \end{cases}$$

### Protokol Kalibrasi Validasi Persentil ke-95:
- Nilai ambang batas $\tau$ ditentukan secara murni dari distribusi skor himpunan validasi normal $\mathcal{D}_{\text{val}}$:
  $$\tau = \text{Percentile}_{95}(\{ S(x_v) \mid x_v \in \mathcal{D}_{\text{val}} \})$$
- **Integritas Metodologis:**
  - $\tau$ **TIDAK BOLEH** dihitung dengan mengoptimalkan F1-score pada data uji (*test set*).
  - Penentuan threshold via F1 maksimal pada data uji merupakan bentuk kebocoran label data (*data leakage / post-hoc test peeking*) yang tidak realistis untuk aplikasi industri nyata, di mana citra cacat masa depan tidak pernah tersedia saat sistem dipasang di lini produksi.
  - Penggunaan persentil ke-95 pada data normal menjamin secara teoritis bahwa sistem mentoleransi laju alarm palsu nominal (*False Positive Rate*) sekitar $5\%$ pada kondisi data normal unseen.

---

## 14. Analisis Kerentanan terhadap Pergeseran Domain (*Domain Shift & Illumination*)

Meskipun PatchCore sangat akurat pada kondisi statis, arsitektur berbasis ekstraksi fitur CNN memiliki kerentanan inheren terhadap **pergeseran pencahayaan (*illumination shift*)**:
1. **Pergeseran Magnitudo Fitur:** Perubahan intensitas pencahayaan (penerangan redup atau pantulan terang berlebih pada logam cor) memodulasi nilai aktivasi konvolusi secara non-linear.
2. **Inflasi Jarak Fitur:** Fitur dari produk normal yang terpapar pencahayaan berbeda akan bergeser menjauhi manifold nominal di bank memori $\mathcal{M}_{\text{core}}$, memicu lonjakan jarak $L_2$ buatan.
3. **Ledakan Alarm Palsu (*False Positive Inflation*):** Produk normal pada kondisi pencahayaan baru akan menghasilkan skor anomali melampaui ambang batas $\tau$, menyebabkan sistem menolak produk baik secara massal.

Pemahaman teoritis inilah yang mendasari pentingnya menetapkan **baseline yang kokoh dan murni pada data asli tanpa modifikasi** sebelum melangkah ke eksperimen simulasi pergeseran pencahayaan di masa mendatang.
