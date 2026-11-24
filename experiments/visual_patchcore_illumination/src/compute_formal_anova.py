import pandas as pd
import numpy as np
from pathlib import Path
import scipy.stats as stats

output_dir = Path("D:/SkripsiIndo/experiments/visual_patchcore_illumination/outputs/aspect_ratio_ablation")
m_file = output_dir / "factorial_metrics_all.csv"
df_m = pd.read_csv(m_file)

# Filter to Original condition and Original model
df = df_m[(df_m["variant"] == "original") & (df_m["condition"] == "original")].copy()

# Add factors
df["aspect"] = df["resolution"].apply(lambda r: "4:1" if ("1024" in r or "128" in r) else "1:1")
df["budget"] = df["resolution"].apply(lambda r: "high" if ("1024" in r or "512x512" in r) else "low")

print(f"Total rows for 2x2 ANOVA (3 seeds per cell = 12 observations): {len(df)}")

def run_two_way_anova(df, target_col):
    # Cell counts: 4 cells, n=3 each, total N=12
    # Grand mean
    grand_mean = df[target_col].mean()
    ss_total = np.sum((df[target_col] - grand_mean) ** 2)
    
    # Factor A: Aspect Ratio
    mean_aspect = df.groupby("aspect")[target_col].mean()
    ss_aspect = np.sum([len(group) * (group[target_col].mean() - grand_mean)**2 for _, group in df.groupby("aspect")])
    
    # Factor B: Pixel Budget
    mean_budget = df.groupby("budget")[target_col].mean()
    ss_budget = np.sum([len(group) * (group[target_col].mean() - grand_mean)**2 for _, group in df.groupby("budget")])
    
    # Cells (A x B)
    mean_cells = df.groupby(["aspect", "budget"])[target_col].mean()
    ss_cells = np.sum([len(group) * (group[target_col].mean() - grand_mean)**2 for _, group in df.groupby(["aspect", "budget"])])
    
    # Interaction
    ss_interaction = ss_cells - ss_aspect - ss_budget
    
    # Residual / Error
    ss_error = ss_total - ss_cells
    
    df_aspect = len(mean_aspect) - 1 # 1
    df_budget = len(mean_budget) - 1 # 1
    df_interaction = df_aspect * df_budget # 1
    df_error = len(df) - len(mean_cells) # 12 - 4 = 8
    df_total = len(df) - 1 # 11
    
    ms_aspect = ss_aspect / df_aspect
    ms_budget = ss_budget / df_budget
    ms_interaction = ss_interaction / df_interaction
    ms_error = ss_error / df_error
    
    f_aspect = ms_aspect / ms_error
    f_budget = ms_budget / ms_error
    f_interaction = ms_interaction / ms_error
    
    p_aspect = 1 - stats.f.cdf(f_aspect, df_aspect, df_error)
    p_budget = 1 - stats.f.cdf(f_budget, df_budget, df_error)
    p_interaction = 1 - stats.f.cdf(f_interaction, df_interaction, df_error)
    
    # Partial eta-squared: SS_effect / (SS_effect + SS_error)
    eta_sq_p_aspect = ss_aspect / (ss_aspect + ss_error)
    eta_sq_p_budget = ss_budget / (ss_budget + ss_error)
    eta_sq_p_interaction = ss_interaction / (ss_interaction + ss_error)
    
    # Total eta-squared: SS_effect / SS_total
    eta_sq_aspect = ss_aspect / ss_total
    eta_sq_budget = ss_budget / ss_total
    eta_sq_interaction = ss_interaction / ss_total
    
    res_df = pd.DataFrame([
        {"Source": "Aspect Ratio (A)", "SS": ss_aspect, "df": df_aspect, "MS": ms_aspect, "F": f_aspect, "p_value": p_aspect, "partial_eta2": eta_sq_p_aspect, "eta2": eta_sq_aspect},
        {"Source": "Pixel Budget (B)", "SS": ss_budget, "df": df_budget, "MS": ms_budget, "F": f_budget, "p_value": p_budget, "partial_eta2": eta_sq_p_budget, "eta2": eta_sq_budget},
        {"Source": "Interaction (A x B)", "SS": ss_interaction, "df": df_interaction, "MS": ms_interaction, "F": f_interaction, "p_value": p_interaction, "partial_eta2": eta_sq_p_interaction, "eta2": eta_sq_interaction},
        {"Source": "Residual Error", "SS": ss_error, "df": df_error, "MS": ms_error, "F": np.nan, "p_value": np.nan, "partial_eta2": np.nan, "eta2": ss_error / ss_total},
        {"Source": "Total", "SS": ss_total, "df": df_total, "MS": ss_total / df_total, "F": np.nan, "p_value": np.nan, "partial_eta2": np.nan, "eta2": 1.0},
    ]).round(4)
    return res_df

print("==============================================================")
print("=== TWO-WAY ANOVA: IMAGE AUROC ===")
print("==============================================================")
anova_img = run_two_way_anova(df, "image_auroc")
print(anova_img.to_string(index=False))

print("\n==============================================================")
print("=== TWO-WAY ANOVA: PIXEL AUROC ===")
print("==============================================================")
anova_px = run_two_way_anova(df, "pixel_auroc")
print(anova_px.to_string(index=False))

print("\n==============================================================")
print("=== TWO-WAY ANOVA: AU-PRO @ 0.05 ===")
print("==============================================================")
anova_pro = run_two_way_anova(df, "aupro_05")
print(anova_pro.to_string(index=False))
