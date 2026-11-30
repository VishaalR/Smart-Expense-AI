from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class AnalyticsSummaryResponse(BaseModel):
    total_income: float
    total_expense: float
    net_balance: float
    current_month_income: float
    current_month_expense: float
    savings: float
    savings_rate: float  # Percentage 0-100

class CategoryBreakdownItem(BaseModel):
    category: str
    amount: float
    percentage: float

class MonthlyTrendItem(BaseModel):
    month: str  # YYYY-MM
    income: float
    expense: float
    savings: float

class SpendingInsight(BaseModel):
    type: str  # "info", "warning", "positive"
    title: str
    description: str

class AnomalyItem(BaseModel):
    transaction_id: int
    date: str
    category: str
    amount: float
    description: Optional[str] = None
    historical_avg: float
    message: str

class PredictionResponse(BaseModel):
    status: str  # "success" or "insufficient_data"
    message: str
    prediction_month: Optional[str] = None
    predicted_expense: Optional[float] = None
    model_name: Optional[str] = None
    mae: Optional[float] = None
    rmse: Optional[float] = None
    r2: Optional[float] = None
    training_months: Optional[int] = None
    reliability: Optional[str] = None  # Insufficient, Limited, Good, High
    confidence_status: Optional[str] = None
    current_month_actual: Optional[float] = None
    historical_average: Optional[float] = None
    monthly_budget: Optional[float] = None
    expected_remaining_budget: Optional[float] = None
    forecast_status: Optional[str] = None  # "Within Budget", "Likely to exceed budget", "No Budget Set"
    feature_importances: Optional[Dict[str, float]] = None
