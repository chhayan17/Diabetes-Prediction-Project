"""
Preprocessing pipeline for CDC Diabetes Health Indicators dataset.
Dataset: diabetes_binary_health_indicators_BRFSS2015.csv
Source: https://www.kaggle.com/datasets/alexteboul/diabetes-health-indicators-dataset
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from imblearn.over_sampling import SMOTE
import joblib
import os

# Feature metadata for the frontend form + docs
FEATURE_META = {
    "HighBP":           {"label": "High Blood Pressure",     "type": "binary",  "min": 0, "max": 1},
    "HighChol":         {"label": "High Cholesterol",        "type": "binary",  "min": 0, "max": 1},
    "CholCheck":        {"label": "Cholesterol Check (5yr)", "type": "binary",  "min": 0, "max": 1},
    "BMI":              {"label": "BMI",                     "type": "numeric", "min": 10, "max": 98},
    "Smoker":           {"label": "Smoker",                  "type": "binary",  "min": 0, "max": 1},
    "Stroke":           {"label": "History of Stroke",       "type": "binary",  "min": 0, "max": 1},
    "HeartDiseaseorAttack": {"label": "Heart Disease/Attack","type": "binary",  "min": 0, "max": 1},
    "PhysActivity":     {"label": "Physical Activity",       "type": "binary",  "min": 0, "max": 1},
    "Fruits":           {"label": "Fruits (daily)",          "type": "binary",  "min": 0, "max": 1},
    "Veggies":          {"label": "Vegetables (daily)",      "type": "binary",  "min": 0, "max": 1},
    "HvyAlcoholConsump":{"label": "Heavy Alcohol Use",       "type": "binary",  "min": 0, "max": 1},
    "AnyHealthcare":    {"label": "Has Healthcare",          "type": "binary",  "min": 0, "max": 1},
    "NoDocbcCost":      {"label": "No Doc Due to Cost",      "type": "binary",  "min": 0, "max": 1},
    "GenHlth":          {"label": "General Health (1-5)",    "type": "ordinal", "min": 1, "max": 5},
    "MentHlth":         {"label": "Mental Health Days/month","type": "numeric", "min": 0, "max": 30},
    "PhysHlth":         {"label": "Physical Health Days/mo", "type": "numeric", "min": 0, "max": 30},
    "DiffWalk":         {"label": "Difficulty Walking",      "type": "binary",  "min": 0, "max": 1},
    "Sex":              {"label": "Sex (0=F, 1=M)",          "type": "binary",  "min": 0, "max": 1},
    "Age":              {"label": "Age Group (1-13)",        "type": "ordinal", "min": 1, "max": 13},
    "Education":        {"label": "Education Level (1-6)",  "type": "ordinal", "min": 1, "max": 6},
    "Income":           {"label": "Income Level (1-8)",     "type": "ordinal", "min": 1, "max": 8},
}

FEATURE_COLS = list(FEATURE_META.keys())
TARGET_COL = "Diabetes_binary"

# Features to scale (numeric + ordinal, skip pure binaries)
SCALE_COLS = ["BMI", "MentHlth", "PhysHlth", "GenHlth", "Age", "Education", "Income"]


def load_data(csv_path: str) -> pd.DataFrame:
    """Load and do basic sanity checks."""
    df = pd.read_csv(csv_path)
    assert TARGET_COL in df.columns, f"Target column '{TARGET_COL}' not found"
    missing = [c for c in FEATURE_COLS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")
    print(f"Loaded {len(df):,} rows | Class balance: {df[TARGET_COL].value_counts().to_dict()}")
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Handle missing values and clamp outliers."""
    df = df.copy()
    # Fill numeric nulls with median
    for col in SCALE_COLS:
        if df[col].isnull().any():
            df[col].fillna(df[col].median(), inplace=True)
    # Fill binary nulls with mode
    binary_cols = [c for c in FEATURE_COLS if c not in SCALE_COLS]
    for col in binary_cols:
        if df[col].isnull().any():
            df[col].fillna(df[col].mode()[0], inplace=True)
    # Clamp BMI outliers (medical range)
    df["BMI"] = df["BMI"].clip(10, 98)
    return df


