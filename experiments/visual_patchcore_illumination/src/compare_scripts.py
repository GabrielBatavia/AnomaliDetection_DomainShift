from pathlib import Path
import re

p1 = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/src/run_matched_multiseed_reconciliation.py")
p2 = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/src/run_aspect_ratio_ablation.py")

t1 = p1.read_text()
t2 = p2.read_text()

print("Transforms in script 1:")
for line in t1.splitlines():
    if "transforms." in line or "Resize" in line:
        print("  S1:", line)

print("\nTransforms in script 2:")
for line in t2.splitlines():
    if "transforms." in line or "Resize" in line:
        print("  S2:", line)

print("\nCoreset projection in script 1:")
for line in t1.splitlines():
    if "proj" in line or "chunk" in line:
        print("  S1:", line)

print("\nCoreset projection in script 2:")
for line in t2.splitlines():
    if "proj" in line or "chunk" in line:
        print("  S2:", line)
