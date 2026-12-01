# Tinjauan teknis implementasi dan reproduktibilitas

Rujuk `FINDINGS_REGISTER.csv` untuk bukti berbaris dan status tindakan. Verifikasi bounded terdapat pada `tests/verify_pipeline.py`; hasilnya pada `evidence/pipeline_fixture_results.json`. Kode historis tidak diubah atau dijalankan sebagai experiment runner.

## Backbone, input, dan state

`src/models/patchcore.py:39` memilih WRN50-2 ImageNet V1 secara eksplisit. Backbone di-eval dan requires_grad=False sebelum ekstraksi. Forward hook disimpan dengan nama layer dan feature dictionary dibersihkan tiap ekstraksi. Flatten `[B,H,W,C]→[B,HW,C]` mempertahankan urutan baris spatial. Layer2 mempunyai 512 kanal dan stride total 8; layer3 1.024 kanal dan stride total 16 pada input 256. Rumus teori H/2^l tidak benar jika l dimaknai label layer2/layer3.

`fit_memory_bank` menggunakan no_grad tetapi tidak memanggil eval sendiri. Konstruktor historis sudah mengeval backbone; jadi ini kelemahan bila API dipanggil setelah `.train()`, bukan bug yang dibuktikan pada EXP001. `predict` mengeval seluruh model. Pemeriksaan buffer aktual enam input menemukan tidak ada perubahan batch-normalization. Forward pass tetap menghitung lapisan setelah layer3 sampai classifier; ini pemborosan komputasi, bukan bukti kontaminasi fitur sebelumnya.

`src/dataset/dataset.py:27` melakukan PIL bilinear resize langsung 512→256, tanpa crop; rasio aspek tidak berubah karena citra persegi. ToTensor mengubah uint8 ke [0,1], kemudian normalisasi ImageNet per kanal. Data aslinya RGB dengan nilai R=G=B; convert('L') menghasilkan grayscale yang sama. Setelah normalisasi, ketiga kanal **tidak** identik: z_c=(I−mu_c)/sigma_c. Ini preprocessing pretrained yang sah, tetapi tidak menciptakan informasi warna dan tidak menjamin invariansi brightness. Perubahan ΔI diteruskan sebagai ΔI/sigma_c dan kemudian melalui aktivasi CNN nonlinear. Hubungan dengan ketahanan hanya hipotesis sampai respons internal diisolasi.

PIL bilinear mempunyai perilaku downsampling/antialias yang berbeda dari tensor atau OpenCV interpolation. Identity diuji pada piksel dan tensor, bukan hanya AUROC; seluruh 24 pemeriksaan lolos. Transformasi nonidentitas diklip di float32, dibulatkan oleh `np.round` ke grid uint8, kemudian di-resize. Dengan demikian evaluasi berlaku untuk transformasi **plus kuantisasi**. Ia tidak identik dengan mengubah intensitas kontinu langsung pada tensor 256.

## Deskriptor dan pembanding PatchCore

Lokal: layer3 diinterpolasi dahulu ke 32×32, concatenate dengan layer2, lalu AvgPool2d 3×3 stride1 padding1. Default count_include_pad=True memberi kontribusi nol di tepi. Hasil deskriptor 1.536 dimensi adalah kode yang benar-benar digunakan; random projection 128 hanya untuk pemilihan coreset, bukan ruang nearest-neighbor akhir.

Paper memperkenalkan fitur lokal dan reweighting image score. Repositori resmi yang diarsipkan melakukan unfold per layer, interpolasi representasi patch, `MeanMapper` dan `Aggregator` berbasis adaptive_avg_pool1d. Ini bukan operator yang sama dengan average spasial per kanal lokal. Fixture urutan operator pada array ramp menunjukkan hasil berbeda bahkan di interior. Karena statistik kanal/deskriptor menentukan geometri Euclidean, perbedaan ini dapat memengaruhi failure response. Ukuran efeknya pada data nyata belum diukur dan tidak ditebak.

