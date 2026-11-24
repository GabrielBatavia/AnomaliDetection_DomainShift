import torch
from torchvision import models, transforms
import torch.nn.functional as F
from PIL import Image

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

t = transforms.Compose([
    transforms.Resize((256, 256), interpolation=transforms.InterpolationMode.BILINEAR),
    transforms.ToTensor(),
    transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
])

img_path = "D:/Datasets/mvtec_ad2/sheet_metal/train/good/000_regular.png"
img_tensor = t(Image.open(img_path).convert("RGB"))

device = torch.device("cuda")

class FE(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.m = models.wide_resnet50_2(weights=models.Wide_ResNet50_2_Weights.DEFAULT).to(device)
        self.m.eval()
        self.f = {}
        self.m.layer2.register_forward_hook(lambda m, i, o: self.f.update({"l2": o}))
        self.m.layer3.register_forward_hook(lambda m, i, o: self.f.update({"l3": o}))
    def forward(self, x):
        self.f.clear()
        _ = self.m(x)
        l2 = self.f["l2"]
        l3 = self.f["l3"]
        h_ref, w_ref = l2.shape[-2:]
        l3_up = F.interpolate(l3, size=(h_ref, w_ref), mode="bilinear", align_corners=False)
        concat = torch.cat([l2, l3_up], dim=1)
        pooled = F.avg_pool2d(concat, kernel_size=3, stride=1, padding=1)
        b, d, h, w = pooled.shape
        return pooled.permute(0, 2, 3, 1).reshape(b, h*w, d)

fe = FE()

with torch.no_grad():
    # Pass 1: single image (batch size 1)
    out1 = fe(img_tensor.unsqueeze(0).to(device))
    
    # Pass 2: batch of 8 copies (batch size 8)
    b8 = torch.stack([img_tensor] * 8).to(device)
    out8 = fe(b8)[0:1]
    
    # Pass 3: batch of 16 copies (batch size 16)
    b16 = torch.stack([img_tensor] * 16).to(device)
    out16 = fe(b16)[0:1]

diff_1_8 = torch.max(torch.abs(out1 - out8)).item()
diff_8_16 = torch.max(torch.abs(out8 - out16)).item()
diff_1_16 = torch.max(torch.abs(out1 - out16)).item()

print(f"Diff batch 1 vs batch 8: {diff_1_8:.8e}")
print(f"Diff batch 8 vs batch 16: {diff_8_16:.8e}")
print(f"Diff batch 1 vs batch 16: {diff_1_16:.8e}")