def feature_engineer(df: pd.DataFrame) -> pd.DataFrame:
    """Add composite risk features."""
    df = df.copy()
    # Composite cardiovascular risk index
    df["CardioRisk"] = df["HighBP"] + df["HighChol"] + df["HeartDiseaseorAttack"] + df["Stroke"]
    # Lifestyle score (healthy = high)
    df["LifestyleScore"] = df["PhysActivity"] + df["Fruits"] + df["Veggies"] - df["HvyAlcoholConsump"] - df["Smoker"]
    # BMI category (WHO)
    df["BMI_Category"] = pd.cut(df["BMI"],
        bins=[0, 18.5, 25, 30, 100],
        labels=[0, 1, 2, 3]).astype(int)
    return df


def build_pipeline(csv_path: str, artifacts_dir: str = "artifacts", test_size: float = 0.2):
    """Full preprocessing → split → SMOTE → scale → save artifacts."""
    os.makedirs(artifacts_dir, exist_ok=True)

    df = load_data(csv_path)
    df = clean(df)
    df = feature_engineer(df)

    # Extended feature list after engineering
    all_features = FEATURE_COLS + ["CardioRisk", "LifestyleScore", "BMI_Category"]

    X = df[all_features]
    y = (df[TARGET_COL] > 0).astype(int)

    # Stratified split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=42, stratify=y
    )

    # SMOTE to handle class imbalance (only on train)
    print(f"Before SMOTE → {y_train.value_counts().to_dict()}")
    smote = SMOTE(random_state=42, k_neighbors=5)
    X_train_res, y_train_res = smote.fit_resample(X_train, y_train)
    print(f"After  SMOTE → {pd.Series(y_train_res).value_counts().to_dict()}")

    # Scale only numeric/ordinal columns
    scale_extended = SCALE_COLS + ["CardioRisk", "LifestyleScore"]
    scaler = StandardScaler()
    X_train_res[scale_extended] = scaler.fit_transform(X_train_res[scale_extended])
    X_test[scale_extended]      = scaler.transform(X_test[scale_extended])

    # Persist
    joblib.dump(scaler,      os.path.join(artifacts_dir, "scaler.pkl"))
    joblib.dump(all_features, os.path.join(artifacts_dir, "feature_cols.pkl"))
    X_train_res.to_parquet(os.path.join(artifacts_dir, "X_train.parquet"), index=False)
    X_test.to_parquet(      os.path.join(artifacts_dir, "X_test.parquet"),  index=False)

    pd.Series(y_train_res, name="target").to_frame().reset_index(drop=True).to_parquet(
        os.path.join(artifacts_dir, "y_train.parquet"),
        index=False
    )
    y_test.reset_index(drop=True).to_frame(name="target").to_parquet(
        os.path.join(artifacts_dir, "y_test.parquet"),
        index=False
    )

    print(f"Artifacts saved to: {artifacts_dir}/")
    return X_train_res, X_test, y_train_res, y_test, scaler, all_features


def preprocess_input(raw: dict, scaler: StandardScaler, feature_cols: list) -> np.ndarray:
    """Transform a single patient dict into model-ready array (used by FastAPI)."""
    df = pd.DataFrame([raw])
    # Engineer same features
    df["CardioRisk"]    = df["HighBP"] + df["HighChol"] + df["HeartDiseaseorAttack"] + df["Stroke"]
    df["LifestyleScore"]= df["PhysActivity"] + df["Fruits"] + df["Veggies"] - df["HvyAlcoholConsump"] - df["Smoker"]
    df["BMI_Category"]  = int(pd.cut([df["BMI"].iloc[0]], bins=[0,18.5,25,30,100], labels=[0,1,2,3])[0])

    df = df[feature_cols]
    scale_extended = SCALE_COLS + ["CardioRisk", "LifestyleScore"]
    df[scale_extended] = scaler.transform(df[scale_extended])
    return df.values
