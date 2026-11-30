import numpy as np
from typing import Dict, Any, Tuple
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    roc_curve,
    precision_recall_curve
)

def compute_evaluation_metrics(
    y_true: np.ndarray,
    y_scores: np.ndarray,
    threshold: float
) -> Dict[str, Any]:
    """
    Compute full suite of classification and ranking metrics for anomaly detection.
    Args:
        y_true: Binary ground truth labels (0=normal, 1=defective)
        y_scores: Continuous anomaly scores
        threshold: Decision threshold calibrated on validation set
    """
    y_true = np.asarray(y_true, dtype=int)
    y_scores = np.asarray(y_scores, dtype=float)
    y_pred = (y_scores >= threshold).astype(int)

    # Image-level AUROC & Average Precision
    try:
        auroc = float(roc_auc_score(y_true, y_scores))
    except Exception:
        auroc = 0.0

    try:
        ap = float(average_precision_score(y_true, y_scores))
    except Exception:
        ap = 0.0

    # Confusion Matrix
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()

    # Classification metrics at operational threshold
    acc = float(accuracy_score(y_true, y_pred))
    bal_acc = float(balanced_accuracy_score(y_true, y_pred))
    prec = float(precision_score(y_true, y_pred, zero_division=0))
    rec = float(recall_score(y_true, y_pred, zero_division=0)) # Sensitivity
    f1 = float(f1_score(y_true, y_pred, zero_division=0))

    # Specificity = TN / (TN + FP)
    spec = float(tn / (tn + fp)) if (tn + fp) > 0 else 0.0

    # Rates
    fpr = float(fp / (tn + fp)) if (tn + fp) > 0 else 0.0
    fnr = float(fn / (tp + fn)) if (tp + fn) > 0 else 0.0

    # Curves
    fpr_curve, tpr_curve, roc_thresh = roc_curve(y_true, y_scores)
    pr_curve_p, pr_curve_r, pr_thresh = precision_recall_curve(y_true, y_scores)

    return {
        "auroc": round(auroc, 5),
        "average_precision": round(ap, 5),
        "calibrated_threshold": round(float(threshold), 5),
        "accuracy": round(acc, 5),
        "balanced_accuracy": round(bal_acc, 5),
        "precision": round(prec, 5),
        "recall_sensitivity": round(rec, 5),
        "specificity": round(spec, 5),
        "f1_score": round(f1, 5),
        "false_positive_rate": round(fpr, 5),
        "false_negative_rate": round(fnr, 5),
        "confusion_matrix": {
            "true_negatives": int(tn),
            "false_positives": int(fp),
            "false_negatives": int(fn),
            "true_positives": int(tp)
        },
        "curves": {
            "roc_fpr": fpr_curve.tolist(),
            "roc_tpr": tpr_curve.tolist(),
            "pr_precision": pr_curve_p.tolist(),
            "pr_recall": pr_curve_r.tolist()
        }
    }
