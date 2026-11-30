from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.database.database import get_db
from app.database.models import User, Transaction
from app.schemas.analytics import (
    AnalyticsSummaryResponse, CategoryBreakdownItem, MonthlyTrendItem, SpendingInsight, AnomalyItem
)
from app.services.analytics_service import AnalyticsService
from app.ml.anomaly_detector import AnomalyDetector
from app.routers.deps import get_current_user

router = APIRouter(prefix="/api/analytics", tags=["Analytics & Insights"])

@router.get("/summary", response_model=AnalyticsSummaryResponse)
def get_analytics_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Calculates overall total income, total expense, net balance, current month figures and savings rate."""
    return AnalyticsService.get_summary(db, current_user.id)

@router.get("/category-breakdown", response_model=List[CategoryBreakdownItem])
def get_category_breakdown(
    month: Optional[int] = Query(None, description="Month filter (1-12)"),
    year: Optional[int] = Query(None, description="Year filter"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Returns total spending breakdown categorized by expense category."""
    return AnalyticsService.get_category_breakdown(db, current_user.id, month, year)

@router.get("/monthly-trend", response_model=List[MonthlyTrendItem])
def get_monthly_trend(
    months: int = Query(12, ge=1, le=36, description="Number of past months to include"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Returns monthly income, expense, and savings trends over time."""
    return AnalyticsService.get_monthly_trend(db, current_user.id, num_months=months)

@router.get("/insights", response_model=List[SpendingInsight])
def get_spending_insights(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generates rule-based financial insights derived strictly from user transaction history."""
    return AnalyticsService.generate_insights(db, current_user.id)

@router.get("/anomalies", response_model=List[AnomalyItem])
def detect_spending_anomalies(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Detects statistical outliers and unusual transaction spending using IsolationForest and robust Z-Scores."""
    txs = db.query(Transaction).filter(Transaction.user_id == current_user.id).all()
    detector = AnomalyDetector(user_id=current_user.id)
    return detector.detect_anomalies(txs)
