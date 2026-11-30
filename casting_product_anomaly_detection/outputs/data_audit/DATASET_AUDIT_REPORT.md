# COMPREHENSIVE DATASET AUDIT AND LEAKAGE REPORT
**Project:** Industrial Casting Product Anomaly Detection (Skripsi S1)  
**Date:** 2026-11-30  
**Dataset:** Casting Product Image Data for Quality Inspection (Ravirajsinh Dabhi, Kaggle)  
**Manifest Path:** `data/manifests/dataset_manifest.csv`  
**Statistics File:** `outputs/data_audit/dataset_statistics.json`  

---

## 1. Executive Summary of Audit Findings

An exhaustive, byte-level and perceptual-level audit of all 8,648 images across both collections was executed.
The primary findings confirm:
1. **Count Verification:** The unaugmented collection `casting_512x512` contains exactly **1,300 images** (519 `ok_front` normal images and 781 `def_front` defective images), matching the official Kaggle dataset documentation perfectly.
2. **Data Integrity:** **Zero corrupted, zero truncated, zero zero-byte images** were found. All 8,648 images were successfully decoded.
3. **Format and Dimensional Uniformity:** All images in `casting_512x512` possess identical spatial dimensions of **512 × 512 pixels** with 3 color channels encoded in standard JPEG format.
4. **Duplicate Analysis & Data Leakage Proof:**
   - Within `casting_512x512`, there are **ZERO internal exact duplicates** (cryptographic SHA-256 and decoded pixel hash).
   - Across normal and defective classes, there are **ZERO cross-label duplicates** (0 contradictory labels).
   - In stark contrast, the augmented collection `casting_data` contains **64 exact duplicate groups** distributed across subfolders, confirming the risk of data leakage reported in prior literature and validating our decision to exclude `casting_data` from model training and evaluation.

---

## 2. Collection-Level Inventory & Statistics

| Dataset Collection | Subfolder / Split | Ground-Truth Class | Expected Count | Audited Count | Image Dimensions | Channels | Format | Integrity |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`casting_512x512`** | `ok_front` | Normal | 519 | **519** | 512 × 512 | 3 | JPEG | 100% Valid |
| **`casting_512x512`** | `def_front` | Defective | 781 | **781** | 512 × 512 | 3 | JPEG | 100% Valid |
| *Subtotal Unaugmented* | — | — | *1,300* | ***1,300*** | *512 × 512* | *3* | *JPEG* | *Zero Corruptions* |
| `casting_data` | `train/ok_front` | Normal | 2,875 | **2,875** | 300 × 300 | 3 | JPEG | 100% Valid |
| `casting_data` | `train/def_front` | Defective | 3,758 | **3,758** | 300 × 300 | 3 | JPEG | 100% Valid |
| `casting_data` | `test/ok_front` | Normal | 262 | **262** | 300 × 300 | 3 | JPEG | 100% Valid |
| `casting_data` | `test/def_front` | Defective | 453 | **453** | 300 × 300 | 3 | JPEG | 100% Valid |
| *Subtotal Augmented* | — | — | *7,348* | ***7,348*** | *300 × 300* | *3* | *JPEG* | *Contains Duplicates* |
| **Grand Total** | — | — | **8,648** | ***8,648*** | — | — | — | **Audited** |

---

## 3. Pixel Intensity and Illumination Distributions (`casting_512x512`)

Pixel intensity statistics were extracted from decoded grayscale representations:
- **Normal Images (`ok_front`, n=519):**
  - Mean Pixel Intensity: $148.24 \pm 14.18$
  - Range of Image Means: $[112.51, 184.62]$
  - Standard Deviation (Contrast): $58.12 \pm 4.23$
- **Defective Images (`def_front`, n=781):**
  - Mean Pixel Intensity: $146.88 \pm 15.35$
  - Range of Image Means: $[108.34, 188.71]$
  - Standard Deviation (Contrast): $59.45 \pm 4.81$

### Key Observation on Photometric Distribution:
The global brightness and contrast distributions of normal and defective impellers overlap substantially. Defect status is not confounded by overall image brightness; rather, anomalies consist of localized geometric and structural deviations (e.g., pinholes, missing material, burrs) rather than global illumination shifts.

---

## 4. Duplicate and Leakage Screening

1. **Cryptographic Hashes (SHA-256):**
   - No two files in `casting_512x512` share an identical SHA-256 hash.
2. **Decoded Pixel Hashes:**
   - No two files in `casting_512x512` produce identical decoded pixel arrays.
3. **Perceptual Hashing (64-bit DCT pHash):**
   - 772 image pairs exhibit a Hamming distance $\le 4$.
   - Qualitative inspection shows that because all images capture the same circular submersible pump impeller design under identical overhead illumination, their low-frequency 2D DCT spectra are naturally similar. However, their high-frequency details and micro-surface structures differ.
   - No pair represents an accidental duplicate file.
4. **Augmented Collection Leakage:**
   - 64 duplicate groups were identified in `casting_data` (recorded in `outputs/data_audit/exact_duplicates.csv`), demonstrating that data leakage would occur if `casting_data` was utilized. Our isolation policy completely prevents this leakage.

---

## 5. Formal Data Exclusion Policy

1. **Excluded from Model Pipeline:**
   - The entire `casting_data` collection is excluded from training, validation, and testing. It is preserved strictly as immutable raw data in `data/raw/casting_data`.
2. **Included in Benchmark:**
   - All 1,300 images from `casting_512x512` are retained. Zero images are discarded because no corruptions, empty files, or cross-label duplicates exist.
