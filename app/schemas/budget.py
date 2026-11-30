from pydantic import BaseModel, field_validator
from typing import Optional
from datetime import datetime

class BudgetBase(BaseModel):
    category: Optional[str] = None
    amount: float
    month: int
    year: int

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Budget amount must be greater than 0")
        return v

    @field_validator("month")
    @classmethod
    def validate_month(cls, v: int) -> int:
        if not (1 <= v <= 12):
            raise ValueError("Month must be between 1 and 12")
        return v

    @field_validator("year")
    @classmethod
    def validate_year(cls, v: int) -> int:
        if v < 2000 or v > 2100:
            raise ValueError("Invalid year")
        return v

class BudgetCreate(BudgetBase):
    pass

class BudgetUpdate(BaseModel):
    category: Optional[str] = None
    amount: Optional[float] = None
    month: Optional[int] = None
    year: Optional[int] = None

class BudgetResponse(BudgetBase):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class BudgetStatusItem(BaseModel):
    id: Optional[int] = None
    category: Optional[str] = None  # None for overall monthly budget
    budget_amount: float
    actual_spent: float
    remaining_amount: float
    percentage_used: float
    is_exceeded: bool
    status_message: str
