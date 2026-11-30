import os
import sys
import shutil
import platform
import subprocess
from pathlib import Path

def run_inspection():
    print("=== SYSTEM & HARDWARE INSPECTION ===")
    print(f"Platform: {platform.platform()}")
    print(f"Processor: {platform.processor()}")
    print(f"Python: {sys.version}")
    print(f"Python Executable: {sys.executable}")
    
    # Disk Usage
    print("\n--- Disk Usage ---")
    for drive in ["C:\\", "F:\\", "D:\\"]:
        if os.path.exists(drive):
            total, used, free = shutil.disk_usage(drive)
            print(f"Drive {drive} - Total: {total / (1024**3):.2f} GB | Used: {used / (1024**3):.2f} GB | Free: {free / (1024**3):.2f} GB")
            
    # GPU / PyTorch
    print("\n--- PyTorch & GPU ---")
    try:
        import torch
        print(f"PyTorch Version: {torch.__version__}")
        print(f"CUDA Available: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            print(f"Device Count: {torch.cuda.device_count()}")
            print(f"Device 0 Name: {torch.cuda.get_device_name(0)}")
            cap = torch.cuda.get_device_capability(0)
            print(f"Compute Capability: {cap[0]}.{cap[1]}")
            mem = torch.cuda.get_device_properties(0).total_memory / (1024**3)
            print(f"Total VRAM: {mem:.2f} GB")
    except Exception as e:
        print(f"PyTorch error: {e}")

    # Check Packages
    print("\n--- Installed Packages ---")
    pkgs = ['torchvision', 'torchaudio', 'timm', 'scipy', 'sklearn', 'pandas', 'numpy', 'cv2', 'PIL', 'matplotlib', 'yaml', 'tqdm', 'kaggle', 'kagglehub']
    for p in pkgs:
        try:
            m = __import__(p)
            print(f"  {p}: {getattr(m, '__version__', 'available')}")
        except ImportError:
            print(f"  {p}: NOT installed")

    # Kaggle credentials
    print("\n--- Kaggle Credentials ---")
    kjson = Path.home() / ".kaggle" / "kaggle.json"
    print(f"Kaggle config path: {kjson} (exists: {kjson.exists()})")

    # Check F:\Datasets
    print("\n--- Checking F:\\Datasets and Existing Archives ---")
    if os.path.exists("F:\\Datasets"):
        print("F:\\Datasets contents:", os.listdir("F:\\Datasets"))
    else:
        print("F:\\Datasets does not exist")

if __name__ == "__main__":
    run_inspection()
