import torch
from pathlib import Path
from PIL import Image
from torchvision import transforms, models
import torch.nn.functional as F

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

# Let's check image 0 patch 0
from inspect_mvtec_ad2 import MVTecAD2Auditor
auditor = MVTecAD2Auditor("D:/Datasets/mvtec_ad2", "sheet_metal")
train_items = auditor.index_normal_split(auditor.discover_splits()["train"])
img_path = train_items[0]["file_path"]

# Approach 1: torchvision.transforms.Resize((256, 256), antialias=True)
t1 = transforms.Compose([
    transforms.Resize((256, 256), interpolation=transforms.InterpolationMode.BILINEAR),
    transforms.ToTensor(),
    transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
])

# Approach 2: torchvision.transforms.Resize((256, 256), antialias=False)
t2 = transforms.Compose([
    transforms.Resize((256, 256), interpolation=transforms.InterpolationMode.BILINEAR, antialias=False),
    transforms.ToTensor(),
    transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
])

# Approach 3: PIL resize then ToTensor
t3 = transforms.Compose([
    transforms.ToTensor(),
    transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
])

img = Image.open(img_path).convert("RGB")
x1 = t1(img)
x2 = t2(img)
x3 = t3(img.resize((256, 256), Image.BILINEAR))

print("Diff between t1 and t2 (antialias True vs False):", torch.max(torch.abs(x1 - x2)).item())
print("Diff between t1 and t3 (torchvision vs PIL resize):", torch.max(torch.abs(x1 - x3)).item())
