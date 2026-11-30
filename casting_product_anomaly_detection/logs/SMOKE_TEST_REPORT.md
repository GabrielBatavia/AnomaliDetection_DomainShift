# PATCHCORE PIPELINE SMOKE TEST REPORT
**Date:** 2026-11-30 21:59:46
**Host Platform:** Windows 11
**PyTorch Version:** 2.5.1+cu121
**CUDA Device Available:** True
**Selected Device:** NVIDIA GeForce RTX 3050 6GB Laptop GPU

---
## 1. Unit Verification Steps & Results

- **Step 1 - Dataset & Tensor Preprocessing:** PASSED. Loaded image tensor shape: `(3, 256, 256)` (Channels, Height, Width), Dtype: `torch.float32`.
- **Step 2 - Normal-Only Training Guard:** PASSED. Labels in train set: `{0}`, Classes: `{'normal'}`. Defective count: `0`.
- **Step 3 - Model Instantiation:** PASSED. Backbone: `WideResNet50-2`, Feature Layers: `layer2 + layer3`, Target Device: `cuda`.
- **Step 4 - Patch Feature Extraction:** PASSED. Extracted patch tensor shape: `(2, 1024, 1536)`, Spatial Grid: `(32, 32)`, Feature Dimension: `1536`.
- **Step 5 - Memory Bank & Coreset Fitting:** PASSED. Raw patches: `10240`, Coreset anchors retained: `1024`.
- **Step 6 - Nearest-Neighbor Scoring & Heatmap Generation:** PASSED. Batch anomaly scores: `[3.210367441177368, 2.8562371730804443, 2.9385671615600586, 2.340752363204956]`, Heatmaps shape: `(4, 256, 256)`.
- **Step 7 - Model Checkpoint Serialization:** PASSED. Checkpoint file written and reloaded successfully (`smoke_test_patchcore.pt`).

---
## 2. Summary & Readiness Assessment

All 7 unit verification gates passed with zero errors or warnings.
- **Total Smoke Test Duration:** 20.74 seconds.
- **Status:** **FULLY READY FOR EXP001_PATCHCORE_ORIGINAL_BASELINE**.