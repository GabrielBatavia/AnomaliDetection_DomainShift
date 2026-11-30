# EXPERIMENT EXECUTION LOG: EXP001_PATCHCORE_ORIGINAL_BASELINE
**Date (UTC):** 2026-11-30 14:05:25
**Experiment Directory:** `F:\SkripsiIndo\casting_product_anomaly_detection\experiments\001_patchcore_baseline`
**Total Run Time:** 59.13 seconds (0.99 minutes)

---
## 1. Hardware & Runtime Environment
- **Device:** NVIDIA GeForce RTX 3050 6GB Laptop GPU (6.0 GB VRAM)
- **PyTorch:** 2.5.1+cu121 (CUDA: True)
- **Peak VRAM Training:** 295.1 MB

---
## 2. Configuration & Protocol
- **Model:** PatchCore (WideResNet50-2, layers: layer2 + layer3)
- **Input Resolution:** 256 × 256
- **Target Coreset Anchors:** 5,000 vectors (Dimension: 1,536)
- **Coreset Projection:** Johnson-Lindenstrauss (128 dimensions)
- **Random Seed:** 42
- **Memory Bank Source:** `train.csv` (350 normal images only)
- **Threshold Calibration:** 95th Percentile of `validation.csv` (80 normal images)
- **Calibrated Threshold:** `tau = 2.36771`

---
## 3. Quantitative Results (Image-Level Evaluation)
- **Image AUROC:** **99.73%**
- **Average Precision (AP):** **99.97%**
- **Accuracy:** **98.16%**
- **Balanced Accuracy:** **94.00%**
- **Precision:** **98.73%**
- **Recall / Sensitivity:** **99.23%**
- **Specificity:** **88.76%**
- **F1-Score:** **98.98%**
- **False Positive Rate (FPR):** **11.24%**
- **False Negative Rate (FNR):** **0.77%**

### Confusion Matrix (Test Set: 89 Normal, 781 Defective)
- True Negatives (TN): `79`
- False Positives (FP): `10`
- False Negatives (FN): `6`
- True Positives (TP): `775`

---
## 4. Key Artifacts Generated
- Checkpoint: `F:\SkripsiIndo\casting_product_anomaly_detection\experiments\001_patchcore_baseline\checkpoints\patchcore_model.pt`
- Predictions CSV: `F:\SkripsiIndo\casting_product_anomaly_detection\experiments\001_patchcore_baseline\predictions.csv`
- Metrics JSON: `F:\SkripsiIndo\casting_product_anomaly_detection\experiments\001_patchcore_baseline\metrics.json`
- ROC Curve: `F:\SkripsiIndo\casting_product_anomaly_detection\experiments\001_patchcore_baseline\figures\roc_curve.png`
- PR Curve: `F:\SkripsiIndo\casting_product_anomaly_detection\experiments\001_patchcore_baseline\figures\precision_recall_curve.png`
- Score Distribution: `F:\SkripsiIndo\casting_product_anomaly_detection\experiments\001_patchcore_baseline\figures\anomaly_score_distribution.png`
- Confusion Matrix Plot: `F:\SkripsiIndo\casting_product_anomaly_detection\experiments\001_patchcore_baseline\figures\confusion_matrix.png`
- Visual Inspection Panels: `F:\SkripsiIndo\casting_product_anomaly_detection\outputs\visualizations\baseline`