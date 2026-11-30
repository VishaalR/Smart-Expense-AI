from sqlalchemy.orm import Session
from sqlalchemy import select, func, or_, and_
from typing import Optional, List, Tuple
from datetime import date
from fastapi import HTTPException, status
from app.database.models import Transaction
from app.schemas.transaction import TransactionCreate, TransactionUpdate

class TransactionService:
    @staticmethod
    def create_transaction(db: Session, user_id: int, data: TransactionCreate) -> Transaction:
        transaction = Transaction(
            user_id=user_id,
            type=data.type,
            amount=data.amount,
            category=data.category,
            description=data.description,
            transaction_date=data.transaction_date,
            payment_method=data.payment_method,
            source=data.source
        )
        db.add(transaction)
        db.commit()
        db.refresh(transaction)
        return transaction

    @staticmethod
    def get_transactions(
        db: Session,
        user_id: int,
        type_filter: Optional[str] = None,
        category_filter: Optional[str] = None,
        search: Optional[str] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        page: int = 1,
        limit: int = 20
    ) -> Tuple[List[Transaction], int]:
        # User isolation filter strictly applied
        filters = [Transaction.user_id == user_id]

        if type_filter:
            filters.append(Transaction.type == type_filter.upper())
        if category_filter:
            filters.append(Transaction.category.ilike(f"%{category_filter}%"))
        if search:
            filters.append(or_(
                Transaction.description.ilike(f"%{search}%"),
                Transaction.category.ilike(f"%{search}%")
            ))
        if start_date:
            filters.append(Transaction.transaction_date >= start_date)
        if end_date:
            filters.append(Transaction.transaction_date <= end_date)

        query = db.query(Transaction).filter(and_(*filters))
        total = query.count()

        offset = (page - 1) * limit
        transactions = query.order_by(Transaction.transaction_date.desc(), Transaction.id.desc()).offset(offset).limit(limit).all()
        return transactions, total

    @staticmethod
    def get_transaction_by_id(db: Session, user_id: int, transaction_id: int) -> Transaction:
        # Enforce user isolation
        transaction = db.query(Transaction).filter(
            Transaction.id == transaction_id,
            Transaction.user_id == user_id
        ).first()

        if not transaction:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found or unauthorized"
            )
        return transaction

    @staticmethod
    def update_transaction(db: Session, user_id: int, transaction_id: int, data: TransactionUpdate) -> Transaction:
        transaction = TransactionService.get_transaction_by_id(db, user_id, transaction_id)
        
        update_dict = data.model_dump(exclude_unset=True)
        for key, value in update_dict.items():
            if value is not None:
                setattr(transaction, key, value)

        db.commit()
        db.refresh(transaction)
        return transaction

    @staticmethod
    def delete_transaction(db: Session, user_id: int, transaction_id: int) -> bool:
        transaction = TransactionService.get_transaction_by_id(db, user_id, transaction_id)
        db.delete(transaction)
        db.commit()
        return True
