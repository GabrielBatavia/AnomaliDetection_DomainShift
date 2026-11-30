import os
from pathlib import Path
from typing import Callable, Optional, Tuple, Dict, Any
import pandas as pd
from PIL import Image
import torch
from torch.utils.data import Dataset
from torchvision import transforms

class CastingDataset(Dataset):
    """
    PyTorch Dataset for Casting Product Anomaly Detection.
    Reads image paths and ground-truth metadata from verified split CSVs.
    """
    def __init__(
        self,
        split_csv_path: str,
        base_dir: str = r"F:\SkripsiIndo\casting_product_anomaly_detection",
        image_size: int = 256,
        transform: Optional[Callable] = None
    ):
        self.base_dir = Path(base_dir)
        self.df = pd.read_csv(split_csv_path)
        self.image_size = image_size

        if transform is not None:
            self.transform = transform
        else:
            # Standard ImageNet preprocessing
            self.transform = transforms.Compose([
                transforms.Resize((image_size, image_size), interpolation=transforms.InterpolationMode.BILINEAR),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
            ])

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        row = self.df.iloc[idx]
        image_path = self.base_dir / row["relative_path"]

        # Ensure image is opened as RGB (3 channels)
        with Image.open(image_path) as img:
            img_rgb = img.convert("RGB")
            tensor_img = self.transform(img_rgb)

        return {
            "image": tensor_img,
            "label": int(row["numeric_label"]),
            "ground_truth_class": row["ground_truth_class"],
            "image_id": row["image_id"],
            "relative_path": row["relative_path"],
            "original_filename": row["original_filename"]
        }
