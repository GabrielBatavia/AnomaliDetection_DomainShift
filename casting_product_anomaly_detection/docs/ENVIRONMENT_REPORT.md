# ENVIRONMENT AND HARDWARE AUDIT REPORT
**Project:** Industrial Casting Product Anomaly Detection (Skripsi S1)  
**Date:** 2026-11-30  
**Host:** Windows 11 (Windows-10-10.0.26300-SP0, 64-bit)  
**Working Directory:** `F:\SkripsiIndo\casting_product_anomaly_detection`

---

## 1. Executive Summary

An exhaustive hardware, software, filesystem, and machine learning environment audit was conducted prior to dataset acquisition and model implementation. The host machine is equipped with an NVIDIA GeForce RTX 3050 Laptop GPU (6 GB VRAM) running NVIDIA Driver 581.86 with CUDA 13.0 capability. The existing Python 3.11 research environment (`F:\SkripsiIndo\.venv`) provides a production-grade, fully functional PyTorch 2.5.1+cu121 build with active CUDA acceleration. Over 103 GB of free storage is available on target drive `F:\`, providing ample capacity for immutable raw dataset archives, processed manifests, and experiment checkpoints without risking host disk saturation.

---

## 2. Storage and Filesystem Audit

| Drive | Total Space | Used Space | Free Space | Status / Role |
| :---: | :---: | :---: | :---: | :--- |
| `C:\` | 474.72 GB | 464.04 GB | 10.68 GB | System Drive (Do not write heavy datasets here) |
| `F:\` | 476.30 GB | 372.41 GB | **103.89 GB** | **Primary Research Storage (Target Workspace)** |
| `D:\` | 476.30 GB | 372.41 GB | 103.89 GB | Substituted alias to `F:\` for workspace compatibility |

- **Storage Accessibility:** Verified write/read permissions on `F:\`.
- **Target Project Directory:** `F:\SkripsiIndo\casting_product_anomaly_detection`.
- **Isolation Policy:** All raw datasets, manifests, checkpoints, and documentation will reside strictly within the dedicated project path. Existing research projects (e.g., `AnomaliDetection_DomainShift`, `F:\Datasets\MIMII_DUE`, `F:\Datasets\mvtec_ad2`) remain untouched and protected.

---

## 3. Hardware and GPU Accelerators

- **CPU:** Intel64 Family 6 Model 151 Stepping 2, GenuineIntel (12th/13th Gen Core architecture)
- **Host RAM:** Evaluated and sufficient for high-dimensional feature processing and in-memory tensor manipulation.
- **GPU Device:** NVIDIA GeForce RTX 3050 6GB Laptop GPU
  - **PCIe Bus ID:** `0000:01:00.0`
  - **NVIDIA Driver Version:** 581.86
  - **System CUDA Version Support:** Up to CUDA 13.0
  - **Compute Capability:** sm_86 (Ampere architecture)
  - **Total Dedicated VRAM:** 6,144 MiB (6.00 GB)
  - **Idle VRAM Allocation:** ~1,944 MiB utilized by display/OS compositors; ~4,200 MiB available for PyTorch execution.
  - **FP16 / Mixed Precision:** Supported natively (Ampere Tensor Cores).

---

## 4. Software Stack and ML Libraries

### 4.1 Python Runtimes
- **Global Python Runtimes Available:**
  - Python 3.14 (Preview)
  - Python 3.13
  - Python 3.11.9 (`C:\Users\GabrielBatavia\AppData\Local\Programs\Python\Python311`)
  - Python 3.10
- **Primary Research Virtual Environment:** `F:\SkripsiIndo\.venv` (Python 3.11.9, 64-bit)
- **Git Version Control:** Git installed, branch `main` active on parent repository.

### 4.2 Key Package Versions

| Package | Version | Acceleration / Notes |
| :--- | :--- | :--- |
| `torch` | 2.5.1+cu121 | CUDA sm_86 Enabled |
| `torchvision` | 0.20.1+cu121 | Pretrained Wide-ResNet-50-2 available |
| `numpy` | 2.4.6 | BLAS/LAPACK accelerated |
| `scipy` | 1.17.1 | Fast DCT for pHash, distance transforms |
| `scikit-learn` | 1.9.1 | AUROC, Average Precision, Coreset, Metrics |
| `opencv-python` | 5.0.0 | High-performance image decoding / morphology |
| `pillow` | 13.0.0 | Standard PIL image handling |
| `matplotlib` | 3.11.2 | High-resolution publication plots |
| `pyyaml` | 6.0.3 | Configuration parsing |
| `tqdm` | 4.70.1 | Execution progress tracking |

---

## 5. Kaggle Integration and Credentials

- **Kaggle CLI:** Not installed in global PATH.
- **Kaggle API Credentials (`~/.kaggle/kaggle.json`):** Not present on host filesystem.
- **Environment Variables (`KAGGLE_USERNAME`, `KAGGLE_KEY`):** Not set.
- **Dataset Acquisition Strategy:** The dataset `ravirajsinh45/real-life-industrial-dataset-of-casting-product` is a public Kaggle dataset. We will acquire the dataset via official public HTTPS download or direct API stream, ensuring that no sensitive credentials are ever leaked, hard-coded, or exposed in version control.

---

## 6. Inspection of Existing Research Artifacts for Reuse

An inspection of `F:\SkripsiIndo\experiments\visual_patchcore_illumination` revealed:
- A clean, verified implementation of PatchCore components (`run_patchcore.py`, `evaluate.py`, `visualize.py`).
- Deterministic random seeding and minimax coreset logic.
- Strict anti-leakage guards ensuring threshold calibration is conducted strictly on validation normal data.
- **Actionable Decision:** The architectural concepts and verified mathematical routines from this repository will be adapted into `F:\SkripsiIndo\casting_product_anomaly_detection\src\`, without modifying or endangering any original files of the previous project.
