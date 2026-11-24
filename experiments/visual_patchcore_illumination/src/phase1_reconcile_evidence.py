import pandas as pd
import numpy as np
from pathlib import Path
import json

output_dir = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation")
metrics_csv = output_dir / "ablation_metrics_all.csv"
preds_csv = output_dir / "ablation_predictions_all.csv"

# 1. Inspect shapes and conditions
df_m = pd.read_csv(metrics_csv)
df_p = pd.read_csv(preds_csv)

print(f"=== METRICS CSV: {df_m.shape[0]} rows, {df_m.shape[1]} cols ===")
print("Conditions in metrics:", df_m["condition"].value_counts().to_dict())
print("Resolutions in metrics:", df_m["resolution"].value_counts().to_dict())
print("Variants in metrics:", df_m["variant"].value_counts().to_dict())
print("Seeds in metrics:", df_m["seed"].value_counts().to_dict())

print(f"\n=== PREDICTIONS CSV: {df_p.shape[0]} rows, {df_p.shape[1]} cols ===")
print("Conditions in preds:", df_p["condition"].value_counts().to_dict())
print("Resolutions in preds:", df_p["resolution"].value_counts().to_dict())
print("Variants in preds:", df_p["variant"].value_counts().to_dict())
print("Seeds in preds:", df_p["seed"].value_counts().to_dict())

# Check total rows breakdown:
# 2 resolutions (256x256, 1024x256) * 2 variants (original, spatial) * 3 seeds (0, 1, 2) * 4 conditions = 48 metric rows
print(f"Expected metric rows: 2 * 2 * 3 * 4 = 48. Actual: {len(df_m)}")
# Each condition evaluation has 114 test images.
# If predictions has 48 configurations * 114 images = 5,472 rows!
# Or does df_p have 1,368 rows? Let's check!
print(f"Total prediction rows: {len(df_p)}")
if len(df_p) == 1368:
    print(f"Note: 1368 = 12 configurations * 114 images. What are the 12 configurations?")
    print(df_p.groupby(["resolution", "variant", "condition"])["image_id"].count())

# 2. Compare against previous reconciliation (matched_multiseed_reconciliation.csv)
reconciled_csv = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/real_data_pilot/run_sheet_metal_20261114_032727/scientific_audit/matched_multiseed_reconciliation.csv")
if reconciled_csv.exists():
    df_rec = pd.read_csv(reconciled_csv)
    print("\n=== PREVIOUS MATCHED MULTI-SEED RECONCILIATION ===")
    print(df_rec.to_string())
    
    print("\n=== CURRENT 256x256 ORIGINAL CONDITION FROM ABLATION ===")
    df_orig_256 = df_m[(df_m["resolution"] == "256x256") & (df_m["condition"] == "original")]
    cols = ["resolution", "variant", "seed", "threshold", "image_auroc", "defect_recall", "fpr"]
    print(df_orig_256[cols].sort_values(["variant", "seed"]).to_string(index=False))

# 3. Check checkpoints exist
ckpt_dir = output_dir / "checkpoints"
print(f"\n=== CHECKPOINTS IN {ckpt_dir} ===")
for p in sorted(ckpt_dir.glob("*.pt")):
    print(f"  {p.name} ({p.stat().st_size / 1e6:.2f} MB)")
