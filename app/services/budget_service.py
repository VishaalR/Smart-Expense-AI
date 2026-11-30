from sqlalchemy.orm import Session
from sqlalchemy import extract, func, and_
from typing import List, Optional
from datetime import date
from fastapi import HTTPException, status
from app.database.models import Budget, Transaction
from app.schemas.budget import BudgetCreate, BudgetUpdate, BudgetStatusItem

class BudgetService:
    @staticmethod
    def set_budget(db: Session, user_id: int, data: BudgetCreate) -> Budget:
        cat_value = data.category.strip() if data.category and data.category.strip() else None
        
        # Check if budget already exists for this user, category, month, year
        existing = db.query(Budget).filter(
            Budget.user_id == user_id,
            Budget.category == cat_value,
            Budget.month == data.month,
            Budget.year == data.year
        ).first()

        if existing:
            existing.amount = data.amount
            db.commit()
            db.refresh(existing)
            return existing

        budget = Budget(
            user_id=user_id,
            category=cat_value,
            amount=data.amount,
            month=data.month,
            year=data.year
        )
        db.add(budget)
        db.commit()
        db.refresh(budget)
        return budget

    @staticmethod
    def get_budgets(db: Session, user_id: int, month: int, year: int) -> List[Budget]:
        return db.query(Budget).filter(
            Budget.user_id == user_id,
            Budget.month == month,
            Budget.year == year
        ).all()

    @staticmethod
    def get_budget_statuses(db: Session, user_id: int, month: int, year: int) -> List[BudgetStatusItem]:
        budgets = BudgetService.get_budgets(db, user_id, month, year)
        
        # Fetch all expense transactions for the given user, month, and year
        expense_txs = db.query(Transaction).filter(
            Transaction.user_id == user_id,
            Transaction.type == "EXPENSE",
            extract("month", Transaction.transaction_date) == month,
            extract("year", Transaction.transaction_date) == year
        ).all()

        category_spent = {}
        total_spent = 0.0

        for tx in expense_txs:
            cat = tx.category.lower().strip() if tx.category else "other"
            amt = float(tx.amount)
            category_spent[cat] = category_spent.get(cat, 0.0) + amt
            total_spent += amt

        status_items = []
        for b in budgets:
            if not b.category or b.category.strip() == "":
                # Overall monthly budget
                spent = total_spent
                cat_label = "Overall Monthly"
            else:
                cat_key = b.category.lower().strip()
                spent = category_spent.get(cat_key, 0.0)
                cat_label = b.category

            b_amt = float(b.amount)
            rem = b_amt - spent
            pct = round((spent / b_amt * 100) if b_amt > 0 else 0.0, 1)
            is_exceeded = spent > b_amt

            if is_exceeded:
                msg = f"Budget exceeded by ₹{spent - b_amt:,.2f}"
            elif rem == 0:
                msg = "Budget 100% utilized"
            else:
                msg = f"₹{rem:,.2f} remaining ({100 - pct:.1f}% left)"

            status_items.append(BudgetStatusItem(
                id=b.id,
                category=cat_label,
                budget_amount=round(b_amt, 2),
                actual_spent=round(spent, 2),
                remaining_amount=round(rem, 2),
                percentage_used=pct,
                is_exceeded=is_exceeded,
                status_message=msg
            ))

        return status_items

    @staticmethod
    def delete_budget(db: Session, user_id: int, budget_id: int) -> bool:
        budget = db.query(Budget).filter(
            Budget.id == budget_id,
            Budget.user_id == user_id
        ).first()

        if not budget:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Budget not found or unauthorized"
            )

        db.delete(budget)
        db.commit()
        return True
