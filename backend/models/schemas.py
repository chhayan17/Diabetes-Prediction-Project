"""
Pydantic v2 schemas for request/response validation.
"""

from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, List, Any
from datetime import datetime


# ── Auth ──────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    email:     EmailStr
    full_name: str = Field(min_length=2, max_length=100)
    password:  str = Field(min_length=8)
    role:      str = Field(default="patient")

    @field_validator("role")
    @classmethod
    def valid_role(cls, v):
        if v not in ("patient", "doctor", "admin"):
            raise ValueError("role must be patient | doctor | admin")
        return v


class LoginRequest(BaseModel):
    email:    EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token:  str
    token_type:    str = "bearer"
    expires_in:    int          # seconds
    user:          "UserOut"


class UserOut(BaseModel):
    id:         int
    email:      str
    full_name:  str
    role:       str
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Prediction Input ──────────────────────────────────────────────────────────

class PredictionInput(BaseModel):
    # Binary (0 or 1)
    HighBP:               int = Field(ge=0, le=1)
    HighChol:             int = Field(ge=0, le=1)
    CholCheck:            int = Field(ge=0, le=1)
    Smoker:               int = Field(ge=0, le=1)
    Stroke:               int = Field(ge=0, le=1)
    HeartDiseaseorAttack: int = Field(ge=0, le=1)
    PhysActivity:         int = Field(ge=0, le=1)
    Fruits:               int = Field(ge=0, le=1)
    Veggies:              int = Field(ge=0, le=1)
    HvyAlcoholConsump:    int = Field(ge=0, le=1)
    AnyHealthcare:        int = Field(ge=0, le=1)
    NoDocbcCost:          int = Field(ge=0, le=1)
    DiffWalk:             int = Field(ge=0, le=1)
    Sex:                  int = Field(ge=0, le=1)
    # Numeric
    BMI:      float = Field(ge=10.0, le=98.0)
    MentHlth: int   = Field(ge=0, le=30)
    PhysHlth: int   = Field(ge=0, le=30)
    # Ordinal
    GenHlth:   int = Field(ge=1, le=5)
    Age:       int = Field(ge=1, le=13)
    Education: int = Field(ge=1, le=6)
    Income:    int = Field(ge=1, le=8)
    # Optional patient note
    notes: Optional[str] = None


class RiskFactor(BaseModel):
    feature:    str
    importance: float
    value:      Any


class ModelMetrics(BaseModel):
    accuracy:  float
    f1:        float
    roc_auc:   float
    precision: float
    recall:    float


class PredictionResponse(BaseModel):
    id:               int
    prediction:       int             # 0 | 1
    probability:      float
    risk_score:       int             # 0-100
    risk_label:       str             # Low / Moderate / High / Very High
    top_risk_factors: List[RiskFactor]
    model_metrics:    ModelMetrics
    created_at:       datetime


# ── History ───────────────────────────────────────────────────────────────────

class PredictionHistoryItem(BaseModel):
    id:          int
    prediction:  int
    probability: float
    risk_score:  int
    risk_label:  str
    created_at:  datetime

    model_config = {"from_attributes": True}


class PredictionDetail(PredictionHistoryItem):
    input_data:       dict
    top_risk_factors: Optional[List[RiskFactor]] = None
    notes:            Optional[str] = None

    model_config = {"from_attributes": True}


# ── Analytics ─────────────────────────────────────────────────────────────────

class AnalyticsSummary(BaseModel):
    total_predictions:   int
    diabetic_count:      int
    non_diabetic_count:  int
    avg_risk_score:      float
    high_risk_count:     int          # risk_score >= 75
    risk_distribution:   dict         # {Low: N, Moderate: N, High: N, Very High: N}
    predictions_by_day:  List[dict]   # [{date, count}]
    avg_probability:     float
    model_info:          dict


# ── Model Info ────────────────────────────────────────────────────────────────

class FeatureImportanceItem(BaseModel):
    feature:    str
    importance: float


class ModelInfoResponse(BaseModel):
    accuracy:           float
    f1:                 float
    roc_auc:            float
    precision:          float
    recall:             float
    n_train:            int
    n_test:             int
    n_features:         int
    cv_auc_mean:        float
    cv_auc_std:         float
    top_features:       dict
    feature_importance: dict
