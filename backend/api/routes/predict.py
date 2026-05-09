"""
/api/predict  — run prediction, fetch history, fetch detail
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from db.database import get_db, User, Prediction
from models.schemas import (
    PredictionInput, PredictionResponse,
    PredictionHistoryItem, PredictionDetail,
    RiskFactor, ModelMetrics,
)
from api.dependencies import get_current_user
from ml.predictor import predict as ml_predict

router = APIRouter(prefix="/api/predict", tags=["Prediction"])


@router.post("", response_model=PredictionResponse, status_code=201)
async def run_prediction(
    body: PredictionInput,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    # Build raw input dict (exclude notes)
    raw = body.model_dump(exclude={"notes"})

    try:
        result = ml_predict(raw)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Model error: {str(e)}")

    # Persist to DB
    record = Prediction(
        user_id=user.id,
        input_data=raw,
        prediction=result["prediction"],
        probability=result["probability"],
        risk_score=result["risk_score"],
        risk_label=result["risk_label"],
        top_risk_factors=result["top_risk_factors"],
        notes=body.notes,
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)

    return PredictionResponse(
        id=record.id,
        prediction=result["prediction"],
        probability=result["probability"],
        risk_score=result["risk_score"],
        risk_label=result["risk_label"],
        top_risk_factors=[RiskFactor(**f) for f in result["top_risk_factors"]],
        model_metrics=ModelMetrics(**result["model_metrics"]),
        created_at=record.created_at,
    )


@router.get("/history", response_model=list[PredictionHistoryItem])
async def get_history(
    limit: int = 20,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Prediction)
        .where(Prediction.user_id == user.id)
        .order_by(desc(Prediction.created_at))
        .limit(limit)
        .offset(offset)
    )
    rows = result.scalars().all()
    return [PredictionHistoryItem.model_validate(r) for r in rows]


@router.get("/history/{prediction_id}", response_model=PredictionDetail)
async def get_prediction_detail(
    prediction_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Prediction).where(
            Prediction.id == prediction_id,
            Prediction.user_id == user.id,
        )
    )
    row = result.scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Prediction not found")
    return PredictionDetail.model_validate(row)
