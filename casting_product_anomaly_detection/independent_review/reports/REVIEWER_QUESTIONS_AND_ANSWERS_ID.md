# Simulasi pertanyaan pembimbing dan penguji

Jawaban dibatasi oleh bukti yang ada. “Belum diketahui” merupakan jawaban ilmiah yang sah, bukan alasan membuat penjelasan baru.

1. **Mengapa dataset casting?** Satu komponen industri, sumber publik, jumlah citra terkelola, dan beberapa perbedaan visual terlihat. Kelayakan untuk generalisasi industri tidak ikut terbukti.
2. **Apakah1300 citra berarti1300 impeller?** Tidak diketahui. Tidak ada serial/physical IDs, dan ada kandidat capture berulang.
3. **Mengapa hanya89 normal test?** Dari519 normal dialokasikan350 train dan80 calibration. Ini keputusan praktis; tidak tersedia justifikasi power atau target error margin. Wilson FPR10/89 sekitar6,22%–19,46%.
4. **Mengapa semua defek hanya test?** Sesuai paradigma one-class target: tidak digunakan membentuk bank atau tau. Penggunaan defek untuk menyusun diagnostik setelah baseline tetap menjadikan analisis berikutnya eksploratori.
5. **Apa arti normal-only jika ImageNet supervised?** Bank dan kalibrasi target hanya memakai normal. Backbone sudah mempunyai supervised pretraining ImageNet; jangan menyebut seluruh sistem tidak pernah memakai label.
6. **Mengapa PatchCore?** Memory fitur pretrained memadai untuk baseline tanpa optimisasi jaringan target. Pemilihan mempunyai dasar literatur dan sumber daya, bukan bukti optimal untuk semua kondisi.
7. **Apakah ini PatchCore asli?** Simplified PatchCore: feature construction dan skala skor berbeda dari official pipeline. Backbone/layers sama tidak cukup untuk faithful reproduction.
8. **Apa ukuran fitur dan bank yang sesungguhnya?** Layer2/3 menyumbang512+1024=1536 dimensi,1024 patch/citra,358400 patch latih, dipilih5000. Rasio efektif1,395089%, bukan10%.
9. **Apakah proyeksi128 dipakai saat inferensi?** Tidak. Proyeksi untuk pemilihan coreset; bank menyimpan fitur asli1536 dan query mencari jarak di ruang itu.
10. **Apakah greedy menjamin optimum?** Tidak. Itu farthest-first heuristic di ruang proyeksi; bukan jaminan convex hull atau optimum global.
11. **Mengapa P95?** Kebijakan sasaran nominal sekitar5% rejection validasi, tanpa alasan biaya operasional yang terdokumentasi. Belum menjadi target pabrik yang tervalidasi.
12. **Apakah tau menjamin FPR5% pada unseen?** Tidak. N=80 menyebabkan quantile uncertainty; distribusi dan component independence juga belum dijamin.
13. **Mengapa validasi5% tetapi test11,24%?** Sampling quantile dan test yang kecil dapat berkontribusi; candidate dependence dan perbedaan distribusi juga mungkin. Belum ada bukti bahwa satu sebab tertentu menjelaskannya.
14. **Mengapa AUROC tinggi tetapi FPR naik?** Ranking memakai seluruh ambang, FPR memakai satu tau. Brightness0,60 mengubah39/89 normal menjadi positif tetapi urutan normal–defek masih hampir sempurna.
15. **Mengapa brightness1,40 menurunkan AUROC?** Skor normal naik lebih besar dan ranking antarkelas berbalik sebagian. Clipping bersamaan dengan perubahan mean/contrast; sebab primer belum dipisahkan.
16. **Apakah multiplying1,40 berarti lampu naik40%?** Tidak. Piksel JPEG encoded bukan linear-light sensor RAW. Exposure, tone response, spektrum, bayangan, dan refleksi nyata tidak dimodelkan.
17. **Mengapa gamma tampak lebih aman?** Hanya parameter yang diuji demikian; gamma mengubah mean/contrast/clipping secara berbeda. Tidak ada severity matching yang membolehkan kesimpulan intrinsik.
18. **Apakah FNR0 berarti model tangguh?** Tidak. Pada tiga kondisi semua870 citra diprediksi defek; recall1, specificity0, balanced accuracy0,5.
19. **Bagaimana membuktikan detektor melihat cacat fisik?** Saat ini belum dapat dibuktikan. Ranking tinggi dan heatmap kualitatif tidak mengidentifikasi sebab feature response; tidak ada mask validasi lokal.
20. **Apakah brightness-only AUROC0,819 membuktikan shortcut?** Tidak. Arah diagnostik dipilih eksploratori setelah label dilihat, dan model bisa memakai statistik lain, latar, geometri, atau cacat yang sah.
21. **Apakah photometric bias berasal dari acquisition?** Belum diketahui. Yang terverifikasi adalah perbedaan distribusi intensitas; morphology dan material/batch juga alternatif.
22. **Apakah foreground analysis menghilangkan latar?** Tidak. MaskI≥116 memasukkan sekitar99,57% corner pixels dan membuang bagian objek gelap. Sebut subset intensitas tinggi.
23. **Apakah split bebas leakage?** Tidak ditemukan exact duplicate dalam koleksi utama; physical-component leakage belum disingkirkan. Eksklusi15 kandidat kuat masih AUROC0,99709 tetapi FPR13,51%.
24. **Apa arti13050 observasi?** Lima belas pengamatan dari masing-masing870 citra; bukan13050 komponen atau lingkungan independen. CI citra masih mengasumsikan independence source images.
25. **Apa kebaruan dan langkah sebelum mitigasi?** Kontribusi saat ini karakterisasi empiris yang terbatas, bukan algoritme baru. Klarifikasi pertanyaan, model, teori, grouping, severity dan status test dahulu. Review ini tidak menjalankan atau mengotorisasi EXP004.

Pertanyaan yang masih unresolved: jumlah komponen unik; asal label dan batch; sebab primer clipping; besar pengaruh implementasi versus official detector; generalisasi lampu nyata; dan apakah kontribusi analitis ini memenuhi standar akhir program studi. Jawaban untuk yang terakhir memerlukan keputusan pembimbing, bukan eksperimen yang otomatis dilanjutkan.
