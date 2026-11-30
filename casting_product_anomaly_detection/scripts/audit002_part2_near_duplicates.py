import os
import sys
import json
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
import cv2
import scipy.fftpack
import torch
import torch.nn.functional as F
from torchvision import models, transforms
import matplotlib.pyplot as plt

BASE_DIR = Path(r"F:\SkripsiIndo\casting_product_anomaly_detection")
OUT_DIR = BASE_DIR / "outputs" / "audit002"
CONTACT_DIR = OUT_DIR / "near_duplicate_contact_sheets"
CONTACT_DIR.mkdir(parents=True, exist_ok=True)


def compute_phash(gray_np: np.ndarray, hash_size: int = 8, highfreq_factor: int = 4) -> str:
    img_pil = Image.fromarray(gray_np)
    img_resized = img_pil.resize((hash_size * highfreq_factor, hash_size * highfreq_factor), Image.Resampling.BILINEAR)
    pixels = np.asarray(img_resized, dtype=np.float32)
    dct = scipy.fftpack.dct(scipy.fftpack.dct(pixels.T, norm="ortho").T, norm="ortho")
    dct_low = dct[:hash_size, :hash_size]
    med = np.median(dct_low.flatten()[1:])
    diff = dct_low > med
    bit_str = "".join(["1" if b else "0" for b in diff.flatten()])
    return f"{int(bit_str, 2):016x}"


def ssim_cv2(img1: np.ndarray, img2: np.ndarray, data_range: float = 255.0) -> float:
    """Fast OpenCV C++ Wang et al. (2004) SSIM with 11x11 Gaussian sigma=1.5 window."""
    C1 = (0.01 * data_range) ** 2
    C2 = (0.03 * data_range) ** 2
    i1 = img1.astype(np.float32)
    i2 = img2.astype(np.float32)
    mu1 = cv2.GaussianBlur(i1, (11, 11), 1.5)
    mu2 = cv2.GaussianBlur(i2, (11, 11), 1.5)
    mu1_sq = mu1 * mu1
    mu2_sq = mu2 * mu2
    mu1_mu2 = mu1 * mu2
    sigma1_sq = cv2.GaussianBlur(i1 * i1, (11, 11), 1.5) - mu1_sq
    sigma2_sq = cv2.GaussianBlur(i2 * i2, (11, 11), 1.5) - mu2_sq
    sigma12 = cv2.GaussianBlur(i1 * i2, (11, 11), 1.5) - mu1_mu2
    num = (2.0 * mu1_mu2 + C1) * (2.0 * sigma12 + C2)
    den = (mu1_sq + mu2_sq + C1) * (sigma1_sq + sigma2_sq + C2)
    return float(np.mean(num / den))


