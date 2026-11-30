from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.database.models import User
from app.schemas.analytics import PredictionResponse
from app.services.prediction_service import PredictionService
from app.routers.deps import get_current_user

router = APIRouter(prefix="/api/predictions", tags=["ML Predictions"])

@router.get("/latest", response_model=PredictionResponse)
def get_latest_prediction(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves latest ML expense prediction or evaluates available data for forecasting."""
    return PredictionService.get_latest_prediction(db, current_user.id)

@router.post("/generate", response_model=PredictionResponse)
def generate_prediction(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Triggers ML training and evaluation on historical expense records and stores next month's forecast.
    Enforces minimum 3 months requirement and handles non-negativity.
    """
    return PredictionService.generate_prediction(db, current_user.id)
