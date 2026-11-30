from pydantic import BaseModel, field_validator
from typing import Optional, List
from datetime import date, datetime

VALID_TYPES = {"INCOME", "EXPENSE"}
VALID_PAYMENT_METHODS = {"CASH", "UPI", "CARD", "BANK_TRANSFER", "OTHER"}
VALID_SOURCES = {"MANUAL", "CSV", "BANK_IMPORT", "UPI_IMPORT"}

class TransactionBase(BaseModel):
    type: str
    amount: float
    category: str
    description: Optional[str] = None
    transaction_date: date
    payment_method: str = "OTHER"
    source: str = "MANUAL"

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        upper_v = v.upper()
        if upper_v not in VALID_TYPES:
            raise ValueError(f"Type must be one of {list(VALID_TYPES)}")
        return upper_v

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Amount must be greater than 0")
        return v

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        v_stripped = v.strip()
        if not v_stripped:
            raise ValueError("Category cannot be empty")
        return v_stripped

    @field_validator("payment_method")
    @classmethod
    def validate_payment_method(cls, v: str) -> str:
        upper_v = v.upper()
        if upper_v not in VALID_PAYMENT_METHODS:
            return "OTHER"
        return upper_v

    @field_validator("source")
    @classmethod
    def validate_source(cls, v: str) -> str:
        upper_v = v.upper()
        if upper_v not in VALID_SOURCES:
            return "MANUAL"
        return upper_v

class TransactionCreate(TransactionBase):
    pass

class TransactionUpdate(BaseModel):
    type: Optional[str] = None
    amount: Optional[float] = None
    category: Optional[str] = None
    description: Optional[str] = None
    transaction_date: Optional[date] = None
    payment_method: Optional[str] = None
    source: Optional[str] = None

    @field_validator("type")
    @classmethod
    def validate_type(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        upper_v = v.upper()
        if upper_v not in VALID_TYPES:
            raise ValueError(f"Type must be one of {list(VALID_TYPES)}")
        return upper_v

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: Optional[float]) -> Optional[float]:
        if v is not None and v <= 0:
            raise ValueError("Amount must be greater than 0")
        return v

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v_stripped = v.strip()
        if not v_stripped:
            raise ValueError("Category cannot be empty")
        return v_stripped

class TransactionResponse(TransactionBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class TransactionListResponse(BaseModel):
    total: int
    page: int
    limit: int
    transactions: List[TransactionResponse]
