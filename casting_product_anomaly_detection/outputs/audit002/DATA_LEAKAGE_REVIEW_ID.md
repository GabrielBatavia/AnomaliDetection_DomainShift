# TINJAUAN AUDIT KEAMANAN DATA & KANDIDAT NEAR-DUPLICATE (AUDIT002)
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Koleksi Diaudit:** `casting_512x512` (1.300 citra: 519 `ok_front`, 781 `def_front`)  
**Split Diaudit:** Train (350 normal), Validation (80 normal), Test (89 normal + 781 defek)  
**Artefak Data Terkait:** [near_duplicate_review.csv](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/near_duplicate_review.csv), [near_duplicate_summary.json](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/near_duplicate_summary.json)  

---

## 1. Ringkasan Eksekutif & Koreksi Klaim Sebelumnya

Pada laporan terdahulu, ketidakberadaan duplikat file biner sempat disimpulkan secara berlebihan sebagai jaminan tidak adanya kebocoran data (*zero data leakage*). Dalam audit independen `AUDIT002` ini, kami menerapkan formulasi ilmiah yang akurat:
> **Tidak terdeteksi kebocoran duplikat eksak (*no detected exact-duplicate leakage*)** pada level file (SHA-256) maupun array piksel ter-decode di koleksi `casting_512x512`. Namun demikian, **independensi antar-komponen fisik tidak dapat dibuktikan secara konklusif** karena dataset asli tidak menyediakan nomor seri fisik (*physical component IDs*).

---

## 2. Verifikasi Independen Kandidat Perceptual Hash (pHash)

Pemindaian ulang terhadap seluruh $\binom{1.300}{2} = 844.350$ pasangan citra menggunakan *64-bit DCT perceptual hash* dengan ambang batas jarak Hamming $d_H \le 4$ mengonfirmasi secara tepat angka berikut:

| Kategori Pasangan Kandidat ($d_H \le 4$) | Jumlah Terverifikasi | Persentase dari 844.350 Pasangan |
| :--- | :---: | :---: |
| **Total Kandidat pHash ($d_H \le 4$)** | **772** | $0.0914\%$ |
| **Kandidat Lintas Split (*Cross-Split*)** | **310** | $0.0367\%$ |
| **Kandidat Lintas Train ke Test (*Train-to-Test*)** | **148** | $0.0175\%$ |
| **Kandidat Lintas Label (*Cross-Label*, `ok` vs `def`)** | **50** | $0.0059\%$ |

---

## 3. Evaluasi Multi-Metrik & Klasifikasi Pasangan Kandidat

Untuk membedakan antara kemiripan desain geometris impeller standar dan potensi pengambilan gambar berulang atas komponen fisik yang sama, setiap dari 772 pasangan dievaluasi menggunakan empat metrik pelengkap:
1. Jarak Hamming pHash ($d_H$).
2. *Pixel Mean Absolute Error* pada resolusi $256 \times 256$ ($\text{MAE}_{256}$).
3. *Structural Similarity Index* pada orientasi asli ($\text{SSIM}_0$) serta *Alignment-Aware Rotational SSIM* terbaik pada rotasi kelipatan $15^\circ$ ($\text{Rot-SSIM}$).
4. Kesamaan kosinus vektor fitur global *WideResNet50-2* ($\cos_{\text{WRN}}$).

Hasil klasifikasi terstruktur atas seluruh 772 pasangan (dan khususnya 148 pasangan *train-to-test*):

| Klasifikasi Audit | Seluruh Kandidat (n=772) | Khusus *Train-to-Test* (n=148) |
| :--- | :---: | :---: |
| **Confirmed exact duplicate** (SHA-256 / piksel identik) | **0** | **0** |
| **Strong candidate for repeated capture of the same component** ($\text{SSIM} \ge 0.85$ atau $\text{MAE} \le 8.0$ & $\cos \ge 0.96$) | **63** | **15** |
| **Ambiguous** ($\text{SSIM} \ge 0.72$ & $\cos \ge 0.93$) | **140** | **26** |
| **Similar geometry but apparently distinct component** | **519** | **73** |
| **Cross-label contradiction requiring review** (`ok_front` vs `def_front`) | **50** | **34** |

