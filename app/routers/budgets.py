from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import date
from app.database.database import get_db
from app.database.models import User
from app.schemas.budget import BudgetCreate, BudgetResponse, BudgetStatusItem
from app.services.budget_service import BudgetService
from app.routers.deps import get_current_user

router = APIRouter(prefix="/api/budgets", tags=["Budgets"])

@router.post("", response_model=BudgetResponse, status_code=status.HTTP_201_CREATED)
def set_budget(
    budget_in: BudgetCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Sets or updates a monthly overall or category budget for the user."""
    return BudgetService.set_budget(db, current_user.id, budget_in)

@router.get("", response_model=List[BudgetResponse])
def get_budgets(
    month: Optional[int] = Query(None, description="Month (1-12)"),
    year: Optional[int] = Query(None, description="Year"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Lists user budgets for specified month and year."""
    today = date.today()
    m = month or today.month
    y = year or today.year
    budgets = BudgetService.get_budgets(db, current_user.id, m, y)
    return [BudgetResponse.model_validate(b) for b in budgets]

@router.get("/status", response_model=List[BudgetStatusItem])
def get_budget_statuses(
    month: Optional[int] = Query(None, description="Month (1-12)"),
    year: Optional[int] = Query(None, description="Year"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Returns budget usage, remaining amounts, and alert statuses for user budgets."""
    today = date.today()
    m = month or today.month
    y = year or today.year
    return BudgetService.get_budget_statuses(db, current_user.id, m, y)

@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(
    budget_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deletes a budget entry."""
    BudgetService.delete_budget(db, current_user.id, budget_id)
    return None
