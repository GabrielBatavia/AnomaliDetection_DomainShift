import torch
from pathlib import Path

p_ab_orig = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation/checkpoints/256x256_original_seed0.pt")
p_pi_orig = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/real_data_pilot/run_sheet_metal_20261114_032727/model_checkpoints/patchcore_original_seed0.pt")

p_ab_spat = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation/checkpoints/256x256_spatial_seed0.pt")
p_pi_spat = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/real_data_pilot/run_sheet_metal_20261114_032727/model_checkpoints/patchcore_spatial_seed0.pt")

c_ab_o = torch.load(p_ab_orig, map_location="cpu", weights_only=False)
c_pi_o = torch.load(p_pi_orig, map_location="cpu", weights_only=False)

c_ab_s = torch.load(p_ab_spat, map_location="cpu", weights_only=False)
c_pi_s = torch.load(p_pi_spat, map_location="cpu", weights_only=False)

mb_ab_o = c_ab_o["memory_bank"]
mb_pi_o = c_pi_o["memory_bank"]

mb_ab_s = c_ab_s["memory_bank"]
mb_pi_s = c_pi_s["memory_bank"]

print("Original seed 0 - Vector 0 diff:", torch.max(torch.abs(mb_ab_o[0] - mb_pi_o[0])).item())
print("Spatial seed 0 - Vector 0 diff:", torch.max(torch.abs(mb_ab_s[0] - mb_pi_s[0])).item())

overlap_o = 0
for i in range(100):
    dists = torch.norm(mb_pi_o - mb_ab_o[i:i+1], dim=1)
    if torch.min(dists).item() < 1e-4:
        overlap_o += 1

overlap_s = 0
for i in range(100):
    dists = torch.norm(mb_pi_s - mb_ab_s[i:i+1], dim=1)
    if torch.min(dists).item() < 1e-4:
        overlap_s += 1

print(f"Original Seed 0 overlap in first 100 coreset vectors: {overlap_o}/100")
print(f"Spatial Seed 0 overlap in first 100 coreset vectors: {overlap_s}/100")
