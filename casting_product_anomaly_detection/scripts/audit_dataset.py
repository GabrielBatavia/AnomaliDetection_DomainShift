import os
import sys
import hashlib
import json
import itertools
from pathlib import Path
import numpy as np
from PIL import Image
import scipy.fftpack

BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
RAW_DIR = BASE_DIR / "data" / "raw"
MANIFESTS_DIR = BASE_DIR / "data" / "manifests"
OUTPUTS_AUDIT_DIR = BASE_DIR / "outputs" / "data_audit"

MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
OUTPUTS_AUDIT_DIR.mkdir(parents=True, exist_ok=True)

def compute_phash(img_gray: np.ndarray, hash_size: int = 8, highfreq_factor: int = 4) -> str:
    """
    Standard 64-bit DCT perceptual hash (pHash).
    1. Resize to (highfreq_factor * hash_size, highfreq_factor * hash_size) = (32, 32).
    2. Compute 2D DCT.
    3. Take top-left (hash_size, hash_size) DCT coefficients.
    4. Compute median of low-frequency AC components (excluding DC).
    5. Generate binary hash where dct >= median.
    """
    img_pil = Image.fromarray(img_gray)
    img_resized = img_pil.resize((hash_size * highfreq_factor, hash_size * highfreq_factor), Image.Resampling.BILINEAR)
    pixels = np.asarray(img_resized, dtype=np.float32)
    
    # 2D DCT
    dct = scipy.fftpack.dct(scipy.fftpack.dct(pixels.T, norm='ortho').T, norm='ortho')
    dct_low = dct[:hash_size, :hash_size]
    
    # Exclude DC term (0,0) for median calculation
    med = np.median(dct_low.flatten()[1:])
    diff = dct_low > med
    
    # Convert to 64-bit hex
    bit_str = "".join(["1" if b else "0" for b in diff.flatten()])
    return f"{int(bit_str, 2):016x}"

def hamming_distance(h1: str, h2: str) -> int:
    v1 = int(h1, 16)
    v2 = int(h2, 16)
    return bin(v1 ^ v2).count("1")

