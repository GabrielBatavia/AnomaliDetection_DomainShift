# Review ilmiah independen

Dimulai 30 November, selesai 1 Desember 2026 (Asia/Taipei). Scope berhenti pada EXP003. Tidak ada pengembangan, fitting bank baru, perubahan data/split/model, atau EXP004.

Mulai dari [laporan utama](reports/INDEPENDENT_SCIENTIFIC_REVIEW_ID.md). Angka baseline benar, tetapi klaim mekanisme clipping, acquisition bias, lokalisasi fisik dan generalisasi pencahayaan belum ditetapkan. Proposal layak bersyarat sebagai studi diagnostik eksploratori; kesimpulan akhir belum siap sebagaimana dokumentasi sekarang.

## Dokumen

- [Tinjauan teknis](reports/TECHNICAL_REVIEW_ID.md)
- [Tinjauan metodologi dan statistik](reports/METHODOLOGICAL_REVIEW_ID.md)
- [Wawasan tambahan](reports/SCIENTIFIC_INSIGHTS_ID.md)
- [Literatur dan kontribusi](reports/RESEARCH_GAP_REVIEW_ID.md)
- [25 pertanyaan dan jawaban](reports/REVIEWER_QUESTIONS_AND_ANSWERS_ID.md)
- [Kesiapan skripsi](reports/THESIS_READINESS_ASSESSMENT_ID.md)
- [Matriks 60 klaim/proposisi](reports/CLAIM_VERIFICATION_MATRIX.csv)
- [Register 40 temuan, termasuk lima kekuatan](reports/FINDINGS_REGISTER.csv)
- [Log eksekusi dan batas verifikasi](REVIEW_EXECUTION_LOG.md)
- [Manifes bukti beserta hash](REVIEW_EVIDENCE_MANIFEST.json)

## Bukti yang dapat direproduksi

Interpreter yang digunakan ialah `F:\SkripsiIndo\.venv\Scripts\python.exe`. Venv di dalam subproyek tidak menyediakan torch. Jalankan dari root subproyek dengan `-B` agar source historis tidak menerima file bytecode baru.

```powershell
F:\SkripsiIndo\.venv\Scripts\python.exe -B independent_review/scripts/verify_images.py
F:\SkripsiIndo\.venv\Scripts\python.exe -B independent_review/tests/verify_pipeline.py
F:\SkripsiIndo\.venv\Scripts\python.exe -B independent_review/scripts/recalculate.py
F:\SkripsiIndo\.venv\Scripts\python.exe -B independent_review/scripts/secondary_checks.py
F:\SkripsiIndo\.venv\Scripts\python.exe -B independent_review/scripts/write_registers.py
F:\SkripsiIndo\.venv\Scripts\python.exe -B independent_review/scripts/finalize_review.py
```

Script pertama memeriksa 1.300 citra, fixture kedua memakai enam citra dan bank historis tanpa fitting. Dua script analisis memakai prediksi/map historis. `collect_literature.py` hanya mengambil teks primer. Menjalankan ulang menimpa **keluaran reviewer**, bukan artefak penelitian. `finalize_review.py` membandingkan SHA256 seluruh file historis yang sudah dicatat sebelum review, lalu menginventarisasi bukti reviewer.

Jangan menjalankan script experiment runner historis untuk mengulang review: beberapa runner membuat direktori atau menimpa artefak saat import/run. Fungsi transformasi yang diperlukan diambil melalui AST tanpa menjalankan top-level runner. Backbone cache dibaca hanya jika sudah tersedia; tidak ada unduhan bobot baru. Semua penulisan matplotlib diarahkan ke direktori review.

## Cakupan dan keterbatasan

Semua source inti dibaca dan semua 1.300 citra didekode. Inspeksi visual bersifat representatif, bukan validasi ahli semua label. Peta mentah hanya tersedia untuk delapan kasus terpilih; tidak dibuat klaim prevalensi lokalisasi populasi. Metrik semua kondisi diverifikasi; reviewer tidak mengulang seluruh inferensi 13.050 atau konstruksi bank baru. Hash dua bank tersimpan dan provenance aktual dibandingkan langsung. Semua CI utama bersyarat satu split/model dan asumsi independensi citra.

`evidence/text_artifact_inventory.csv` adalah inventaris teks yang dibuka secara programatik, bukan sertifikat bahwa setiap baris narasi telah ditafsirkan secara manual. `source_function_inventory.csv` memberi lokasi fungsi; `claim_source_locations.csv` membantu menelusuri klaim. Folder `tests`, `configs`, dan `notebooks` historis kosong pada inventaris file yang diperiksa; script smoke test berada di `scripts`.

## Figur reviewer

![Ranking dan threshold](figures/ranking_threshold_review.png)

![Mask historis tidak mengisolasi objek](figures/foreground_mask_review.png)

Figur ini diagnostik lokal untuk review; tidak otomatis diizinkan untuk redistribusi publik dataset. Metadata lisensi primer diarsipkan, tetapi review ini tidak memberi pendapat legal menyeluruh.