---

## 4. Temuan Inspeksi Visual Lembar Kontak

### 4.1 Analisis 50 Kandidat Lintas-Label (`ok_front` vs `def_front`)
Berdasarkan inspeksi visual terhadap [contact_sheet_cross_label_top12.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/near_duplicate_contact_sheets/contact_sheet_cross_label_top12.png):
- Nilai $\text{Rot-SSIM}$ tertinggi di antara seluruh 50 pasangan lintas-label hanya mencapai **$0.7554$** dengan $\text{MAE}_{256}$ berkisar antara **$13.998$ hingga $33.512$**.
- Bahkan dua pasangan lintas-label dengan $d_H = 0$ (`cast_ok_0_5588` vs `cast_def_0_7474` dan `cast_ok_0_9270` vs `cast_def_0_7474`) memiliki $\text{SSIM} \le 0.648$ dan $\text{MAE} > 20.3$.
- Secara visual, citra berlabel `def_front` pada pasangan tersebut menampilkan cacat nyata (lubang *pinhole*, gompal tepi, atau sirip *burr*) serta orientasi bilah internal yang berbeda.
- **Kesimpulan Lintas-Label:** 50 pasangan lintas-label tersebut **bukan** kontradiksi label atas file yang sama, melainkan kolisi pHash berfrekuensi rendah akibat kesamaan bentuk lingkaran komponen impeller standar.

### 4.2 Analisis 15 Kandidat Kuat Pengambilan Berulang Lintas *Train-to-Test*
Berdasarkan inspeksi visual terhadap [contact_sheet_train_test_top12.png](file:///F:/SkripsiIndo/casting_product_anomaly_detection/outputs/audit002/near_duplicate_contact_sheets/contact_sheet_train_test_top12.png):
- Pasangan teratas seperti `cast_ok_0_4691` (Train Normal) dan `cast_ok_0_5191` (Test Normal) menunjukkan kemiripan sangat tinggi ($\text{SSIM}_0 = 0.9405$, $\text{MAE}_{256} = 2.483$, $\cos_{\text{WRN}} = 0.9976$, $d_H = 2$), diikuti `cast_ok_0_9464` vs `cast_ok_0_2241` ($\text{SSIM}_0 = 0.8776$, $\text{MAE} = 4.547$).
- Peta selisih absolut (*Abs Diff*) menunjukkan pergeseran konsentris tipis pada posisi tepi/lingkaran dan tekstur permukaan hampir identik.
- **Keterbatasan Fundamental:** Tanpa pengenal nomor seri fisik komponen dari pabrik asal (*Pilot Technocast*), kita tidak dapat memastikan apakah pasangan ini merupakan **pengambilan gambar berulang atas satu unit impeller fisik yang sama** (*repeated capture*) atau dua komponen hasil bubut/cetakan identik pada *jig* kamera yang sama.

---

## 5. Implikasi Ilmiah & Rekomendasi Konservatif

1. **Split Utama Dipertahankan:** Sesuai aturan proyek, kita **tidak** mengubah split `EXP001` secara diam-diam agar perbandingan historis tetap konsisten.
2. **Dampak Potensial pada Evaluasi:** Karena seluruh 15 kandidat kuat *train-to-test* bersifat *normal-to-normal* (hanya melibatkan 89 citra normal uji), keberadaan pengambilan berulang berpotensi memperkecil varians normal uji atau sedikit memperbaiki estimasi spesifisitas normal, meskipun tidak membocorkan informasi cacat.
3. **Usulan Uji Sensitivitas (Menunggu Persetujuan):** Apabila penelitian berlanjut ke fase konfirmasi independen, direkomendasikan eksperimen sensitivitas berbasis kelompok (*group-aware sensitivity split*) dengan menempatkan seluruh 63 pasangan *strong candidate* ke dalam grup terikat sehingga tidak melintasi batas *train* dan *test*.
