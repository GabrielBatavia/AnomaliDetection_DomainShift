# REKOMENDASI TAHAP PENELITIAN SELANJUTNYA (NEXT STAGE RECOMMENDATION)
**Proyek:** Deteksi Anomali Visual Produk Cor (*Industrial Casting Anomaly Detection*)  
**Tanggal:** 30 November 2026  

---

## 1. Apakah Ketahanan Pencahayaan Merupakan Masalah Riset yang Bermakna untuk Skripsi S1 Ini?

**YA — berdasarkan bukti empiris `EXP002` dan `EXP003`, ketahanan pencahayaan dan stabilitas ambang batas operasional merupakan masalah riset yang bermakna dan terukur.**

Namun, masalah yang sesungguhnya ditemukan oleh data **berbeda dan lebih spesifik** daripada asumsi awal:
- Penelitian awal mengira pencahayaan hanya menurunkan sensitivitas atau akurasi secara simetris.
- Bukti `EXP003` justru memperlihatkan bahwa sensitivitas defek (FNR $\le 0.90\%$) tetap terjaga, sedangkan **kerapuhan terjadi dalam bentuk ledakan laju alarm palsu (*False Positive Rate*) yang sangat asimetris melalui dua mekanisme terpisah**:
  1. **Pergeseran Kalibrasi Ambang Batas Tanpa Penurunan AUROC (*Outcome A*):** Pada peredupan non-saturasi (`brightness_0.60`, `0.75`, `gamma_1.40`), AUROC tetap $>0.996$, tetapi pergeseran skor citra normal ($\Delta = +0.114$ pada `b=0.60`) menaikkan FPR dari $11.24\%$ menjadi $43.82\%$ pada $\tau$ tetap.
  2. **Keruntuhan Diskriminasi Akibat *Highlight Clipping* & Amplifikasi Kontras (*Outcome A + B + C*):** Karena produk normal bawaan dataset lebih terang (`148.95` vs `138.56`, `EXP002`), pencerahan multiplikatif +10% s.d. +40% menyebabkan hingga $38.16\%$ piksel normal jenuh ke batas `1.0`, membuat skor normal melampaui skor defektif dan meruntuhkan AUROC dari $0.99734$ ke $0.42535$ (FPR $100\%$). Penguatan kontras `1.15`–`1.30` memicu efek serupa (FPR $80.9\%$–$100\%$).

---

## 2. Masalah Spesifik yang Harus Ditangani oleh EXP004 (Setelah Persetujuan Pembimbing)

Jika disetujui oleh dosen pembimbing dan peneliti, eksperimen mitigasi **`EXP004`** sebaiknya difokuskan pada pertanyaan ilmiah berikut:

1. **Masalah Target Utama — *Operational Threshold Drift & Contrast/Saturation Sensitivity*:**
   - Mengapa pencerahan *non-clipping* (`gamma_0.70`) dan pengurangan kontras ringan (`contrast_0.85`) tetap tangguh (FPR turun ke $8.99\%$ dan $3.37\%$), sedangkan `brightness_0.60` menaikkan FPR ke $43.82\%$ dan `contrast_1.15` ke $80.90\%$?
   - Menguji metode **normalisasi fotometrik terkontrol** (seperti *intensity z-normalization / mean-variance alignment* atau *masked foreground photometric standardization* vs CLAHE) agar bank memori fitur PatchCore lebih invarian terhadap pergeseran gain dan kontras tanpa menciptakan artefak tekstur berlebih di area latar belakang homogen.
2. **Protokol Anti-Overfitting untuk EXP004 (Wajib Ditetapkan Sebelum Eksperimen):**
   - Karena test set historis 870 citra sudah diinspeksi selama `EXP001`–`EXP003`, **parameter metode mitigasi di `EXP004` (mis. parameter CLAHE atau kalibrasi ulang skala normalisasi) TIDAK BOLEH disetel pada test set 870 citra tersebut**, melainkan harus dikembangkan pada data latih/validasi normal saja (atau melalui skema *nested validation* / uji sensitivitas berbasis kelompok *repeated capture* serta evaluasi eksternal bila tersedia, seperti `Casting-impeller-dataset` setelah verifikasi lisensi).
3. **Uji Sensitivitas Kelompok *Repeated Capture*:**
   - Menjalankan evaluasi sensitivitas terpisah dengan mengelompokkan 63 pasangan kandidat kuat *repeated capture* agar tidak melintasi batas *train* dan *test*, guna mengukur batas ketidakpastian estimasi FPR normal secara konservatif.