Kode resmi default memakai exact FAISS `IndexFlatL2`/GPU counterpart, sedangkan cabang approximate terpisah juga tersedia. Output FAISS adalah squared L2; lokal `torch.cdist(p=2)` menghasilkan L2. Untuk maksimum 1-NN, transformasi kuadrat yang monoton mempertahankan ranking jika fitur sama, tetapi mengubah skala, threshold, dan smoothing map; pengaruh numeric dibedakan dari pengaruh feature construction. Jalur default source resmi yang diakses tidak menerapkan softmax reweighting paper. Maka audit lama terlalu menyederhanakan perbandingan official paper versus official code. [Paper](https://arxiv.org/html/2106.08265v2), [kode model](https://github.com/amazon-science/patchcore-inspection/blob/main/src/patchcore/patchcore.py), [kode common](https://github.com/amazon-science/patchcore-inspection/blob/main/src/patchcore/common.py).

Nama yang dapat dipertahankan: **Simplified PatchCore, didefinisikan sebagai detektor memori fitur multiskala dengan pooling lokal, greedy coreset Gaussian-projected, dan maximum 1-NN L2**. “PatchCore-inspired” juga akurat, tetapi tidak wajib mengganti nama jika rincian ini jelas. Bukan reproduksi numerik makalah atau repository.

## Coreset

`patchcore.py:125` memprioritaskan target_capacity positif; 5.000/358.400=1,395089%. Rasio 0,1 tersimpan tetapi tidak dipakai untuk memilih ukuran. Inisialisasi acak memakai Torch RNG perangkat setelah proyeksi Gaussian; mengganti CPU/GPU dapat mengubah proyeksi dan seed index walaupun seed sama. Jarak minimum diperbarui dengan minimum(elementwise) yang benar. Fixture kecil menghasilkan farthest-first yang cocok dengan oracle independen.

Algoritme ini heuristic k-center di ruang proyeksi. Tidak ada bukti optimal global atau jaminan seluruh convex hull. Proyeksi 128 tidak disertai epsilon/probability guarantee khusus populasi ini. Farthest-first bukan pemodelan densitas: kasus nominal yang jarang dapat dipilih untuk cakupan. Tidak ada pengecualian indeks terpilih; pada fitur identik residual distance nol, indeks sama dapat dipilih lagi. Fixture mengonfirmasi batas ini; **bank historis memiliki 5.000 vektor unik**, sehingga jangan menuduh degeneracy terjadi di baseline.

## Jarak, maksimum, dan peta

`cdist` memberi matriks query×bank; min axis1 benar, cat dan reshape benar. Pemeriksaan 40 query nyata dibanding float64 direct tanpa matrix-multiplication approximation berbeda maksimum 4,47×10⁻⁶. Membandingkan chunk score pada enam citra menghasilkan selisih nol dalam pemeriksaan ini. Inferensi batch enam citra berbeda maksimum 0,00042423 dari CSV lima desimal, lebih besar daripada klaim reproduksi identik lintas batch; seluruhnya kecil dibanding perubahan utama. Bukti ini mendukung ekuivalensi numerik terbatas, bukan bitwise invariance CPU/GPU/batch. CPU inference penuh tidak dijalankan; tidak ada jaminan lintas perangkat.

Maximum pooling peka pada satu patch dan lokasi maksimum bisa berubah. Itu merupakan sifat definisi detector, bukan jaminan menemukan satu cacat fatal. Feature receptive field juga lebih luas daripada satu piksel/patch input. Raw grid 32×32 di-upsample ke **resolusi input 256**, bukan resolusi sumber 512; Gaussian scipy sigma4 memakai boundary reflect default. Smoothing tidak memengaruhi image score. Akibatnya maksimum heatmap halus bisa lebih kecil daripada threshold citra meskipun keputusan positif. Warna bukan probabilitas dan tau citra bukan tau piksel.

EXP001 menormalisasi map per citra; hasil itu tidak layak dibandingkan absolut lintas citra. AUDIT002 menggunakan satu skala validasi [1,17;3,79], merupakan perbaikan nyata. Batas atas tetap mengklip map berat dan bukan pixel calibration. Skala diturunkan ulang pada tahap audit sesudah hasil awal test telah diketahui; source memilih sebelum test pass audit, bukan bukti pra-registrasi yang menghapus pengetahuan historis. Tanpa mask cacat ground truth, konsistensi visual tidak setara localization validation.

## Checkpoint dan provenance

Checkpoint awal menyimpan bank dan metadata dasar, bukan backbone state/hash, target_capacity, proyeksi aktual, atau selected indices. `load_checkpoint:255` mengubah atribut arsitektur/layers tanpa merekonstruksi backbone/hook, sehingga API tidak aman untuk checkpoint yang berbeda dari constructor. Ini tidak terbukti mencemari run yang cocok WRN layer2/layer3.

ReproB menambah hash source/split/config dan bank. Reviewer menghitung kembali hash aktual dan membandingkan tensor aktual, bukan sekadar percaya metadata. Semua cocok. Namun `verify_checkpoint_provenance:100` hanya menguji lima field; digest bank tidak dihitung ulang, hash source/data/backbone tidak diverifikasi, dan load biasa tidak memanggil guard. Fixture satu elemen bank yang diubah tetap diterima sebagai verified. Istilah “complete cryptographic provenance” karenanya terlalu luas. Pencatatan metadata dan penegakan integritas berbeda.

ReproA membandingkan array berdasarkan urutan, bukan join ID; reviewer memeriksa kembali label/ID dan alignment pada CSV yang ada. ReproB dalam source tidak memakai checkpoint bank untuk fit, lalu melakukan `torch.equal` serta max absolute difference yang benar. Dua bank tersimpan memang identik. Ini mendukung reproduktibilitas konfigurasi lokal, tidak memverifikasi correctness algoritme, independence fisik, atau generalisasi.

## Prioritas tindakan yang diusulkan

Sebelum bimbingan: perbaiki penjelasan feature construction, jenis model, arti foreground dan map. Sebelum naskah akhir: pisahkan teori paper dari kode, cantumkan batas numerik dan provenance. Sebelum penggunaan checkpoint di eksperimen masa depan: usulkan loader yang memvalidasi seluruh parameter dan state; **jangan mengubah checkpoint historis**. Tidak ada kebutuhan teknis terkonfirmasi untuk mengganti model guna memahami hasil yang sudah ada.
