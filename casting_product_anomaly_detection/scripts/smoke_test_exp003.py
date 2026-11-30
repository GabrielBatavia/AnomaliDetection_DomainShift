import os
import sys
import json
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
import torch
import torch.nn.functional as F
from torchvision import transforms
import torchvision.transforms.functional as TF

BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
sys.path.insert(0, str(BASE_DIR))

from src.models.patchcore import PatchCore
from src.dataset.dataset import CastingDataset

EXP001_DIR = BASE_DIR / "experiments" / "001_patchcore_baseline"
EXP003_DIR = BASE_DIR / "experiments" / "004_illumination_shift_stress_test"
EXP003_DIR.mkdir(parents=True, exist_ok=True)


def apply_shift(img_f32: np.ndarray, family: str, param: float):
    """Apply photometric shift on [0, 1] float32 image [H, W, 3] in memory."""
    if family == "reference" or abs(param - 1.0) < 1e-9:
        raw = img_f32.copy()
    elif family == "brightness":
        raw = param * img_f32
    elif family == "gamma":
        # Convention: gamma < 1 brightens, gamma > 1 darkens
        raw = np.power(np.clip(img_f32, 0.0, 1.0), param)
    elif family == "contrast":
        mu = float(np.mean(img_f32))
        raw = mu + param * (img_f32 - mu)
    else:
        raise ValueError(f"Unknown family: {family}")

    clipped_low = float(np.mean(raw < 0.0))
    clipped_high = float(np.mean(raw > 1.0))
    shifted = np.clip(raw, 0.0, 1.0).astype(np.float32)
    return shifted, clipped_low, clipped_high


def preprocess_via_pil(shifted_f32: np.ndarray) -> torch.Tensor:
    uint8_img = np.round(shifted_f32 * 255.0).astype(np.uint8)
    pil_img = Image.fromarray(uint8_img, mode="RGB")
    tf = transforms.Compose([
        transforms.Resize((256, 256), interpolation=transforms.InterpolationMode.BILINEAR),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])
    return tf(pil_img)


