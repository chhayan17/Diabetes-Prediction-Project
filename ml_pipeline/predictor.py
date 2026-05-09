"""
backend/ml/predictor.py
Loads trained artifacts once at startup; exposes predict() for FastAPI routes.
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from typing import Optional

# Paths (relative to backend/ root; adjust if needed)
_ARTIFACTS = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "artifacts")
)

# Lazy-loaded singletons
_model        = None
_scaler       = None
_feature_cols = None
_metrics      = None
_feat_imp     = None


def _load():
    global _model, _scaler, _feature_cols, _metrics, _feat_imp
    if _model is not None:
        return
    _model        = joblib.load(os.path.join(_ARTIFACTS, "model.pkl"))
    _scaler       = joblib.load(os.path.join(_ARTIFACTS, "scaler.pkl"))
    _feature_cols = joblib.load(os.path.join(_ARTIFACTS, "feature_cols.pkl"))
    with open(os.path.join(_ARTIFACTS, "metrics.json"))   as f: _metrics  = json.load(f)
    with open(os.path.join(_ARTIFACTS, "feature_importance.json")) as f: _feat_imp = json.load(f)


# Columns that need scaling
_SCALE_COLS = ["BMI", "MentHlth", "PhysHlth", "GenHlth", "Age", "Education", "Income",
               "CardioRisk", "LifestyleScore"]


def _engineer(raw: dict) -> dict:
    d = raw.copy()
    d["CardioRisk"]     = d["HighBP"] + d["HighChol"] + d["HeartDiseaseorAttack"] + d["Stroke"]
    d["LifestyleScore"] = (d["PhysActivity"] + d["Fruits"] + d["Veggies"]
                           - d["HvyAlcoholConsump"] - d["Smoker"])
    bmi = d["BMI"]
    d["BMI_Category"]   = 0 if bmi < 18.5 else 1 if bmi < 25 else 2 if bmi < 30 else 3
    return d


def predict(raw: dict) -> dict:
    """
    raw: flat dict with all 21 input features (matching FEATURE_META keys in preprocess.py)
    Returns:
        prediction       : 0 | 1
        probability      : float  (probability of class 1 / Diabetic)
        risk_label       : "Low" | "Moderate" | "High" | "Very High"
        risk_score       : int 0-100
        top_risk_factors : list[{feature, importance, value}]
        model_metrics    : {accuracy, f1, roc_auc, ...}
    """
    _load()

    engineered = _engineer(raw)
    df = pd.DataFrame([engineered])[_feature_cols]
    df_scaled = df.copy()
    df_scaled[_SCALE_COLS] = _scaler.transform(df_scaled[_SCALE_COLS])

    prediction  = int(_model.predict(df_scaled.values)[0])
    probability = float(_model.predict_proba(df_scaled.values)[0][1])
    risk_score  = round(probability * 100)

    # Risk bucket
    if probability < 0.25:
        risk_label = "Low"
    elif probability < 0.50:
        risk_label = "Moderate"
    elif probability < 0.75:
        risk_label = "High"
    else:
        risk_label = "Very High"

    # Top contributing features for this patient
    importances = _feat_imp
    top_risk_factors = sorted(
        [
            {
                "feature":    feat,
                "importance": round(imp, 4),
                "value":      engineered.get(feat, "N/A"),
            }
            for feat, imp in importances.items()
            if feat in engineered
        ],
        key=lambda x: x["importance"],
        reverse=True
    )[:5]

    return {
        "prediction":       prediction,
        "probability":      round(probability, 4),
        "risk_score":       risk_score,
        "risk_label":       risk_label,
        "top_risk_factors": top_risk_factors,
        "model_metrics": {
            "accuracy":  _metrics.get("accuracy"),
            "f1":        _metrics.get("f1"),
            "roc_auc":   _metrics.get("roc_auc"),
            "precision": _metrics.get("precision"),
            "recall":    _metrics.get("recall"),
        },
    }


def get_model_info() -> dict:
    _load()
    return {
        "metrics":            _metrics,
        "feature_importance": _feat_imp,
        "feature_cols":       _feature_cols,
    }
