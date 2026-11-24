import numpy as np
import sys
sys.path.insert(0, "D:/SkripsiIndo/experiments/visual_patchcore_illumination/src")
from run_aspect_ratio_ablation import precompute_regions, fast_pixel_metrics_unified

# Case 2: Small defect is hidden within background noise (score 0.1, background noise uniform 0 to 0.5)
# Large defect is obvious (score 0.9)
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
print(f"  Pixel AUROC:   {res_asym['pixel_auroc']:.4f}")
print(f"  AU-PRO@0.05:   {res_asym['aupro_05']:.4f}")
print(f"  AU-PRO@0.30:   {res_asym['aupro_30']:.4f}")