def run_near_duplicate_audit():
    print("=== AUDIT002: NEAR-DUPLICATE INVESTIGATION ===", flush=True)
    df_train = pd.read_csv(BASE_DIR / "data" / "splits" / "train.csv")
    df_val = pd.read_csv(BASE_DIR / "data" / "splits" / "validation.csv")
    df_test = pd.read_csv(BASE_DIR / "data" / "splits" / "test.csv")
    df_all = pd.concat([df_train, df_val, df_test], ignore_index=True)

    print(f"Loading {len(df_all)} images and computing pHash + WideResNet50-2 global embeddings...", flush=True)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    backbone = models.wide_resnet50_2(weights=models.Wide_ResNet50_2_Weights.IMAGENET1K_V1)
    backbone.fc = torch.nn.Identity()
    backbone.eval().to(device)

    tf = transforms.Compose([
        transforms.Resize((256, 256), interpolation=transforms.InterpolationMode.BILINEAR),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    phashes_int = []
    imgs_256 = []
    embeddings = []
    batch_tensors = []

    for idx, row in df_all.iterrows():
        p = BASE_DIR / row["relative_path"]
        with Image.open(p) as im:
            gray = np.asarray(im.convert("L"), dtype=np.uint8)
            ph = compute_phash(gray)
            phashes_int.append(int(ph, 16))
            im_256 = cv2.resize(gray, (256, 256), interpolation=cv2.INTER_LINEAR)
            imgs_256.append(im_256)
            batch_tensors.append(tf(im.convert("RGB")))

        if len(batch_tensors) == 32 or idx == len(df_all) - 1:
            bt = torch.stack(batch_tensors, dim=0).to(device)
            with torch.no_grad():
                emb = backbone(bt)
                emb = F.normalize(emb, dim=1)
                embeddings.append(emb.cpu())
            batch_tensors.clear()

    emb_matrix = torch.cat(embeddings, dim=0).numpy()
    phashes_int = np.array(phashes_int, dtype=np.uint64)

    print("Screening all 844,350 pairs for pHash Hamming distance <= 4...", flush=True)
    candidates = []
    N = len(df_all)
    for i in range(N):
        xor_vals = phashes_int[i] ^ phashes_int[i + 1 :]
        dists = np.array([int(x).bit_count() for x in xor_vals], dtype=np.int32)
        match_offsets = np.where(dists <= 4)[0]
        for off in match_offsets:
            j = i + 1 + int(off)
            candidates.append((i, j, int(dists[off])))

    print(f"Found {len(candidates)} candidate pairs with Hamming distance <= 4.", flush=True)

    # Precompute rotation matrices for 256x256
    rot_matrices = {deg: cv2.getRotationMatrix2D((128, 128), deg, 1.0) for deg in range(15, 360, 15)}

    cross_split_count = 0
    train_test_count = 0
    cross_label_count = 0
    review_rows = []

    for idx_pair, (i, j, d_h) in enumerate(candidates):
        if (idx_pair + 1) % 200 == 0:
            print(f"  Evaluated {idx_pair + 1}/{len(candidates)} pairs...", flush=True)

        r1 = df_all.iloc[i]
        r2 = df_all.iloc[j]
        sp1, sp2 = r1["split"], r2["split"]
        cl1, cl2 = r1["ground_truth_class"], r2["ground_truth_class"]

        is_cross_split = (sp1 != sp2)
        is_train_test = ({sp1, sp2} == {"train", "test"})
        is_cross_label = (cl1 != cl2)

        if is_cross_split:
            cross_split_count += 1
        if is_train_test:
            train_test_count += 1
        if is_cross_label:
            cross_label_count += 1

        im1 = imgs_256[i]
        im2 = imgs_256[j]
        mae = float(np.mean(np.abs(im1.astype(np.float32) - im2.astype(np.float32))))
        ssim_0 = ssim_cv2(im1, im2)
        cos_sim = float(np.dot(emb_matrix[i], emb_matrix[j]))

        best_rot_ssim = ssim_0
        best_rot_deg = 0
        # Alignment-aware rotation check for all train-test, cross-label, or d_h <= 2 pairs
        if is_train_test or is_cross_label or ssim_0 >= 0.60 or d_h <= 2:
            for deg, M in rot_matrices.items():
                im2_rot = cv2.warpAffine(im2, M, (256, 256), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                s = ssim_cv2(im1, im2_rot)
                if s > best_rot_ssim:
                    best_rot_ssim = s
                    best_rot_deg = deg

        is_exact = (r1["sha256"] == r2["sha256"]) or (r1["decoded_pixel_hash"] == r2["decoded_pixel_hash"])

        if is_exact:
            category = "Confirmed exact duplicate"
        elif is_cross_label:
            category = "Cross-label contradiction requiring review"
        elif (ssim_0 >= 0.85 or best_rot_ssim >= 0.85 or mae <= 8.0) and cos_sim >= 0.96:
            category = "Strong candidate for repeated capture of the same component"
        elif (ssim_0 >= 0.72 or best_rot_ssim >= 0.75) and cos_sim >= 0.93:
            category = "Ambiguous"
        else:
            category = "Similar geometry but apparently distinct component"

        review_rows.append({
            "pair_id": f"PAIR_{idx_pair+1:04d}",
            "image_id_1": r1["image_id"],
            "split_1": sp1,
            "class_1": cl1,
            "path_1": r1["relative_path"],
            "image_id_2": r2["image_id"],
            "split_2": sp2,
            "class_2": cl2,
            "path_2": r2["relative_path"],
            "phash_hamming_dist": d_h,
            "is_cross_split": is_cross_split,
            "is_train_test": is_train_test,
            "is_cross_label": is_cross_label,
            "pixel_mae_256": round(mae, 3),
            "ssim_unaligned": round(ssim_0, 4),
            "best_rot_ssim": round(best_rot_ssim, 4),
            "best_rot_deg": best_rot_deg,
            "backbone_cosine_sim": round(cos_sim, 4),
            "classification": category
        })

    df_rev = pd.DataFrame(review_rows)
    df_rev = df_rev.sort_values(
        by=["is_cross_label", "is_train_test", "best_rot_ssim", "phash_hamming_dist"],
        ascending=[False, False, False, True]
    ).reset_index(drop=True)
    df_rev.to_csv(OUT_DIR / "near_duplicate_review.csv", index=False)

    cat_counts = df_rev["classification"].value_counts().to_dict()
    tt_cat_counts = df_rev[df_rev["is_train_test"]]["classification"].value_counts().to_dict()

    summary = {
        "total_pairs_screened": int(N * (N - 1) // 2),
        "total_phash_candidates_le_4": len(df_rev),
        "cross_split_candidates": cross_split_count,
        "train_to_test_candidates": train_test_count,
        "cross_label_candidates": cross_label_count,
        "classification_counts_all": cat_counts,
        "classification_counts_train_to_test": tt_cat_counts,
        "max_ssim_unaligned": float(df_rev["ssim_unaligned"].max()) if len(df_rev) else 0.0,
        "max_best_rot_ssim": float(df_rev["best_rot_ssim"].max()) if len(df_rev) else 0.0,
        "min_pixel_mae_256": float(df_rev["pixel_mae_256"].min()) if len(df_rev) else 0.0,
        "max_backbone_cosine_sim": float(df_rev["backbone_cosine_sim"].max()) if len(df_rev) else 0.0
    }
    with open(OUT_DIR / "near_duplicate_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("Near-duplicate summary:", json.dumps(summary, indent=2), flush=True)

    def render_sheet(subset_df: pd.DataFrame, title: str, out_name: str, max_pairs: int = 12):
        sub = subset_df.head(max_pairs)
        if len(sub) == 0:
            return
        n = len(sub)
        fig, axes = plt.subplots(n, 3, figsize=(12, 3.3 * n))
        if n == 1:
            axes = np.array([axes])
        fig.suptitle(title, fontsize=13, fontweight="bold", y=0.995)
        for idx, (_, r) in enumerate(sub.iterrows()):
            im1 = np.asarray(Image.open(BASE_DIR / r["path_1"]).convert("L"))
            im2 = np.asarray(Image.open(BASE_DIR / r["path_2"]).convert("L"))
            diff = np.abs(im1.astype(np.int16) - im2.astype(np.int16)).astype(np.uint8)

            axes[idx, 0].imshow(im1, cmap="gray")
            axes[idx, 0].set_title(f"{r['image_id_1']}\n[{r['split_1']} | {r['class_1']}]", fontsize=8)
            axes[idx, 0].axis("off")

            axes[idx, 1].imshow(im2, cmap="gray")
            axes[idx, 1].set_title(f"{r['image_id_2']}\n[{r['split_2']} | {r['class_2']}]", fontsize=8)
            axes[idx, 1].axis("off")

            axes[idx, 2].imshow(diff, cmap="hot")
            axes[idx, 2].set_title(
                f"Abs Diff | dH={r['phash_hamming_dist']}, MAE={r['pixel_mae_256']:.1f}\n"
                f"SSIM0={r['ssim_unaligned']:.3f}, RotSSIM={r['best_rot_ssim']:.3f} ({r['best_rot_deg']}deg)\n"
                f"Cos={r['backbone_cosine_sim']:.3f} | {r['classification'][:28]}",
                fontsize=7.5
            )
            axes[idx, 2].axis("off")
        plt.tight_layout(rect=[0, 0, 1, 0.985])
        plt.savefig(CONTACT_DIR / out_name, dpi=160, bbox_inches="tight")
        plt.close()

    df_cl = df_rev[df_rev["is_cross_label"]].sort_values(by=["best_rot_ssim", "pixel_mae_256"], ascending=[False, True])
    render_sheet(df_cl, "Cross-Label Near-Duplicate Candidates (Top 12 by Rotational SSIM)", "contact_sheet_cross_label_top12.png", 12)

    df_tt = df_rev[df_rev["is_train_test"]].sort_values(by=["best_rot_ssim", "pixel_mae_256"], ascending=[False, True])
    render_sheet(df_tt, "Train-to-Test Near-Duplicate Candidates (Top 12 by Rotational SSIM)", "contact_sheet_train_test_top12.png", 12)

    df_top = df_rev.sort_values(by=["best_rot_ssim", "pixel_mae_256"], ascending=[False, True])
    render_sheet(df_top, "Highest Overall Visual Similarity Pairs in casting_512x512 (Top 12)", "contact_sheet_highest_similarity_top12.png", 12)

    print("Saved contact sheets to", CONTACT_DIR, flush=True)


if __name__ == "__main__":
    run_near_duplicate_audit()
