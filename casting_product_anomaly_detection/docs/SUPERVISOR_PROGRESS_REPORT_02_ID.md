# LAPORAN KEMAJUAN RISET 02 UNTUK DOSEN PEMBIMBING (AUDIT002, EXP002, EXP003)
**Topik Sementara Skripsi:** *Analisis Pengaruh Variasi Pencahayaan terhadap Stabilitas Anomaly Score PatchCore pada Deteksi Cacat Visual Komponen Casting Industri*  
**Tanggal Pertemuan:** 30 November 2026  
**Status Fase:** Audit Independen Baseline (`AUDIT002`), Bias Fotometrik (`EXP002`), dan Uji Stres Pencahayaan (`EXP003`) Selesai  

---

## 1. Ringkasan Eksekutif untuk Bimbingan

Setelah baseline awal (`EXP001`) melaporkan AUROC $0.99734$, kami melakukan audit independen (`AUDIT002`) serta dua eksperimen diagnostik lanjutan (`EXP002` dan `EXP003`) untuk menguji ketahanan temuan sebelum melangkah ke perancangan solusi mitigasi.

**Empat Kesimpulan Utama yang Terbukti Secara Empiris:**
1. **Baseline `EXP001` Terverifikasi dan Dapat Direproduksi:** Rekomputasi metrik dari prediksi tersimpan cocok hingga 5 desimal, dan konstruksi ulang bank memori dari nol menghasilkan vektor memori identik (*max diff* $= 0.0$) dengan 0 perubahan prediksi. Namun secara jujur kami mengklasifikasikan model sebagai **Simplified PatchCore** (kapasitas coreset efektif $1{,}395\%$ atau $5.000$ patch, jarak 1-NN $L_2$ tanpa *density reweighting*).
2. **Temuan Keterbatasan Dataset & Lisensi:** Koleksi `casting_512x512` bersih dari duplikat file/piksel eksak, tetapi analisis kemiripan menemukan 15 pasangan kandidat kuat pengambilan ulang (*repeated capture*) antar normal *train* dan *test* (keterbatasan tanpa ID fisik komponen), serta verifikasi API Kaggle menunjukkan lisensi **CC BY-NC-ND 4.0** (*NoDerivatives*).
3. **Adanya Bias Fotometrik Bawaan Dataset (`EXP002`):** Citra normal rata-rata lebih terang $10{,}4$ poin dibanding citra defektif ($148{,}95$ vs $138{,}56$, Cohen's $d = 1{,}186$). Skor kegelapan sederhana saja menghasilkan AUROC $0{,}81925$, tetapi gagal secara operasional (FNR $86{,}68\%$), membuktikan PatchCore tetap bertumpu pada fitur cacat struktural. Selain itu, kontras citra berkorelasi positif dengan skor PatchCore di dalam kelas normal ($r = +0{,}4256$) maupun defektif ($r = +0{,}4139$).
4. **Ketidakstabilan Pencahayaan Asimetris yang Nyata pada PatchCore (`EXP003`):** Pada uji stres berpasangan 15 kondisi terhadap model dan ambang batas tetap ($\tau = 2{,}3677$), ditemukan dua pola kegagalan penting:
   - **Peredupan (`brightness_0.60`):** AUROC tetap $0{,}99623$, namun **alarm palsu (FPR) melonjak $4\times$ lipat** dari $11{,}24\%$ ke **$43{,}82\%$** karena skor produk normal bergeser naik mendekati ambang batas.
   - **Pencerahan Multiplikatif & Kontras Tinggi (`brightness >= 1.10`, `contrast >= 1.15`):** Produk normal yang lebih terang mengalami saturasi *clipping* di nilai maksimal (`255`), sehingga **AUROC runtuh** dari $0{,}99734$ ke **$0{,}87357$** (`b=1.10`) dan **$0{,}42535$** (`b=1.40`) dengan **FPR $100\%$**. Sebaliknya, pencerahan gamma tanpa *clipping* (`gamma_0.70`) dan pengurangan kontras ringan (`contrast_0.85`) tetap stabil (FPR $8{,}99\%$ dan $3{,}37\%$).

---

## 2. Tabel Ringkas Bukti Eksperimen untuk Diskusi Bimbingan

| Eksperimen / Kondisi Kunci | Image AUROC | FPR (%) | FNR (%) | Balanced Acc (%) | Temuan Utama |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `EXP001` Baseline Asli (`reference_1.00`) | 0.99734 | 11.24% | 0.77% | 94.00% | Baseline terverifikasi pada kondisi asli |
| `EXP002` Diagnostik Kecerahan (`-mean`) | 0.81925 | 1.12% | 86.68% | 56.10% | Terbukti ada bias kecerahan bawaan dataset |
| `EXP003` Redup `brightness_0.60` | 0.99623 | **43.82%** | 0.26% | 77.96% | Ranking utuh, tetapi ambang tetap jebol (*Outcome A*) |
| `EXP003` Terang `brightness_1.10` | **0.87357** | **49.44%** | 0.64% | 74.96% | 4.1% piksel normal jenuh, AUROC turun tajam |
| `EXP003` Terang `brightness_1.40` | **0.42535** | **100.00%** | 0.00% | 50.00% | 38.2% piksel normal jenuh, separasi runtuh |
| `EXP003` `gamma_0.70` (terang tanpa *clip*) | 0.99551 | 8.99% | 0.90% | 95.06% | Tanpa saturasi, diskriminasi tetap terjaga |
| `EXP003` `contrast_0.85` / `contrast_1.15` | 0.99842 / 0.95098 | 3.37% / **80.90%** | 0.77% / 0.13% | 97.93% / 59.49% | Amplifikasi kontras memicu lonjakan alarm palsu |

---

## 3. Keputusan yang Memerlukan Arahan Pembimbing

1. **Pengakuan Status Eksploratori & Rencana Uji Konfirmasi:** Karena test set 870 citra sudah diinspeksi pada `EXP001`–`EXP003`, apakah Bapak/Ibu menyetujui bahwa studi mitigasi `EXP004` nanti diuji juga dengan *group-aware sensitivity split* (mengelompokkan 15 kandidat *repeated capture*) atau dievaluasi silang dengan dataset anotasi eksternal (`Casting-impeller-dataset`) sebagai uji konfirmasi independen?
2. **Fokus Mitigasi `EXP004`:** Meminta persetujuan untuk melangkah ke `EXP004` yang membandingkan normalisasi fotometrik tanpa parameter terlatih pada data uji (mis. *standardization* intensitas lokal/global atau CLAHE terbatas) untuk mengatasi pergeseran ambang batas dan sensitivitas kontras yang teramati pada `EXP003`.
