"""
Standalone evaluation script.
Run after training: python evaluate.py
Generates: evaluation_report.json + plots (if matplotlib available)
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    roc_curve, auc, precision_recall_curve,
    confusion_matrix, classification_report,
    accuracy_score, f1_score, roc_auc_score
)

try:
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    HAS_PLOT = True
except ImportError:
    HAS_PLOT = False


ARTIFACTS = "artifacts"


def load_artifacts():
    model        = joblib.load(os.path.join(ARTIFACTS, "model.pkl"))
    scaler       = joblib.load(os.path.join(ARTIFACTS, "scaler.pkl"))
    feature_cols = joblib.load(os.path.join(ARTIFACTS, "feature_cols.pkl"))
    X_test  = pd.read_parquet(os.path.join(ARTIFACTS, "X_test.parquet"))
    y_test  = pd.read_parquet(os.path.join(ARTIFACTS, "y_test.parquet"))["target"]
    return model, scaler, feature_cols, X_test, y_test


def roc_data(y_test, y_proba) -> dict:
    fpr, tpr, thresholds = roc_curve(y_test, y_proba)
    roc_auc = auc(fpr, tpr)
    # Optimal threshold (Youden's J)
    j_scores = tpr - fpr
    optimal_idx = np.argmax(j_scores)
    return {
        "fpr":               fpr.tolist(),
        "tpr":               tpr.tolist(),
        "thresholds":        thresholds.tolist(),
        "auc":               round(roc_auc, 4),
        "optimal_threshold": round(float(thresholds[optimal_idx]), 4),
        "optimal_tpr":       round(float(tpr[optimal_idx]), 4),
        "optimal_fpr":       round(float(fpr[optimal_idx]), 4),
    }


def pr_data(y_test, y_proba) -> dict:
    precision, recall, thresholds = precision_recall_curve(y_test, y_proba)
    pr_auc = auc(recall, precision)
    return {
        "precision": precision.tolist(),
        "recall":    recall.tolist(),
        "auc":       round(pr_auc, 4),
    }


def threshold_analysis(y_test, y_proba) -> list[dict]:
    """F1 / precision / recall at different decision thresholds."""
    results = []
    for t in np.arange(0.3, 0.8, 0.05):
        y_pred_t = (y_proba >= t).astype(int)
        results.append({
            "threshold": round(t, 2),
            "accuracy":  round(accuracy_score(y_test, y_pred_t), 4),
            "f1":        round(f1_score(y_test, y_pred_t, zero_division=0), 4),
            "precision": round(float(np.sum((y_pred_t == 1) & (y_test == 1)) /
                               max(np.sum(y_pred_t == 1), 1)), 4),
            "recall":    round(float(np.sum((y_pred_t == 1) & (y_test == 1)) /
                               max(np.sum(y_test == 1), 1)), 4),
        })
    return results


def plot_all(roc, pr, cm, feature_importance: dict, out_dir: str = "artifacts"):
    """Generate 4-panel evaluation figure."""
    if not HAS_PLOT:
        print("matplotlib not installed — skipping plots")
        return

    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("Diabetes Prediction Model — Evaluation Report", fontsize=14, fontweight="bold")

    # ROC curve
    ax = axes[0, 0]
    ax.plot(roc["fpr"], roc["tpr"], color="#3B82F6", lw=2, label=f"AUC = {roc['auc']:.4f}")
    ax.plot([0,1],[0,1],"--", color="gray", alpha=0.5)
    ax.scatter(roc["optimal_fpr"], roc["optimal_tpr"], color="red", zorder=5, label=f"Optimal threshold={roc['optimal_threshold']:.2f}")
    ax.set(title="ROC Curve", xlabel="False Positive Rate", ylabel="True Positive Rate")
    ax.legend(loc="lower right")
    ax.grid(alpha=0.3)

    # PR curve
    ax = axes[0, 1]
    ax.plot(pr["recall"], pr["precision"], color="#10B981", lw=2, label=f"PR AUC = {pr['auc']:.4f}")
    ax.set(title="Precision-Recall Curve", xlabel="Recall", ylabel="Precision")
    ax.legend(loc="upper right")
    ax.grid(alpha=0.3)

    # Confusion matrix
    ax = axes[1, 0]
    im = ax.imshow(cm, interpolation="nearest", cmap="Blues")
    ax.set(title="Confusion Matrix", xticks=[0,1], yticks=[0,1],
           xticklabels=["Non-Diabetic","Diabetic"],
           yticklabels=["Non-Diabetic","Diabetic"])
    ax.set_xlabel("Predicted")
    ax.set_ylabel("Actual")
    fig.colorbar(im, ax=ax)
    for i in range(2):
        for j in range(2):
            ax.text(j, i, str(cm[i][j]), ha="center", va="center",
                    color="white" if cm[i][j] > cm.max()/2 else "black", fontsize=14)

    # Feature importance (top 10)
    ax = axes[1, 1]
    items = sorted(feature_importance.items(), key=lambda x: x[1])[-10:]
    labels, values = zip(*items)
    bars = ax.barh(labels, values, color="#6366F1")
    ax.set(title="Top 10 Feature Importances", xlabel="Importance")
    ax.grid(axis="x", alpha=0.3)

    plt.tight_layout()
    path = os.path.join(out_dir, "evaluation_report.png")
    plt.savefig(path, dpi=150, bbox_inches="tight")
    print(f"✓ Plot saved: {path}")
    plt.close()


def evaluate():
    print("Loading artifacts...")
    model, scaler, feature_cols, X_test, y_test = load_artifacts()

    y_pred  = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    roc   = roc_data(y_test, y_proba)
    pr    = pr_data(y_test, y_proba)
    cm    = confusion_matrix(y_test, y_pred).tolist()
    thresh_analysis = threshold_analysis(y_test, y_proba)

    with open(os.path.join(ARTIFACTS, "feature_importance.json")) as f:
        feat_imp = json.load(f)

    report = {
        "roc_curve":          roc,
        "pr_curve":           pr,
        "confusion_matrix":   cm,
        "threshold_analysis": thresh_analysis,
        "classification_report": classification_report(
            y_test, y_pred,
            target_names=["Non-Diabetic", "Diabetic"],
            output_dict=True
        ),
        "feature_importance": feat_imp,
    }

    out_path = os.path.join(ARTIFACTS, "evaluation_report.json")
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)

    print(f"✓ Evaluation report saved: {out_path}")
    print(f"\n  ROC AUC : {roc['auc']}")
    print(f"  PR  AUC : {pr['auc']}")
    print(f"  Optimal threshold: {roc['optimal_threshold']}")

    plot_all(roc, pr, np.array(cm), feat_imp)


if __name__ == "__main__":
    evaluate()
