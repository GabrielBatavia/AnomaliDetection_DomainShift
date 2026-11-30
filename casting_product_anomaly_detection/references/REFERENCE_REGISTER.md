# RESEARCH REFERENCE REGISTER
**Project:** Industrial Casting Product Anomaly Detection (Skripsi S1)  
**Date:** 2026-11-30  

---

## 1. Reference 1 — Foundational PatchCore Paper
- **Title:** Towards Total Recall in Industrial Anomaly Detection
- **Authors:** Karsten Roth, Latha Pemula, Joaquin Zepeda, Bernhard Schölkopf, Thomas Brox, Peter Gehler
- **Conference / Journal:** IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR 2022)
- **Official Open Access URL:** [CVF Open Access](https://openaccess.thecvf.com/content/CVPR2022/html/Roth_Towards_Total_Recall_in_Industrial_Anomaly_Detection_CVPR_2022_paper.html)
- **Official Code Implementation:** [amazon-science/patchcore-inspection](https://github.com/amazon-science/patchcore-inspection)
- **Core Architecture:**
  - Backbone: Wide-ResNet-50-2 (or ResNet-50) pretrained on ImageNet.
  - Features: Mid-level representations extracted from `layer2` and `layer3` with local patch neighborhood aggregation.
  - Subsampling: Minimax greedy coreset subsampling to reduce memory footprint by 90% (sampling ratio 10%) while maintaining convex hull coverage.
  - Anomaly Scoring: $L_2$ nearest-neighbor distance re-weighted by local patch density across $b$-nearest memory bank neighbors.
- **Relevance:** The primary architectural baseline adopted in this undergraduate thesis.

---

## 2. Reference 2 — Robustness to Image Perturbations & Illumination Shifts
- **Title:** Hierarchical Image Transformation and Multi-Level Features for Anomaly Defect Detection
- **Authors:** Isack Farady, Chia-Chen Kuo, Hui-Fuang Ng, Chih-Yang Lin
- **Journal:** Sensors (MDPI), Vol. 23, No. 2, Article 988, January 2023
- **DOI / URL:** [10.3390/s23020988](https://doi.org/10.3390/s23020988)
- **Core Methodology:**
  - Addresses the reality of non-ideal factory production conditions (e.g., lighting variations, sensor noise, subtle environmental perturbations).
  - Proposes the **HIT-MiLF** framework combining Hierarchical Image Transformation (HIT) with Multi-Level Feature extraction (MiLF).
  - Uses Gaussian Mixture Models (GMM) on multi-level CNN features to model nominal distributions under varying transformations.
- **Relevance:** Informs our theoretical understanding of domain shift and illumination instability in industrial anomaly detection.

---

## 3. Reference 3 — Benchmark Casting Anomaly Detection & Impeller Dataset
- **Title:** Pixel-level Anomaly Detection System for Casting Process Using an Unsupervised Deep Learning Model
- **Authors:** Hyeongmuk Lim, Jinhyuk Suh, Youngbum Hur
- **Journal:** Journal of the Korean Institute of Industrial Engineers (JKIIE), Vol. 51, No. 4, pp. 329–338, August 2025
- **Official URL:** [JKIIE Publication](https://www.jkiie.org/_common/do.php?a=full&aidx=46060&b=21&bidx=4170)
- **Associated Annotated Dataset:** [orail-inha/Casting-impeller-dataset](https://github.com/orail-inha/Casting-impeller-dataset)
- **Reported Benchmark Performance on Casting Dataset:**
  - Image-level AUROC: **99.4%**
  - Pixel-level AUROC: **90.0%**
- **Methodology & Findings:**
  - Employs unsupervised deep learning with learnable transposed convolutions for sharp defect boundary delineation on casting impellers.
  - Developed pixel-level segmentation masks for evaluating localization fidelity.
- **Methodological Distinction:**
  - We do not merge the external annotated masks with our unaugmented Kaggle baseline to avoid dataset divergence. We evaluate image-level AUROC and Average Precision strictly on unaugmented images.

---

## 4. Reference 4 — Generative Dual-Encoder Casting Defect Detection
- **Title:** Dual-Encoder Generative Anomaly Detection for Casting Surface Defect Detection
- **Authors:** Seongmin Kwak, Sooyoung Lee
- **Journal:** International Journal of Precision Engineering and Manufacturing-Green Technology (IJPEM-GT, Springer), March 2026
- **DOI / URL:** [Springer Link](https://link.springer.com/article/10.1007/s40684-026-00871-z)
- **Core Architecture:**
  - Wasserstein GAN with Gradient Penalty (WGAN-GP) backbone.
  - Dual-encoder structure enforcing multi-space consistency (input image, latent space, reconstructed space).
  - Trained exclusively on normal (defect-free) casting components.
- **Relevance:** Provides a state-of-the-art comparison point demonstrating why memory-bank methods like PatchCore offer distinct computational advantages (no adversarial training instability or mode collapse) while maintaining competitive recall.

---

## 5. Reference 5 — Public Code Reference on Casting Anomaly Detection
- **Repository Title:** Casting Products Defects Detection
- **Author / GitHub User:** YoNG-Zaii
- **Repository URL:** [YoNG-Zaii/Casting-Products-Defects-Detection](https://github.com/YoNG-Zaii/Casting-Products-Defects-Detection)
- **Target Dataset:** Ravirajsinh Dabhi Casting Product Dataset (same Kaggle dataset)
- **Implemented Algorithms:**
  1. Isolation Forest (IF)
  2. Local Outlier Factor (LOF)
  3. One-Class Support Vector Machine (OC-SVM)
  4. Deep Convolutional Autoencoder (AE) reconstruction
- **Methodological Vulnerabilities Identified in Public Repositories:**
  - Many notebooks and public repos tune anomaly thresholds using the test set labels (maximizing test F1-score post-hoc), creating severe test label leakage.
  - Several repositories mix augmented and unaugmented images across train/test splits.
- **Our Methodological Guard:**
  - Our study completely prohibits test-label threshold optimization. Thresholds are calibrated solely using the 95th percentile of normal validation anomaly scores.
