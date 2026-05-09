from pydantic import BaseModel, Field
from typing import Optional, List


class UserRegister(BaseModel):
    email: str
    password: str


class UserLogin(BaseModel):
    email: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class PredictionInput(BaseModel):
    HighBP: int
    HighChol: int
    CholCheck: int
    BMI: float
    Smoker: int
    Stroke: int
    HeartDiseaseorAttack: int
    PhysActivity: int
    Fruits: int
    Veggies: int
    HvyAlcoholConsump: int
    AnyHealthcare: int
    NoDocbcCost: int
    GenHlth: int
    MentHlth: int
    PhysHlth: int
    DiffWalk: int
    Sex: int
    Age: int
    Education: int
    Income: int


class RiskFactor(BaseModel):
    feature: str
    importance: float
    value: float


class ModelMetrics(BaseModel):
    accuracy: float
    f1: float
    roc_auc: float
    precision: float
    recall: float


class PredictionResponse(BaseModel):
    prediction: int
    probability: float
    risk_score: int
    risk_label: str
    top_risk_factors: List[RiskFactor]
    model_metrics: ModelMetrics


class AnalyticsSummary(BaseModel):
    total_predictions: int = 0
    avg_risk_score: float = 0.0
    high_risk_count: int = 0
    model_accuracy: float = 0.0
