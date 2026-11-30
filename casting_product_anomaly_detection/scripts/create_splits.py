import os
import sys
import json
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
MANIFEST_PATH = BASE_DIR / "data" / "manifests" / "dataset_manifest.csv"
SPLITS_DIR = BASE_DIR / "data" / "splits"

SPLITS_DIR.mkdir(parents=True, exist_ok=True)

def create_and_verify_splits():
    print("=== CREATING AND VERIFYING DATASET SPLITS ===")
    if not MANIFEST_PATH.exists():
        print(f"Error: Manifest {MANIFEST_PATH} does not exist!")
        return

    df = pd.read_csv(MANIFEST_PATH)
    # Strict filter for unaugmented collection casting_512x512
    df_512 = df[df["dataset_collection"] == "casting_512x512"].copy()
    print(f"Total unaugmented images in casting_512x512: {len(df_512)}")

    df_ok = df_512[df_512["ground_truth_class"] == "normal"].copy()
    df_def = df_512[df_512["ground_truth_class"] == "defective"].copy()

    n_ok = len(df_ok)
    n_def = len(df_def)
    print(f"Normal images (ok_front): {n_ok} (expected: 519)")
    print(f"Defective images (def_front): {n_def} (expected: 781)")

    if n_ok != 519 or n_def != 781:
        print("Warning: Counts differ from initial expectation!")

    # Deterministic shuffle of normal images using seed 42
    df_ok_shuffled = df_ok.sample(frac=1.0, random_state=42).reset_index(drop=True)

    # Planned counts: Train 350, Val 80, Test Normal 89
    n_train = 350
    n_val = 80
    n_test_ok = n_ok - n_train - n_val # 89

    df_train = df_ok_shuffled.iloc[:n_train].copy()
    df_val = df_ok_shuffled.iloc[n_train:n_train + n_val].copy()
    df_test_ok = df_ok_shuffled.iloc[n_train + n_val:].copy()
    df_test_def = df_def.copy()

    # Combine test set: normal (89) + defective (781)
    df_test = pd.concat([df_test_ok, df_test_def], axis=0).sample(frac=1.0, random_state=42).reset_index(drop=True)

    # Assign numeric labels: 0 for normal, 1 for defective
    df_train["numeric_label"] = 0
    df_train["split"] = "train"

    df_val["numeric_label"] = 0
    df_val["split"] = "validation"

    df_test["numeric_label"] = df_test["ground_truth_class"].map({"normal": 0, "defective": 1})
    df_test["split"] = "test"

    cols_to_keep = [
        "image_id", "original_filename", "relative_path", "dataset_collection",
        "original_folder", "ground_truth_class", "numeric_label", "split",
        "sha256", "decoded_pixel_hash", "perceptual_hash", "duplicate_group"
    ]

    train_csv = SPLITS_DIR / "train.csv"
    val_csv = SPLITS_DIR / "validation.csv"
    test_csv = SPLITS_DIR / "test.csv"

    df_train[cols_to_keep].to_csv(train_csv, index=False)
    df_val[cols_to_keep].to_csv(val_csv, index=False)
    df_test[cols_to_keep].to_csv(test_csv, index=False)

    print(f"Saved Train Split ({len(df_train)} rows): {train_csv}")
    print(f"Saved Validation Split ({len(df_val)} rows): {val_csv}")
    print(f"Saved Test Split ({len(df_test)} rows): {test_csv}")

    # Rigorous Verification Checks
    train_ids = set(df_train["image_id"])
    val_ids = set(df_val["image_id"])
    test_ids = set(df_test["image_id"])

    intersect_tr_val = train_ids.intersection(val_ids)
    intersect_tr_te = train_ids.intersection(test_ids)
    intersect_val_te = val_ids.intersection(test_ids)

    train_classes = set(df_train["ground_truth_class"])
    val_classes = set(df_val["ground_truth_class"])
    test_classes = set(df_test["ground_truth_class"])

    # Duplicate group leakage check
    dup_leakage_detected = False
    leaking_groups = []
    
    # Check duplicate groups across splits
    all_assigned = pd.concat([df_train, df_val, df_test], axis=0)
    grouped = all_assigned[all_assigned["duplicate_group"] != "None"].groupby("duplicate_group")["split"].nunique()
    leaking = grouped[grouped > 1]
    if len(leaking) > 0:
        dup_leakage_detected = True
        leaking_groups = list(leaking.index)

    verification = {
        "status": "PASSED" if (
            len(intersect_tr_val) == 0 and
            len(intersect_tr_te) == 0 and
            len(intersect_val_te) == 0 and
            train_classes == {"normal"} and
            val_classes == {"normal"} and
            test_classes == {"normal", "defective"} and
            not dup_leakage_detected
        ) else "FAILED",
        "split_summary": {
            "train": {
                "normal": int((df_train["ground_truth_class"] == "normal").sum()),
                "defective": int((df_train["ground_truth_class"] == "defective").sum()),
                "total": len(df_train)
            },
            "validation": {
                "normal": int((df_val["ground_truth_class"] == "normal").sum()),
                "defective": int((df_val["ground_truth_class"] == "defective").sum()),
                "total": len(df_val)
            },
            "test": {
                "normal": int((df_test["ground_truth_class"] == "normal").sum()),
                "defective": int((df_test["ground_truth_class"] == "defective").sum()),
                "total": len(df_test)
            },
            "total_samples": len(df_train) + len(df_val) + len(df_test)
        },
        "leakage_checks": {
            "zero_train_val_overlap": len(intersect_tr_val) == 0,
            "zero_train_test_overlap": len(intersect_tr_te) == 0,
            "zero_val_test_overlap": len(intersect_val_te) == 0,
            "train_is_strictly_normal_only": train_classes == {"normal"},
            "val_is_strictly_normal_only": val_classes == {"normal"},
            "test_contains_both_classes": test_classes == {"normal", "defective"},
            "duplicate_group_cross_split_leakage": dup_leakage_detected,
            "leaking_duplicate_groups": leaking_groups
        }
    }

    config = {
        "random_seed": 42,
        "dataset_collection": "casting_512x512",
        "target_train_normal": n_train,
        "target_val_normal": n_val,
        "target_test_normal": n_test_ok,
        "target_test_defective": n_def,
        "train_contains_defective": False,
        "val_contains_defective": False,
        "shuffled": True
    }

    with open(SPLITS_DIR / "split_config.json", "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

    with open(SPLITS_DIR / "split_verification.json", "w", encoding="utf-8") as f:
        json.dump(verification, f, indent=2)

    print("\n=== SPLIT VERIFICATION RESULT ===")
    print(json.dumps(verification, indent=2))

if __name__ == "__main__":
    create_and_verify_splits()
