from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from typing import Optional
from datetime import date
from app.database.database import get_db
from app.database.models import User
from app.schemas.transaction import (
    TransactionCreate, TransactionUpdate, TransactionResponse, TransactionListResponse
)
from app.services.transaction_service import TransactionService
from app.routers.deps import get_current_user

router = APIRouter(prefix="/api/transactions", tags=["Transactions"])

@router.post("", response_model=TransactionResponse, status_code=status.HTTP_201_CREATED)
def create_transaction(
    tx_in: TransactionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Creates a new income or expense transaction."""
    return TransactionService.create_transaction(db, current_user.id, tx_in)

@router.get("", response_model=TransactionListResponse)
def list_transactions(
    type: Optional[str] = Query(None, description="Filter by INCOME or EXPENSE"),
    category: Optional[str] = Query(None, description="Filter by category name"),
    search: Optional[str] = Query(None, description="Search description or category"),
    start_date: Optional[date] = Query(None, description="Filter start date"),
    end_date: Optional[date] = Query(None, description="Filter end date"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves paginated transactions filtered for the logged-in user."""
    transactions, total = TransactionService.get_transactions(
        db=db,
        user_id=current_user.id,
        type_filter=type,
        category_filter=category,
        search=search,
        start_date=start_date,
        end_date=end_date,
        page=page,
        limit=limit
    )
    
    return TransactionListResponse(
        total=total,
        page=page,
        limit=limit,
        transactions=[TransactionResponse.model_validate(t) for t in transactions]
    )

@router.get("/{transaction_id}", response_model=TransactionResponse)
def get_transaction(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieves a single transaction by ID ensuring user ownership."""
    tx = TransactionService.get_transaction_by_id(db, current_user.id, transaction_id)
    return tx

@router.put("/{transaction_id}", response_model=TransactionResponse)
def update_transaction(
    transaction_id: int,
    tx_in: TransactionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Updates an existing transaction ensuring user ownership."""
    return TransactionService.update_transaction(db, current_user.id, transaction_id, tx_in)

@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deletes a transaction ensuring user ownership."""
    TransactionService.delete_transaction(db, current_user.id, transaction_id)
    return None
