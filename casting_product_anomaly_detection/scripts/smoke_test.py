import os
import sys
import time
from pathlib import Path
import torch
from torch.utils.data import DataLoader, Subset

# Ensure src is in sys.path
BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
sys.path.insert(0, str(BASE_DIR))

from src.dataset.dataset import CastingDataset
from src.models.patchcore import PatchCore

def run_smoke_test():
    print("=== STARTING PATCHCORE PIPELINE SMOKE TEST ===")
    start_time = time.time()
    report_lines = [
        "# PATCHCORE PIPELINE SMOKE TEST REPORT",
        f"**Date:** {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"**Host Platform:** Windows 11",
        f"**PyTorch Version:** {torch.__version__}",
        f"**CUDA Device Available:** {torch.cuda.is_available()}",
        f"**Selected Device:** {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU'}",
        "\n---",
        "## 1. Unit Verification Steps & Results\n"
    ]

    splits_dir = BASE_DIR / "data" / "splits"
    train_csv = splits_dir / "train.csv"
    val_csv = splits_dir / "validation.csv"
    test_csv = splits_dir / "test.csv"

    # Step 1: Verify Dataset Loading & Preprocessing
    print("Step 1: Checking dataset loading and tensor dimensions...")
    ds_train = CastingDataset(split_csv_path=str(train_csv), base_dir=str(BASE_DIR), image_size=256)
    ds_val = CastingDataset(split_csv_path=str(val_csv), base_dir=str(BASE_DIR), image_size=256)
    ds_test = CastingDataset(split_csv_path=str(test_csv), base_dir=str(BASE_DIR), image_size=256)

    sample_train = ds_train[0]
    img_t = sample_train["image"]
    assert img_t.shape == (3, 256, 256), f"Unexpected tensor shape: {img_t.shape}"
    assert img_t.dtype == torch.float32, f"Unexpected dtype: {img_t.dtype}"
    assert sample_train["label"] == 0, f"Train sample must be normal (0), got {sample_train['label']}"
    report_lines.append(f"- **Step 1 - Dataset & Tensor Preprocessing:** PASSED. Loaded image tensor shape: `{tuple(img_t.shape)}` (Channels, Height, Width), Dtype: `{img_t.dtype}`.")

    # Step 2: Verify Normal-Only Training Invariant
    print("Step 2: Verifying normal-only training invariant...")
    labels_train = set(ds_train.df["numeric_label"])
    classes_train = set(ds_train.df["ground_truth_class"])
    assert labels_train == {0} and classes_train == {"normal"}, "Training set contains defective samples!"
    report_lines.append(f"- **Step 2 - Normal-Only Training Guard:** PASSED. Labels in train set: `{labels_train}`, Classes: `{classes_train}`. Defective count: `0`.")

    # Step 3: Instantiate PatchCore Model
    print("Step 3: Instantiating PatchCore model...")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = PatchCore(
        backbone_name="wide_resnet50_2",
        layers=("layer2", "layer3"),
        input_size=256,
        coreset_ratio=0.1,
        device=device,
        random_seed=42
    )
    report_lines.append(f"- **Step 3 - Model Instantiation:** PASSED. Backbone: `WideResNet50-2`, Feature Layers: `layer2 + layer3`, Target Device: `{device}`.")

    # Step 4: Smoke Test Feature Extraction
    print("Step 4: Testing feature extraction on small batch...")
    dummy_input = torch.randn(2, 3, 256, 256).to(device)
    patches, spatial_shape = model.extract_patch_features(dummy_input)
    assert patches.shape[0] == 2
    assert patches.shape[-1] == 1536 # 512 + 1024
    assert spatial_shape == (32, 32)
    report_lines.append(f"- **Step 4 - Patch Feature Extraction:** PASSED. Extracted patch tensor shape: `{tuple(patches.shape)}`, Spatial Grid: `{spatial_shape}`, Feature Dimension: `{patches.shape[-1]}`.")

    # Step 5: Smoke Fit Memory Bank on Subset (10 normal images)
    print("Step 5: Testing memory bank fitting on 10 training samples...")
    subset_train = Subset(ds_train, list(range(10)))
    loader_subset = DataLoader(subset_train, batch_size=4, shuffle=False)
    model.fit_memory_bank(loader_subset)
    assert model.memory_bank is not None
    assert model.memory_bank.shape[-1] == 1536
    report_lines.append(f"- **Step 5 - Memory Bank & Coreset Fitting:** PASSED. Raw patches: `{10 * 1024}`, Coreset anchors retained: `{model.memory_bank.shape[0]}`.")

    # Step 6: Smoke Test Inference on Validation Samples
    print("Step 6: Testing inference on 4 validation samples...")
    subset_val = Subset(ds_val, list(range(4)))
    loader_val = DataLoader(subset_val, batch_size=4, shuffle=False)
    for batch in loader_val:
        scores, heatmaps = model.predict(batch["image"])
        break
    assert scores.shape == (4,)
    assert heatmaps.shape == (4, 256, 256)
    report_lines.append(f"- **Step 6 - Nearest-Neighbor Scoring & Heatmap Generation:** PASSED. Batch anomaly scores: `{scores.cpu().numpy().tolist()}`, Heatmaps shape: `{tuple(heatmaps.shape)}`.")

    # Step 7: Smoke Test Checkpoint Save & Reload
    print("Step 7: Testing checkpoint save and reload...")
    smoke_ckpt_path = BASE_DIR / "checkpoints" / "smoke_test_patchcore.pt"
    model.save_checkpoint(str(smoke_ckpt_path))
    assert smoke_ckpt_path.exists()

    model_reloaded = PatchCore(backbone_name="wide_resnet50_2", device=device)
    model_reloaded.load_checkpoint(str(smoke_ckpt_path))
    assert model_reloaded.memory_bank is not None
    assert model_reloaded.memory_bank.shape == model.memory_bank.shape
    report_lines.append(f"- **Step 7 - Model Checkpoint Serialization:** PASSED. Checkpoint file written and reloaded successfully (`{smoke_ckpt_path.name}`).")

    # Clean up smoke checkpoint
    if smoke_ckpt_path.exists():
        smoke_ckpt_path.unlink()

    duration = time.time() - start_time
    report_lines.append(f"\n---")
    report_lines.append(f"## 2. Summary & Readiness Assessment\n")
    report_lines.append(f"All 7 unit verification gates passed with zero errors or warnings.")
    report_lines.append(f"- **Total Smoke Test Duration:** {duration:.2f} seconds.")
    report_lines.append(f"- **Status:** **FULLY READY FOR EXP001_PATCHCORE_ORIGINAL_BASELINE**.")

    report_path = BASE_DIR / "logs" / "SMOKE_TEST_REPORT.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))

    print(f"\n=== SMOKE TEST PASSED! Written to {report_path} ===")

if __name__ == "__main__":
    run_smoke_test()