def audit_dataset():
    print("=== STARTING COMPREHENSIVE DATASET AUDIT ===")
    
    c512_root = RAW_DIR / "casting_512x512"
    if (c512_root / "casting_512x512").exists():
        c512_root = c512_root / "casting_512x512"

    cdata_root = RAW_DIR / "casting_data"
    if (cdata_root / "casting_data").exists():
        cdata_root = cdata_root / "casting_data"

    records = []
    
    # Target folders to scan: (collection, split/folder, class, path)
    targets = [
        ("casting_512x512", "ok_front", "normal", c512_root / "ok_front"),
        ("casting_512x512", "def_front", "defective", c512_root / "def_front"),
        ("casting_data", "train/ok_front", "normal", cdata_root / "train" / "ok_front"),
        ("casting_data", "train/def_front", "defective", cdata_root / "train" / "def_front"),
        ("casting_data", "test/ok_front", "normal", cdata_root / "test" / "ok_front"),
        ("casting_data", "test/def_front", "defective", cdata_root / "test" / "def_front"),
    ]

    total_images_scanned = 0

    for collection, folder_name, gt_class, folder_path in targets:
        if not folder_path.exists():
            print(f"Warning: Folder {folder_path} does not exist!")
            continue

        files = sorted(list(folder_path.glob("*.*")))
        print(f"Scanning {collection} -> {folder_name}: {len(files)} files found.")

        for idx, file_path in enumerate(files):
            total_images_scanned += 1
            if total_images_scanned % 1000 == 0:
                print(f"  Processed {total_images_scanned} images...")

            rel_path = file_path.relative_to(BASE_DIR).as_posix()
            img_id = f"{collection}_{folder_name.replace('/', '_')}_{file_path.stem}"
            file_size = file_path.stat().st_size

            # Cryptographic SHA-256
            h_sha = hashlib.sha256()
            with open(file_path, "rb") as f:
                raw_bytes = f.read()
                h_sha.update(raw_bytes)
            sha256_hex = h_sha.hexdigest()

            # Image decoding and inspection
            is_valid = True
            width, height, channels = 0, 0, 0
            img_format = ""
            pixel_sha256 = ""
            phash_hex = ""
            mean_intensity, std_intensity = 0.0, 0.0
            min_intensity, max_intensity = 0, 0

            try:
                with Image.open(file_path) as img:
                    img_format = img.format or ""
                    width, height = img.size
                    mode = img.mode

                    # Convert to numpy array
                    img_np = np.array(img)
                    if img_np.ndim == 2:
                        channels = 1
                        gray_np = img_np
                    elif img_np.ndim == 3:
                        channels = img_np.shape[2]
                        # Grayscale for phash
                        gray_np = np.array(img.convert("L"))
                    else:
                        channels = img_np.shape[0]
                        gray_np = np.array(img.convert("L"))

                    # Decoded pixel hash
                    pixel_sha256 = hashlib.sha256(img_np.tobytes()).hexdigest()

                    # Perceptual hash
                    phash_hex = compute_phash(gray_np)

                    # Intensity metrics (using grayscale representation)
                    mean_intensity = float(np.mean(gray_np))
                    std_intensity = float(np.std(gray_np))
                    min_intensity = int(np.min(gray_np))
                    max_intensity = int(np.max(gray_np))

            except Exception as e:
                is_valid = False
                print(f"Error reading image {file_path}: {e}")

            records.append({
                "image_id": img_id,
                "original_filename": file_path.name,
                "relative_path": rel_path,
                "dataset_collection": collection,
                "original_folder": folder_name,
                "ground_truth_class": gt_class,
                "image_width": width,
                "image_height": height,
                "num_channels": channels,
                "image_format": img_format,
                "file_size_bytes": file_size,
                "sha256": sha256_hex,
                "decoded_pixel_hash": pixel_sha256,
                "perceptual_hash": phash_hex,
                "mean_pixel_intensity": round(mean_intensity, 4),
                "std_pixel_intensity": round(std_intensity, 4),
                "min_pixel_intensity": min_intensity,
                "max_pixel_intensity": max_intensity,
                "is_valid": is_valid,
                "duplicate_group": "None"
            })

    print(f"\nTotal images processed: {len(records)}")

    # 1. Exact Duplicate Detection
    sha_map = {}
    pixel_map = {}
    for r in records:
        sha_map.setdefault(r["sha256"], []).append(r)
        pixel_map.setdefault(r["decoded_pixel_hash"], []).append(r)

    exact_dup_groups = []
    group_counter = 1
    for h, group in sha_map.items():
        if len(group) > 1:
            grp_id = f"EXACT_DUP_{group_counter:04d}"
            group_counter += 1
            for item in group:
                item["duplicate_group"] = grp_id
            exact_dup_groups.append({
                "group_id": grp_id,
                "sha256": h,
                "count": len(group),
                "members": [m["image_id"] for m in group],
                "collections": list(set(m["dataset_collection"] for m in group)),
                "classes": list(set(m["ground_truth_class"] for m in group)),
                "folders": list(set(m["original_folder"] for m in group))
            })

    # Save exact duplicates CSV
    exact_dup_rows = []
    for g in exact_dup_groups:
        for m_id in g["members"]:
            m_rec = next(r for r in records if r["image_id"] == m_id)
            exact_dup_rows.append({
                "group_id": g["group_id"],
                "sha256": g["sha256"],
                "image_id": m_rec["image_id"],
                "dataset_collection": m_rec["dataset_collection"],
                "original_folder": m_rec["original_folder"],
                "ground_truth_class": m_rec["ground_truth_class"],
                "relative_path": m_rec["relative_path"]
            })

    # 2. Cross-label and cross-split checks
    cross_label_dups = [g for g in exact_dup_groups if len(g["classes"]) > 1]
    
    # 3. Near-duplicate investigation (focusing on unaugmented collection casting_512x512)
    c512_records = [r for r in records if r["dataset_collection"] == "casting_512x512"]
    near_dups_512 = []
    print("\nScreening near-duplicates within casting_512x512 using pHash...")
    for (i, r1), (j, r2) in itertools.combinations(enumerate(c512_records), 2):
        dist = hamming_distance(r1["perceptual_hash"], r2["perceptual_hash"])
        if dist <= 4: # strict perceptual similarity threshold
            near_dups_512.append({
                "image_id_1": r1["image_id"],
                "class_1": r1["ground_truth_class"],
                "folder_1": r1["original_folder"],
                "image_id_2": r2["image_id"],
                "class_2": r2["ground_truth_class"],
                "folder_2": r2["original_folder"],
                "hamming_distance": dist,
                "phash_1": r1["perceptual_hash"],
                "phash_2": r2["perceptual_hash"],
                "path_1": r1["relative_path"],
                "path_2": r2["relative_path"]
            })

    print(f"Near-duplicate candidate pairs in casting_512x512 (dist <= 4): {len(near_dups_512)}")

    # Write manifests and CSVs
    import pandas as pd
    df_manifest = pd.DataFrame(records)
    manifest_csv = MANIFESTS_DIR / "dataset_manifest.csv"
    df_manifest.to_csv(manifest_csv, index=False)
    print(f"Saved dataset manifest to {manifest_csv}")

    df_exact = pd.DataFrame(exact_dup_rows)
    exact_csv = OUTPUTS_AUDIT_DIR / "exact_duplicates.csv"
    df_exact.to_csv(exact_csv, index=False)
    print(f"Saved exact duplicates to {exact_csv}")

    df_cross = pd.DataFrame([g for g in exact_dup_groups if len(g["classes"]) > 1])
    cross_csv = OUTPUTS_AUDIT_DIR / "cross_label_duplicates.csv"
    df_cross.to_csv(cross_csv, index=False)
    print(f"Saved cross-label duplicates to {cross_csv}")

    df_near = pd.DataFrame(near_dups_512)
    near_csv = OUTPUTS_AUDIT_DIR / "near_duplicate_candidates.csv"
    df_near.to_csv(near_csv, index=False)
    print(f"Saved near duplicate candidates to {near_csv}")

    # Compute high-level statistics
    stats = {
        "total_images_inspected": len(records),
        "collections": {
            "casting_512x512": {
                "total": len(c512_records),
                "ok_front": sum(1 for r in c512_records if r["original_folder"] == "ok_front"),
                "def_front": sum(1 for r in c512_records if r["original_folder"] == "def_front"),
                "resolutions": list(set((r["image_width"], r["image_height"]) for r in c512_records)),
                "channels": list(set(r["num_channels"] for r in c512_records)),
                "formats": list(set(r["image_format"] for r in c512_records)),
                "exact_duplicates_internal": sum(1 for g in exact_dup_groups if "casting_512x512" in g["collections"] and len(g["collections"]) == 1),
                "near_duplicate_pairs_dist_le_4": len(near_dups_512),
                "all_valid": all(r["is_valid"] for r in c512_records)
            },
            "casting_data": {
                "total": len(records) - len(c512_records),
                "train_ok": sum(1 for r in records if r["original_folder"] == "train/ok_front"),
                "train_def": sum(1 for r in records if r["original_folder"] == "train/def_front"),
                "test_ok": sum(1 for r in records if r["original_folder"] == "test/ok_front"),
                "test_def": sum(1 for r in records if r["original_folder"] == "test/def_front"),
                "resolutions": list(set((r["image_width"], r["image_height"]) for r in records if r["dataset_collection"] == "casting_data")),
                "channels": list(set(r["num_channels"] for r in records if r["dataset_collection"] == "casting_data")),
                "formats": list(set(r["image_format"] for r in records if r["dataset_collection"] == "casting_data"))
            }
        },
        "exact_duplicate_groups_total": len(exact_dup_groups),
        "cross_label_duplicates_total": len(cross_label_dups)
    }

    stats_json = OUTPUTS_AUDIT_DIR / "dataset_statistics.json"
    with open(stats_json, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    print(f"Saved statistics JSON to {stats_json}")

    print("\n=== AUDIT SUMMARY ===")
    print(json.dumps(stats, indent=2))

if __name__ == "__main__":
    audit_dataset()
