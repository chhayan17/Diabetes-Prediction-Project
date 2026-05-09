"""
Training script — Random Forest with GridSearchCV.
Run: python train.py --data data/diabetes_binary_health_indicators_BRFSS2015.csv
"""

import argparse
import os
import json
import joblib
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import GridSearchCV, cross_val_score
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, confusion_matrix, classification_report
)
import warnings
warnings.filterwarnings("ignore")

from preprocess import build_pipeline


# ── Hyperparameter grid (kept tight for reasonable training time) ──────────────
RF_PARAM_GRID = {
    "n_estimators":      [100, 200],
    "max_depth":         [10, 20, None],
    "min_samples_split": [2, 5],
    "min_samples_leaf":  [1, 2],
    "class_weight":      ["balanced"],
}


def train(data_path: str, artifacts_dir: str = "artifacts", tune: bool = False):
    print("=" * 60)
    print("DIABETES PREDICTION MODEL TRAINING")
    print("=" * 60)

    # ── 1. Preprocessing ──────────────────────────────────────────
    X_train, X_test, y_train, y_test, scaler, feature_cols = build_pipeline(
        data_path, artifacts_dir
    )

    # ── 2. Model selection ────────────────────────────────────────
    if tune:
        print("\n[GridSearchCV] Tuning Random Forest...")
        base = RandomForestClassifier(random_state=42, n_jobs=-1)
        gs = GridSearchCV(
            base, RF_PARAM_GRID,
            cv=5, scoring="roc_auc",
            n_jobs=-1, verbose=1
        )
        gs.fit(X_train, y_train)
        model = gs.best_estimator_
        print(f"Best params: {gs.best_params_}")
        print(f"Best CV AUC: {gs.best_score_:.4f}")
    else:
        # Production-ready defaults (pre-tuned)
        model = RandomForestClassifier(
            n_estimators=200,
            max_depth=20,
            min_samples_split=5,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1
        )
        print("\n[Training] Random Forest (200 trees, depth=20)...")
        model.fit(X_train, y_train)

    # ── 3. Evaluation ─────────────────────────────────────────────
    y_pred      = model.predict(X_test)
    y_proba     = model.predict_proba(X_test)[:, 1]

    metrics = {
        "accuracy":  round(accuracy_score(y_test, y_pred), 4),
        "precision": round(precision_score(y_test, y_pred), 4),
        "recall":    round(recall_score(y_test, y_pred), 4),
        "f1":        round(f1_score(y_test, y_pred), 4),
        "roc_auc":   round(roc_auc_score(y_test, y_proba), 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "n_train":   int(len(y_train)),
        "n_test":    int(len(y_test)),
        "n_features": int(X_train.shape[1]),
    }

    print("\n── Evaluation Results ──────────────────────────────────")
    for k, v in metrics.items():
        if k != "confusion_matrix":
            print(f"  {k:<20} {v}")
    print(f"\n  Confusion Matrix:\n  {np.array(metrics['confusion_matrix'])}")
    print("\n" + classification_report(y_test, y_pred, target_names=["Non-Diabetic", "Diabetic"]))

    # ── 4. Feature Importance ─────────────────────────────────────
    importances = dict(zip(feature_cols, model.feature_importances_.tolist()))
    top10 = dict(sorted(importances.items(), key=lambda x: x[1], reverse=True)[:10])
    metrics["top_features"] = top10
    print("\n── Top 10 Features ─────────────────────────────────────")
    for feat, imp in top10.items():
        bar = "█" * int(imp * 200)
        print(f"  {feat:<28} {imp:.4f}  {bar}")

    # ── 5. Cross-validation ───────────────────────────────────────
    cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring="roc_auc", n_jobs=-1)
    metrics["cv_auc_mean"] = round(cv_scores.mean(), 4)
    metrics["cv_auc_std"]  = round(cv_scores.std(), 4)
    print(f"\n  5-fold CV AUC: {cv_scores.mean():.4f} ± {cv_scores.std():.4f}")

    # ── 6. Save artifacts ─────────────────────────────────────────
    joblib.dump(model, os.path.join(artifacts_dir, "model.pkl"))
    with open(os.path.join(artifacts_dir, "metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)
    with open(os.path.join(artifacts_dir, "feature_importance.json"), "w") as f:
        json.dump(importances, f, indent=2)

    print(f"\n✓ model.pkl saved to {artifacts_dir}/")
    print(f"✓ metrics.json saved to {artifacts_dir}/")
    print("=" * 60)

    return model, metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Diabetes Prediction Model")
    parser.add_argument("--data",     required=True, help="Path to CSV dataset")
    parser.add_argument("--artifacts",default="artifacts", help="Output directory")
    parser.add_argument("--tune",     action="store_true", help="Run GridSearchCV tuning")
    args = parser.parse_args()

    train(args.data, args.artifacts, args.tune)
