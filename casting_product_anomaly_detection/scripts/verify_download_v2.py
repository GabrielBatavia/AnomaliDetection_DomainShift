import hashlib
import json
import zipfile
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
ARCHIVES_DIR = BASE_DIR / "data" / "archives"
RAW_DIR = BASE_DIR / "data" / "raw"

def verify_raw_dataset_integrity() -> dict:
    c512_root = RAW_DIR / "casting_512x512" / "casting_512x512"
    cdata_root = RAW_DIR / "casting_data" / "casting_data"

    ok_512 = list((c512_root / "ok_front").glob("*"))
    def_512 = list((c512_root / "def_front").glob("*"))

    train_ok = list((cdata_root / "train" / "ok_front").glob("*"))
    train_def = list((cdata_root / "train" / "def_front").glob("*"))
    test_ok = list((cdata_root / "test" / "ok_front").glob("*"))
    test_def = list((cdata_root / "test" / "def_front").glob("*"))

    # Fixed exact count assertion (removed erroneous 519 + 2875 bug from verify_download.py)
    exact_match = (
        len(ok_512) == 519
        and len(def_512) == 781
        and len(train_ok) == 2875
        and len(train_def) == 3758
        and len(test_ok) == 262
        and len(test_def) == 453
    )

    archive_zip = ARCHIVES_DIR / "casting_product_dataset_v2.zip"
    archive_size = archive_zip.stat().st_size if archive_zip.exists() else 0
    total_extracted_size = sum(f.stat().st_size for f in RAW_DIR.rglob("*") if f.is_file())

    return {
        "verified_utc": datetime.now(timezone.utc).isoformat(),
        "archive_provenance": "LOCALLY_GENERATED_ARCHIVAL_COPY_FROM_KAGGLEHUB_EXTRACTION",
        "archive_path": str(archive_zip),
        "archive_size_bytes": archive_size,
        "extracted_size_bytes": total_extracted_size,
        "counts_verified_exact": exact_match,
        "casting_512x512": {"ok_front": len(ok_512), "def_front": len(def_512), "total": len(ok_512) + len(def_512)},
        "casting_data": {
            "train_ok": len(train_ok),
            "train_def": len(train_def),
            "test_ok": len(test_ok),
            "test_def": len(test_def),
            "total": len(train_ok) + len(train_def) + len(test_ok) + len(test_def),
        },
    }

if __name__ == "__main__":
    print(json.dumps(verify_raw_dataset_integrity(), indent=2))
