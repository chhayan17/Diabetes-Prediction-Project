from fastapi import APIRouter, HTTPException, Depends
from backend.models.schemas import PredictionInput, PredictionResponse
from backend.ml.predictor import predict as ml_predict
from backend.auth.jwt import verify_token

router = APIRouter(prefix="/api/predict", tags=["predict"])


@router.post("", response_model=PredictionResponse)
def predict(prediction_input: PredictionInput, token: str = Depends(lambda: None)):
    try:
        input_dict = prediction_input.model_dump()
        result = ml_predict(input_dict)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
