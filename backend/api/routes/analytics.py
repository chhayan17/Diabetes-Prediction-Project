"""
/api/analytics  — dashboard stats, model info, trend data
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, cast, Date

from db.database import get_db, User, Prediction
from models.schemas import AnalyticsSummary, ModelInfoResponse
from api.dependencies import get_current_user
from ml.predictor import get_model_info

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("/summary", response_model=AnalyticsSummary)
async def get_summary(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    base = select(Prediction).where(Prediction.user_id == user.id)

    # Totals
    total_res    = await db.execute(select(func.count()).select_from(base.subquery()))
    total        = total_res.scalar() or 0

    diabetic_res = await db.execute(
        select(func.count()).select_from(
            select(Prediction).where(Prediction.user_id == user.id, Prediction.prediction == 1).subquery()
        )
    )
    diabetic_count = diabetic_res.scalar() or 0

    # Avg risk score
    avg_res = await db.execute(
        select(func.avg(Prediction.risk_score)).where(Prediction.user_id == user.id)
    )
    avg_risk = round(float(avg_res.scalar() or 0), 1)

    # Avg probability
    avg_prob_res = await db.execute(
        select(func.avg(Prediction.probability)).where(Prediction.user_id == user.id)
    )
    avg_prob = round(float(avg_prob_res.scalar() or 0), 4)

    # High risk count (score >= 75)
    hr_res = await db.execute(
        select(func.count()).select_from(
            select(Prediction).where(
                Prediction.user_id == user.id,
                Prediction.risk_score >= 75
            ).subquery()
        )
    )
    high_risk_count = hr_res.scalar() or 0

    # Risk distribution
    dist_res = await db.execute(
        select(Prediction.risk_label, func.count(Prediction.id))
        .where(Prediction.user_id == user.id)
        .group_by(Prediction.risk_label)
    )
    risk_dist = {label: count for label, count in dist_res.all()}
    for lbl in ("Low", "Moderate", "High", "Very High"):
        risk_dist.setdefault(lbl, 0)

    # Predictions by day (last 30 days)
    daily_res = await db.execute(
        select(
            cast(Prediction.created_at, Date).label("date"),
            func.count(Prediction.id).label("count")
        )
        .where(Prediction.user_id == user.id)
        .group_by("date")
        .order_by("date")
        .limit(30)
    )
    predictions_by_day = [
        {"date": str(row.date), "count": row.count}
        for row in daily_res.all()
    ]

    model_info = get_model_info()

    return AnalyticsSummary(
        total_predictions=total,
        diabetic_count=diabetic_count,
        non_diabetic_count=total - diabetic_count,
        avg_risk_score=avg_risk,
        high_risk_count=high_risk_count,
        risk_distribution=risk_dist,
        predictions_by_day=predictions_by_day,
        avg_probability=avg_prob,
        model_info={
            "accuracy": model_info["metrics"].get("accuracy"),
            "roc_auc":  model_info["metrics"].get("roc_auc"),
            "f1":       model_info["metrics"].get("f1"),
        },
    )


@router.get("/model", response_model=ModelInfoResponse)
async def get_model_metrics(_: User = Depends(get_current_user)):
    info = get_model_info()
    return ModelInfoResponse(**info["metrics"], feature_importance=info["feature_importance"])


@router.get("/risk-trend")
async def risk_trend(
    days: int = 30,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Returns daily avg risk score for sparkline charts."""
    res = await db.execute(
        select(
            cast(Prediction.created_at, Date).label("date"),
            func.avg(Prediction.risk_score).label("avg_risk"),
            func.count(Prediction.id).label("count"),
        )
        .where(Prediction.user_id == user.id)
        .group_by("date")
        .order_by("date")
        .limit(days)
    )
    return [
        {"date": str(r.date), "avg_risk": round(float(r.avg_risk), 1), "count": r.count}
        for r in res.all()
    ]
