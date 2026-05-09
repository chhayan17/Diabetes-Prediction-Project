from fastapi import APIRouter
from backend.models.schemas import AnalyticsSummary
from backend.ml.predictor import get_model_info

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/summary", response_model=AnalyticsSummary)
def get_summary():
    try:
        model_info = get_model_info()
        metrics = model_info.get("metrics", {})

        return AnalyticsSummary(
            total_predictions=0,
            avg_risk_score=0.0,
            high_risk_count=0,
            model_accuracy=metrics.get("accuracy", 0.0)
        )
    except Exception as e:
        return AnalyticsSummary(model_accuracy=0.0)
