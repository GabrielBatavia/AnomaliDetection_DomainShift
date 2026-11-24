import numpy as np
import sys

sys.path.insert(0, "D:/SkripsiIndo/experiments/visual_patchcore_illumination/src")
from run_aspect_ratio_ablation import precompute_regions, fast_pixel_metrics_unified

print("=== RIGOROUS AU-PRO@0.05 VALIDATION ON NONTRIVIAL CASES ===")

# Case 1: Random predictor theoretical benchmark
np.random.seed(42)
masks = [np.zeros((100, 100), dtype=np.uint8) for _ in range(20)]
for i in range(10):
    masks[i][20:40, 20:40] = 255
    masks[i][60:80, 60:80] = 255
random_maps = [np.random.rand(100, 100).astype(np.float32) for _ in range(20)]

regs = precompute_regions(masks)
res_rand = fast_pixel_metrics_unified(masks, random_maps, regs, num_thresholds=500)
print(f"Case 1 (Random Detector): AU-PRO@0.05 = {res_rand['aupro_05']:.6f} (Theoretical: 0.025000)")
print(f"Case 1 (Random Detector): AU-PRO@0.30 = {res_rand['aupro_30']:.6f} (Theoretical: 0.150000)")
assert abs(res_rand['aupro_05'] - 0.025) < 0.005, "Random AU-PRO@0.05 failed"
assert abs(res_rand['aupro_30'] - 0.150) < 0.010, "Random AU-PRO@0.30 failed"

# Case 2: Multi-region asymmetric detector
# Small defect (100 px) hidden in background noise (score 0.1, background noise uniform 0 to 0.5)
# Large defect (1600 px) detected (score 0.9)
maps_asym = [np.random.uniform(0.0, 0.5, (100, 100)).astype(np.float32) for _ in range(20)]
masks_asym = [np.zeros((100, 100), dtype=np.uint8) for _ in range(20)]
for i in range(10):
    masks_asym[i][10:20, 10:20] = 255 # Region 1: Small (100 px), missed
    masks_asym[i][30:70, 30:70] = 255 # Region 2: Large (1600 px), detected
    
    maps_asym[i][10:20, 10:20] = 0.1  # hidden in background noise
    maps_asym[i][30:70, 30:70] = 0.9  # clearly above background

regs_asym = precompute_regions(masks_asym)
res_asym = fast_pixel_metrics_unified(masks_asym, maps_asym, regs_asym, num_thresholds=500)
print(f"Case 2 (True Asymmetric Defect):")
print(f"  Pixel AUROC:   {res_asym['pixel_auroc']:.4f} (Heavily pixel-count dominated)")
print(f"  AU-PRO@0.05:   {res_asym['aupro_05']:.4f} (Per-Region penalized to exactly 0.5 for missing small defect)")
assert abs(res_asym['aupro_05'] - 0.5000) < 0.02, "Asymmetric AU-PRO@0.05 test failed"

# Case 3: Complete Defect Localization vs Background False Alarm
maps_fa = [np.zeros((100, 100), dtype=np.float32) for _ in range(20)]
masks_fa = [np.zeros((100, 100), dtype=np.uint8) for _ in range(20)]
for i in range(10):
    masks_fa[i][20:40, 20:40] = 255
    maps_fa[i][20:40, 20:40] = 1.0 # Perfect on defect
# Normal images have background false alarm:
for i in range(10, 20):
    maps_fa[i][10:25, 10:30] = 0.8

regs_fa = precompute_regions(masks_fa)
res_fa = fast_pixel_metrics_unified(masks_fa, maps_fa, regs_fa, num_thresholds=500)
print(f"Case 3 (False Alarm on Normal Images):")
print(f"  AU-PRO@0.05:   {res_fa['aupro_05']:.4f}")
print(f"  AU-PRO@0.30:   {res_fa['aupro_30']:.4f}")
assert res_fa['aupro_05'] > 0.90, "Case 3 AU-PRO@0.05 failed"

print("ALL NONTRIVIAL AU-PRO TEST CASES PASSED SUCCESSFULLY!")
