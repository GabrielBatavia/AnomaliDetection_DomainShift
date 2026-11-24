import torch
from pathlib import Path

p_pi_orig = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/real_data_pilot/run_sheet_metal_20261114_032727/model_checkpoints/patchcore_original_seed0.pt")
p_ab_orig = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation/checkpoints/256x256_original_seed0.pt")

c_pi = torch.load(p_pi_orig, map_location="cpu", weights_only=False)
c_ab = torch.load(p_ab_orig, map_location="cpu", weights_only=False)

print("Pilot keys:", list(c_pi.keys()))
print("Ablation keys:", list(c_ab.keys()))

if "metadata" in c_pi:
    print("Pilot metadata:", c_pi["metadata"])

print("Pilot memory bank shape:", c_pi["memory_bank"].shape)
print("Ablation memory bank shape:", c_ab["memory_bank"].shape)

# Let's check how the training set was indexed in pilot
csv_pilot = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/real_data_pilot/run_sheet_metal_20261114_032727/evaluations/patchcore_original_metrics.csv")
if csv_pilot.exists():
    import pandas as pd
    print(pd.read_csv(csv_pilot).to_dict(orient="records"))
