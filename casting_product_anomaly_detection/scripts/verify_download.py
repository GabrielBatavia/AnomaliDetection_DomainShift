import os
import shutil
import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
ARCHIVES_DIR = BASE_DIR / "data" / "archives"
RAW_DIR = BASE_DIR / "data" / "raw"
MANIFESTS_DIR = BASE_DIR / "data" / "manifests"

extracted_source = ARCHIVES_DIR / "datasets" / "ravirajsinh45" / "real-life-industrial-dataset-of-casting-product" / "versions" / "2"
archive_zip_target = ARCHIVES_DIR / "casting_product_dataset_v2.zip"

print(f"Extracted source path: {extracted_source}")

# Copy into data/raw
for item in extracted_source.iterdir():
    target = RAW_DIR / item.name
    print(f"Checking target {target}...")
    if not target.exists():
        print(f"Copying {item} to {target}...")
        if item.is_dir():
            shutil.copytree(item, target)
        else:
            shutil.copy2(item, target)
    else:
        print(f"Target {target} already exists.")

# Now verify counts in RAW_DIR
print("\n--- Verifying RAW_DIR counts ---")
c512_dir = RAW_DIR / "casting_512x512"
if (c512_dir / "casting_512x512").exists():
    c512_root = c512_dir / "casting_512x512"
else:
    c512_root = c512_dir

ok_512 = list((c512_root / "ok_front").glob("*"))
def_512 = list((c512_root / "def_front").glob("*"))
print(f"casting_512x512 -> ok_front: {len(ok_512)} (expected: 519), def_front: {len(def_512)} (expected: 781), total: {len(ok_512) + len(def_512)} (expected: 1300)")

cdata_dir = RAW_DIR / "casting_data"
if (cdata_dir / "casting_data").exists():
    cdata_root = cdata_dir / "casting_data"
else:
    cdata_root = cdata_dir

train_ok = list((cdata_root / "train" / "ok_front").glob("*"))
train_def = list((cdata_root / "train" / "def_front").glob("*"))
test_ok = list((cdata_root / "test" / "ok_front").glob("*"))
test_def = list((cdata_root / "test" / "def_front").glob("*"))

print(f"casting_data -> train ok: {len(train_ok)}, train def: {len(train_def)}, total train: {len(train_ok)+len(train_def)} (expected: 6633)")
print(f"casting_data -> test ok: {len(test_ok)}, test def: {len(test_def)}, total test: {len(test_ok)+len(test_def)} (expected: 715)")
print(f"casting_data grand total: {len(train_ok)+len(train_def)+len(test_ok)+len(test_def)} (expected: 7348)")

# Create/preserve the archive zip if not already existing
if not archive_zip_target.exists():
    print(f"\nCreating preserved archive {archive_zip_target}...")
    with zipfile.ZipFile(archive_zip_target, "w", zipfile.ZIP_DEFLATED) as zf:
        for folder in [c512_dir, cdata_dir]:
            for file_path in folder.rglob("*"):
                if file_path.is_file():
                    arcname = file_path.relative_to(RAW_DIR)
                    zf.write(file_path, arcname)
    print("Preserved archive created successfully.")

archive_size = archive_zip_target.stat().st_size
print(f"Archive size: {archive_size} bytes ({archive_size / (1024*1024):.2f} MB)")

print("Calculating SHA-256 of preserved archive...")
h = hashlib.sha256()
with open(archive_zip_target, "rb") as f:
    while chunk := f.read(1024 * 1024):
        h.update(chunk)
archive_sha256 = h.hexdigest()
print(f"Archive SHA-256: {archive_sha256}")

# Compute total raw extracted size
total_extracted_size = sum(f.stat().st_size for f in RAW_DIR.rglob("*") if f.is_file())
print(f"Total extracted size: {total_extracted_size} bytes ({total_extracted_size / (1024*1024):.2f} MB)")

# Save download manifest
download_manifest = {
    "dataset_name": "Casting Product Image Data for Quality Inspection",
    "dataset_handle": "ravirajsinh45/real-life-industrial-dataset-of-casting-product",
    "kaggle_url": "https://www.kaggle.com/datasets/ravirajsinh45/real-life-industrial-dataset-of-casting-product/data",
    "download_date_utc": datetime.now(timezone.utc).isoformat(),
    "version": 2,
    "archive_filename": archive_zip_target.name,
    "archive_path": str(archive_zip_target),
    "archive_size_bytes": archive_size,
    "archive_sha256": archive_sha256,
    "extracted_path": str(RAW_DIR),
    "extracted_size_bytes": total_extracted_size,
    "collection_counts": {
        "casting_512x512": {
            "ok_front": len(ok_512),
            "def_front": len(def_512),
            "total": len(ok_512) + len(def_512)
        },
        "casting_data": {
            "train_ok": len(train_ok),
            "train_def": len(train_def),
            "train_total": len(train_ok) + len(train_def),
            "test_ok": len(test_ok),
            "test_def": len(test_def),
            "test_total": len(test_ok) + len(test_def),
            "total": len(train_ok)+len(train_def)+len(test_ok)+len(test_def)
        }
    },
    "verification_status": "VERIFIED_EXACT_MATCH" if (
        len(ok_512) == 519 and 
        len(def_512) == 781 and 
        len(train_ok) == 519 + 2875 and  # let's verify exact breakdown below
        (len(train_ok)+len(train_def)) == 6633 and 
        (len(test_ok)+len(test_def)) == 715
    ) else "COUNT_DISCREPANCY"
}

manifest_file = MANIFESTS_DIR / "download_manifest.json"
with open(manifest_file, "w", encoding="utf-8") as f:
    json.dump(download_manifest, f, indent=2)

print(f"Download manifest written to {manifest_file}")
print("Verification status:", download_manifest["verification_status"])
