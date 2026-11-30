# DATASET SOURCE SPECIFICATION AND PROVENANCE
**Dataset Name:** Casting Product Image Data for Quality Inspection  
**Dataset Author / Uploader:** Ravirajsinh Dabhi  
**Official Kaggle Source:** [Kaggle Dataset](https://www.kaggle.com/datasets/ravirajsinh45/real-life-industrial-dataset-of-casting-product/data)  
**Dataset Identifier:** `ravirajsinh45/real-life-industrial-dataset-of-casting-product`  
**Dataset Version:** Version 2  
**Date of Acquisition:** 2026-11-30  
**Acquisition Tool:** Official `kagglehub` package (`dataset_download` public API)  
**Storage Destination:**  
- Preserved Raw Archive: `data/archives/`  
- Extracted Immutable Raw Dataset: `data/raw/`

---

## 1. Industrial Context and Component Description

The dataset consists of top-down visual inspection images of industrial casting products, specifically **submersible pump impellers** manufactured via metal casting processes.

- **Manufacturing Process:** Die casting / sand casting of submersible pump impellers.
- **Physical Structure:** Circular metallic impeller with curved internal fluid vanes and a central drive hub/shaft bore.
- **Defect Manifestations:** Real industrial defects produced during casting and machining operations, including surface pinholes, blowholes, gas porosity, cracks, burrs, flash, and geometric deformation on vanes.
- **Inspection View:** Normal incidence perpendicular capture (`front` view) under stable overhead white LED illumination against a dark, non-reflective circular staging background.

---

## 2. Dataset Structure and Collections

The official repository contains two distinct collections:

```
data/raw/
├── casting_512x512/
│   └── casting_512x512/
│       ├── ok_front/          # 519 images (Unaugmented Normal)
│       └── def_front/         # 781 images (Unaugmented Defective)
│                              # Subtotal: 1,300 images (512x512)
└── casting_data/
    └── casting_data/
        ├── train/
        │   ├── ok_front/      # 2,875 images (Augmented Normal)
        │   └── def_front/     # 3,758 images (Augmented Defective)
        │                      # Train Subtotal: 6,633 images (300x300)
        └── test/
            ├── ok_front/      # 262 images (Augmented/Selected Normal)
            └── def_front/     # 453 images (Augmented/Selected Defective)
                               # Test Subtotal: 715 images (300x300)
                               # Grand Total: 8,648 image files across collections
```

---

## 3. Methodological Decision on Collection Usage

### Primary Decision: Strict Use of `casting_512x512`
1. **Resolution Preservation:** The `casting_512x512` collection preserves the uncompressed original capture resolution of 512 × 512 pixels, retaining critical micro-texture details (e.g., small pinholes and hairline cracks) that are obscured by the spatial downsampling in the 300 × 300 collection.
2. **Leakage Elimination:** The augmented `casting_data` collection was generated using synthetic geometric transformations (rotations, flips, shifts). Prior literature notes that augmented variants of the same physical casting part can appear in both `train/` and `test/` folders of `casting_data`, introducing severe evaluation leakage.
3. **Preservation Policy:** `casting_data` is preserved verbatim in `data/raw/casting_data` as immutable historical context, but is strictly isolated and excluded from training, validation, and testing splits of this study.

---

## 4. Verification and Provenance Chain

- **Checksum Manifest:** All file hashes, counts, and directory paths are recorded in `data/manifests/download_manifest.json` and `data/manifests/dataset_manifest.csv`.
- **Integrity Rule:** The raw data in `data/raw/` is marked read-only in research protocol. No resizing, filtering, renaming, or synthetic augmentations are performed in-place.
