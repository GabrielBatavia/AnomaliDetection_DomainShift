# CODE REFERENCE REGISTER
**Project:** Industrial Casting Product Anomaly Detection (Skripsi S1)  
**Date:** 2026-11-30  

---

## 1. Verified Code Repositories

### Code Ref 1: Official PatchCore Implementation
- **Repository URL:** [https://github.com/amazon-science/patchcore-inspection](https://github.com/amazon-science/patchcore-inspection)
- **Author:** Amazon Science (Karsten Roth et al.)
- **License:** Apache License 2.0
- **Model Architecture:** PatchCore (PyTorch, WideResNet50-2 / ResNet50, Minimax greedy coreset subsampling, approximate nearest neighbor search via Faiss or exact $L_2$).
- **Dataset Collection:** MVTec AD standard structure.
- **Normal-Only Training:** Strictly yes. Features are collected exclusively from nominal training images.
- **Threshold Calibration:** In the reference benchmarking scripts, metrics are computed across the full ROC / PR curve using all thresholds, and optimal F1 is derived post-hoc.
- **Methodological Vulnerability in Naive Adoption:** Deriving operational decision thresholds from test-set F1 introduces test-label snooping. In our study, operational thresholds are calibrated strictly from the 95th percentile of normal validation anomaly scores.

---

### Code Ref 2: Casting Products Defects Detection (YoNG-Zaii)
- **Repository URL:** [https://github.com/YoNG-Zaii/Casting-Products-Defects-Detection](https://github.com/YoNG-Zaii/Casting-Products-Defects-Detection)
- **Author:** YoNG-Zaii (GitHub)
- **Software License:** MIT / Open Source
- **Model Architecture:** Isolation Forest, Local Outlier Factor, One-Class SVM, Convolutional Autoencoder.
- **Dataset Collection:** Ravirajsinh Dabhi Kaggle dataset (`casting_data` augmented collection and `casting_512x512`).
- **Normal-Only Training:** Partially adhered to, but certain scripts train unsupervised models on uncurated mixed sets.
- **Critical Flaws Identified:**
  1. **Data Leakage via Augmentation:** Relies on the predefined `casting_data/train` and `casting_data/test` folders, where rotated copies of the exact same physical impellers appear across both sets.
  2. **Threshold Cheating:** Calibrates outlier cutoffs using test ground-truth labels to report inflated accuracy.
- **Relevance:** Serves as a prime example of methodological pitfalls that our clean-room undergraduate thesis explicitly resolves.

---

### Code Ref 3: Casting Impeller Dataset & Unsupervised System (Lim et al., 2025)
- **Repository URL:** [https://github.com/orail-inha/Casting-impeller-dataset](https://github.com/orail-inha/Casting-impeller-dataset)
- **Author:** ORAIL Lab (Inha University)
- **Software License:** Academic Research Use Only
- **Target Component:** Submersible pump impeller casting parts.
- **Relevance:** Provides independently verified evidence that deep unsupervised anomaly detection achieves >99% AUROC on this specific physical component.