def preprocess_via_float_tensor(shifted_f32: np.ndarray) -> torch.Tensor:
    t = torch.from_numpy(shifted_f32.transpose(2, 0, 1)).contiguous()
    t = TF.resize(t, [256, 256], interpolation=transforms.InterpolationMode.BILINEAR, antialias=True)
    t = TF.normalize(t, mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    return t


def run_smoke_test():
    print("=== EXP003 PRELIMINARY SMOKE TEST (10 NORMAL VALIDATION IMAGES) ===", flush=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    df_val = pd.read_csv(BASE_DIR / "data" / "splits" / "validation.csv").head(10)
    df_val_scores = pd.read_csv(EXP001_DIR / "validation_scores.csv").set_index("image_id")

    model = PatchCore(backbone_name="wide_resnet50_2", device=device)
    model.load_checkpoint(str(EXP001_DIR / "checkpoints" / "patchcore_model.pt"))

    with open(EXP001_DIR / "threshold.json", "r") as f:
        tau = float(json.load(f)["threshold_value"])

    # 1. Compare identity transform via PIL vs FloatTensor against saved EXP001 scores
    pil_diffs, f32_diffs = [], []
    orig_means = []
    for _, row in df_val.iterrows():
        img_id = row["image_id"]
        exp_sc = float(df_val_scores.loc[img_id, "anomaly_score"])
        with Image.open(BASE_DIR / row["relative_path"]) as im:
            arr_f32 = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
        orig_means.append(float(np.mean(arr_f32)))

        t_pil = preprocess_via_pil(arr_f32).unsqueeze(0)
        t_f32 = preprocess_via_float_tensor(arr_f32).unsqueeze(0)
        sc_pil, _ = model.predict(t_pil)
        sc_f32, _ = model.predict(t_f32)
        pil_diffs.append(abs(float(sc_pil.item()) - exp_sc))
        f32_diffs.append(abs(float(sc_f32.item()) - exp_sc))

    print(f"Identity equivalence vs EXP001 (max abs diff): PIL={max(pil_diffs):.6f}, Float32Tensor={max(f32_diffs):.6f}", flush=True)

    # 2. Verify shift directions & ranges across representative extreme conditions
    conditions = [
        ("reference", 1.00),
        ("brightness", 0.60),
        ("brightness", 1.40),
        ("gamma", 0.70),   # brightens
        ("gamma", 1.40),   # darkens
        ("contrast", 0.70),
        ("contrast", 1.30),
    ]
    smoke_rows = []
    for fam, par in conditions:
        means, stds, clips_l, clips_h, scores_f32 = [], [], [], [], []
        for _, row in df_val.iterrows():
            with Image.open(BASE_DIR / row["relative_path"]) as im:
                arr_f32 = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
            sh, cl, ch = apply_shift(arr_f32, fam, par)
            assert sh.min() >= 0.0 and sh.max() <= 1.0, "Out of [0, 1] range!"
            means.append(float(np.mean(sh)))
            stds.append(float(np.std(sh)))
            clips_l.append(cl)
            clips_h.append(ch)
            t = preprocess_via_float_tensor(sh).unsqueeze(0)
            sc, hm = model.predict(t)
            assert hm.shape == (1, 256, 256)
            scores_f32.append(float(sc.item()))

        smoke_rows.append({
            "family": fam,
            "param": par,
            "mean_intensity_01": round(float(np.mean(means)), 4),
            "mean_std_01": round(float(np.mean(stds)), 4),
            "mean_clipped_low": round(float(np.mean(clips_l)), 5),
            "mean_clipped_high": round(float(np.mean(clips_h)), 5),
            "mean_patchcore_score": round(float(np.mean(scores_f32)), 4),
            "pct_above_tau": round(float(np.mean(np.array(scores_f32) >= tau)), 4)
        })

    df_smoke = pd.DataFrame(smoke_rows)
    print(df_smoke.to_string(index=False), flush=True)

    # Assertions on physical direction
    ref_mean = float(df_smoke[df_smoke["family"] == "reference"]["mean_intensity_01"].iloc[0])
    b06_mean = float(df_smoke[(df_smoke["family"] == "brightness") & (df_smoke["param"] == 0.60)]["mean_intensity_01"].iloc[0])
    b14_mean = float(df_smoke[(df_smoke["family"] == "brightness") & (df_smoke["param"] == 1.40)]["mean_intensity_01"].iloc[0])
    g07_mean = float(df_smoke[(df_smoke["family"] == "gamma") & (df_smoke["param"] == 0.70)]["mean_intensity_01"].iloc[0])
    g14_mean = float(df_smoke[(df_smoke["family"] == "gamma") & (df_smoke["param"] == 1.40)]["mean_intensity_01"].iloc[0])
    ref_std = float(df_smoke[df_smoke["family"] == "reference"]["mean_std_01"].iloc[0])
    c07_std = float(df_smoke[(df_smoke["family"] == "contrast") & (df_smoke["param"] == 0.70)]["mean_std_01"].iloc[0])
    c13_std = float(df_smoke[(df_smoke["family"] == "contrast") & (df_smoke["param"] == 1.30)]["mean_std_01"].iloc[0])

    assert b06_mean < ref_mean < b14_mean, "Brightness direction failed!"
    assert g14_mean < ref_mean < g07_mean, "Gamma direction failed!"
    assert c07_std < ref_std < c13_std, "Contrast direction failed!"

    smoke_report = {
        "status": "PASSED",
        "num_val_samples": len(df_val),
        "identity_max_diff_pil_vs_exp001": float(max(pil_diffs)),
        "identity_max_diff_float32_vs_exp001": float(max(f32_diffs)),
        "direction_assertions": {
            "brightness_0.60_darker_and_1.40_brighter": True,
            "gamma_0.70_brighter_and_1.40_darker": True,
            "contrast_0.70_lower_sd_and_1.30_higher_sd": True,
        },
        "condition_preview": smoke_rows
    }
    with open(EXP003_DIR / "smoke_test_exp003.json", "w", encoding="utf-8") as f:
        json.dump(smoke_report, f, indent=2)
    print("=== EXP003 SMOKE TEST PASSED ===", flush=True)


if __name__ == "__main__":
    run_smoke_test()
