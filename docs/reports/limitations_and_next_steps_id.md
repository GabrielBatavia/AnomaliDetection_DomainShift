# Batasan Riset dan Langkah Lanjutan (Limitations & Next Steps)

Dokumen ini membedakan secara jujur dan transparan antara apa yang telah dibuktikan oleh audit teknis, batasan ilmiah metodologi, serta langkah berikutnya yang harus diambil.

---

## 1. Batasan Ilmiah Metodologi

1. **Pergeseran Pencahayaan Sintetik vs Nyata:**
   - Uji coba stres-tes berpasangan menggunakan transformasi intensitas piksel terkontrol (`dark_075`, `bright_125`, `spatial_gradient`).
   - Transformasi sintetik ini menyederhanakan fenomena pencahayaan menjadi variasi intensitas piksel; ia bukan pengganti pengukuran domain shift fisik nyata (seperti perubahan reflektansi specular, sudut datang cahaya 3D, atau kurva respons sensor kamera).
   - Citra `test_public` bawaan MVTec AD 2 sendiri sudah mengandung variasi kondisi nyata dan tidak boleh dilabeli secara seragam sebagai "regular light".

2. **Keterbatasan Komputasi & Resolusi:**
   - Eksperimen pilot menggunakan konfigurasi terjangkau (resolusi 256x256, single backbone `wide_resnet50_2`).
   - Paper acuan MVTec AD 2 (IJCV 2026) menggunakan *multi-backbone ensemble* beresolusi tinggi. Oleh karena itu, skor numerik yang dihasilkan nanti harus diposisikan sebagai *simplified reproduction*, bukan replikasi mutlak tabel benchmark publikasi.

3. **Status Evaluasi Server Resmi (Private Split):**
   - **Evaluasi server resmi MVTec AD 2 (`test_private` dan `test_private_mixed`) belum dilakukan.**
   - Dataset private tidak merilis labelnya ke publik. Evaluasi server resmi hanya akan dilakukan setelah metodologi dan hiperparameter dibekukan dan disetujui dosen pembimbing.

4. **Batas Kebaruan (Novelty Warning terhadap SuperADD 2026):**
   - Augmentasi kecerahan dan intensitas sudah dieksplorasi oleh karya terdahulu seperti SuperADD (2026).
   - Skripsi ini tidak memposisikan augmentasi kecerahan sebagai penemuan baru, melainkan pada **analisis sensitivitas patch fitur**, **metode pengikatan kapasitas memori yang adil**, serta **analisis trade-off false positive vs defect recall**.

---

## 2. Tindakan Pengguna Selanjutnya (Single User Action)

Untuk mengeksekusi eksperimen pada data riil MVTec AD 2:
1. Masuk ke portal resmi MVTec: https://www.mvtec.com/research-teaching/datasets/mvtec-ad-2
2. Unduh arsip kategori `sheet_metal`.
3. Ekstrak ke: `D:\Datasets\mvtec_ad2\sheet_metal`
4. Jalankan perintah eksekusi resmi:
   ```powershell
   & "D:\SkripsiIndo\.venv\Scripts\python.exe" "D:\SkripsiIndo\experiments\visual_patchcore_illumination\src\pilot_orchestrator.py" --config "D:\SkripsiIndo\experiments\visual_patchcore_illumination\configs\pilot.yaml" --dataset-root "D:\Datasets\mvtec_ad2" --category "sheet_metal"
   ```
