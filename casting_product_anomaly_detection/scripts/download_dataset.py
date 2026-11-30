import os
import sys
import shutil
import hashlib
import json
import zipfile
from datetime import datetime
from pathlib import Path

# Target directories
BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
ARCHIVES_DIR = BASE_DIR / "data" / "archives"
RAW_DIR = BASE_DIR / "data" / "raw"
MANIFESTS_DIR = BASE_DIR / "data" / "manifests"

ARCHIVES_DIR.mkdir(parents=True, exist_ok=True)
RAW_DIR.mkdir(parents=True, exist_ok=True)
MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)

# Set cache to archives dir
os.environ["KAGGLEHUB_CACHE"] = str(ARCHIVES_DIR)

print("Importing kagglehub...")
import kagglehub

dataset_handle = "ravirajsinh45/real-life-industrial-dataset-of-casting-product"
print(f"Downloading dataset '{dataset_handle}' via kagglehub...")
downloaded_path = kagglehub.dataset_download(dataset_handle)
print(f"Downloaded path: {downloaded_path}")

downloaded_path = Path(downloaded_path)
print(f"Contents of downloaded path: {list(downloaded_path.iterdir())}")

# Let's inspect what is in downloaded_path
all_files = list(downloaded_path.rglob("*"))
print(f"Total files in downloaded path: {len(all_files)}")
