# Penilaian kesiapan skripsi

## Tiga keputusan yang berbeda

**Kemajuan awal: siap dipresentasikan.** Bukti memadai untuk menunjukkan implementasi berjalan, protokol normal-only, skor baseline yang benar, dan stress test digital yang memberikan kegagalan menarik. Presentasi perlu mengungkap FPR10/89, ketergantungan kandidat, dan status eksploratori. Angka tinggi tidak perlu disembunyikan, tetapi tidak menjadi pengganti pembahasan metode.

**Proposal: layak bersyarat.** Masalah dan judul harus sesuai dengan estimand digital, model dinyatakan Simplified PatchCore, literature positioning diperbaiki, serta target kontribusi dipilih sebagai karakterisasi empiris. Rencana tidak perlu menjanjikan arsitektur baru. Pembimbing perlu menyepakati apakah studi analitis yang dibatasi sudah memenuhi tuntutan program.

**Kesimpulan akhir: belum siap seperti dokumentasi sekarang.** Klaim dua sebab fundamental, mask foreground, jaminan P95, local defect localization, serta asal bias harus diperbaiki sebelum menjadi pengetahuan yang diajarkan atau dipertahankan. Tidak ada bukti bahwa seluruh angka harus dibatalkan. Skripsi dapat menjadi layak melalui konsolidasi bukti dan revisi ilmiah; eksperimen tambahan tidak otomatis wajib untuk pertanyaan deskriptif.

## Kompetensi dan bukti yang harus dikuasai

| Dimensi | Penilaian | Bukti/perbaikan yang relevan |
|---|---|---|
| Masalah | Bermakna tetapi narasi meluas | Pisahkan ranking, threshold, dan fisika illumination |
| Dataset | Tepat terbatas untuk satu kategori | 1300 citra bukan1300 komponen; tanpa domain IDs |
| Implementasi | Konsisten dan dapat diperiksa | Jelaskan pooling, 1536 dimensi, bank5000, max1NN |
| Teori | Belum konsisten | Stride, greedy bukan optimal, heatmap bukan probabilitas |
| Desain | Paired digital test baik | Test historis sudah dipakai membentuk pertanyaan |
| Statistik | Cukup kaya, perlu interpretasi hati-hati | Quantile uncertainty, IID, multiple testing, bootstrap point |
| Reproduksi | Kuat lokal, terbatas provenance | Dua bank sama; backbone awal tidak tersimpan |
| Interpretasi | Perlu revisi besar | Asosiasi bukan acquisition cause atau shortcut |
| Literatur | Ada landasan, beberapa pembacaan keliru | Bedakan paper/code dan main method/comparator |
| Kontribusi | Layak sebagai studi empiris S1 | Bukan algoritmik atau bukti novelty universal |
| Kelayakan | Lebih baik dengan scope tetap | Tidak melanjutkan mitigasi sebelum pertanyaan jelas |
| Dokumentasi | Kaya artefak, tidak konsisten antarfase | Propagasikan koreksi saat diotorisasi; sejarah tetap disimpan |
| Pertahanan lisan | Dapat dipersiapkan dari bukti | Gunakan dokumen25 tanya-jawab, nyatakan unresolved |

## Materi bimbingan yang disarankan

Tampilkan satu diagram pipeline, satu tabel baseline beserta FPR confidence interval, perbandingan brightness0,60 dan brightness1,40 serta contrast1,30, contoh mask yang gagal mengisolasi objek, dan sensitivitas15 kandidat. Ajukan ruang lingkup studi yang akan dipertahankan, bukan meminta dosen menyetujui klaim kausal yang belum diuji.

Sebelum final, gunakan register findings untuk memastikan koreksi epistemik dan matematis masuk naskah. Penambahan kontrol mekanisme, grouping tervalidasi, atau evaluasi luar hanya diperlukan jika klaim akhir tetap menuntutnya. Reviewer tidak mengotorisasi EXP004 dan tidak menyatakan hasil penilaian ini menggantikan keputusan akademik pembimbing.
