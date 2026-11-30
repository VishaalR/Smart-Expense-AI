from sqlalchemy.orm import Session
from sqlalchemy import func, extract, and_
from typing import List, Dict, Any
from datetime import date, datetime
from collections import defaultdict
import pandas as pd
from app.database.models import Transaction, Budget
from app.schemas.analytics import (
    AnalyticsSummaryResponse, CategoryBreakdownItem, MonthlyTrendItem, SpendingInsight
)

class AnalyticsService:
    @staticmethod
    def get_summary(db: Session, user_id: int) -> AnalyticsSummaryResponse:
        # All time transactions query for user
        txs = db.query(Transaction).filter(Transaction.user_id == user_id).all()

        today = date.today()
        current_m = today.month
        current_y = today.year

        total_inc = 0.0
        total_exp = 0.0
        curr_m_inc = 0.0
        curr_m_exp = 0.0

        for t in txs:
            amt = float(t.amount)
            is_curr_m = (t.transaction_date.month == current_m and t.transaction_date.year == current_y)
            if t.type == "INCOME":
                total_inc += amt
                if is_curr_m:
                    curr_m_inc += amt
            elif t.type == "EXPENSE":
                total_exp += amt
                if is_curr_m:
                    curr_m_exp += amt

        net_bal = total_inc - total_exp
        savings = total_inc - total_exp
        savings_rate = (savings / total_inc * 100.0) if total_inc > 0 else 0.0

        return AnalyticsSummaryResponse(
            total_income=round(total_inc, 2),
            total_expense=round(total_exp, 2),
            net_balance=round(net_bal, 2),
            current_month_income=round(curr_m_inc, 2),
            current_month_expense=round(curr_m_exp, 2),
            savings=round(savings, 2),
            savings_rate=round(max(0.0, savings_rate), 1)
        )

    @staticmethod
    def get_category_breakdown(db: Session, user_id: int, month: int = None, year: int = None) -> List[CategoryBreakdownItem]:
        filters = [Transaction.user_id == user_id, Transaction.type == "EXPENSE"]
        if month and year:
            filters.append(extract("month", Transaction.transaction_date) == month)
            filters.append(extract("year", Transaction.transaction_date) == year)

        expenses = db.query(Transaction).filter(and_(*filters)).all()
        total_exp = sum(float(t.amount) for t in expenses)

        cat_sums = defaultdict(float)
        for t in expenses:
            cat_name = t.category.title().strip() if t.category else "Other"
            cat_sums[cat_name] += float(t.amount)

        items = []
        for cat, amt in cat_sums.items():
            pct = (amt / total_exp * 100.0) if total_exp > 0 else 0.0
            items.append(CategoryBreakdownItem(
                category=cat,
                amount=round(amt, 2),
                percentage=round(pct, 1)
            ))

        items.sort(key=lambda x: x.amount, reverse=True)
        return items

    @staticmethod
    def get_monthly_trend(db: Session, user_id: int, num_months: int = 12) -> List[MonthlyTrendItem]:
        txs = db.query(Transaction).filter(Transaction.user_id == user_id).all()
        if not txs:
            return []

        monthly_data = defaultdict(lambda: {"income": 0.0, "expense": 0.0})
        for t in txs:
            m_key = t.transaction_date.strftime("%Y-%m")
            amt = float(t.amount)
            if t.type == "INCOME":
                monthly_data[m_key]["income"] += amt
            elif t.type == "EXPENSE":
                monthly_data[m_key]["expense"] += amt

        sorted_months = sorted(monthly_data.keys())[-num_months:]
        trend = []
        for m in sorted_months:
            inc = monthly_data[m]["income"]
            exp = monthly_data[m]["expense"]
            trend.append(MonthlyTrendItem(
                month=m,
                income=round(inc, 2),
                expense=round(exp, 2),
                savings=round(inc - exp, 2)
            ))
        return trend

    @staticmethod
    def generate_insights(db: Session, user_id: int) -> List[SpendingInsight]:
        txs = db.query(Transaction).filter(Transaction.user_id == user_id).all()
        if not txs:
            return [SpendingInsight(
                type="info",
                title="Welcome to SmartExpenseAI",
                description="Add transactions or import CSV data to unlock intelligent financial insights."
            )]

        insights = []
        today = date.today()

        # Build monthly expense dataframe
        records = [{
            "amount": float(t.amount),
            "type": t.type,
            "category": t.category.title().strip(),
            "date": pd.to_datetime(t.transaction_date)
        } for t in txs]

        df = pd.DataFrame(records)
        df["month_str"] = df["date"].dt.to_period("M").astype(str)

        exp_df = df[df["type"] == "EXPENSE"]
        if exp_df.empty:
            return [SpendingInsight(
                type="info",
                title="No Expense Data Yet",
                description="Add expense transactions to generate spending insights."
            )]

        # 1. Top Spending Category (Current Month)
        curr_m_str = today.strftime("%Y-%m")
        curr_exp_df = exp_df[exp_df["month_str"] == curr_m_str]
        if not curr_exp_df.empty:
            top_cat = curr_exp_df.groupby("category")["amount"].sum().idxmax()
            top_cat_amt = float(curr_exp_df.groupby("category")["amount"].sum().max())
            total_curr_exp = float(curr_exp_df["amount"].sum())
            pct = (top_cat_amt / total_curr_exp * 100) if total_curr_exp > 0 else 0
            insights.append(SpendingInsight(
                type="warning" if pct > 35 else "info",
                title=f"Highest Spending Category: {top_cat}",
                description=f"{top_cat} accounts for {pct:.1f}% (₹{top_cat_amt:,.2f}) of your total expenses this month."
            ))

        # 2. Month-over-Month Comparison
        unique_months = sorted(list(exp_df["month_str"].unique()))
        if len(unique_months) >= 2:
            last_m = unique_months[-1]
            prev_m = unique_months[-2]

            last_exp = float(exp_df[exp_df["month_str"] == last_m]["amount"].sum())
            prev_exp = float(exp_df[exp_df["month_str"] == prev_m]["amount"].sum())

            diff = last_exp - prev_exp
            pct_change = (diff / prev_exp * 100.0) if prev_exp > 0 else 0.0

            if pct_change > 10:
                insights.append(SpendingInsight(
                    type="warning",
                    title="Spending Growth Warning",
                    description=f"Your overall spending increased by {pct_change:.1f}% compared to last month ({prev_m})."
                ))
            elif pct_change < -5:
                insights.append(SpendingInsight(
                    type="positive",
                    title="Great Spending Reduction!",
                    description=f"You reduced your spending by {abs(pct_change):.1f}% compared to last month!"
                ))

        # 3. Daily Average Spending Rate (Current Month)
        if not curr_exp_df.empty:
            days_elapsed = max(1, today.day)
            daily_avg = total_curr_exp / days_elapsed
            projected_month_end = daily_avg * 30

            insights.append(SpendingInsight(
                type="info",
                title="Daily Spending Velocity",
                description=f"You are spending an average of ₹{daily_avg:,.2f} per day. At this pace, projected month-end expense is ₹{projected_month_end:,.2f}."
            ))

        # 4. Savings Rate Insight
        summary = AnalyticsService.get_summary(db, user_id)
        if summary.savings_rate >= 20:
            insights.append(SpendingInsight(
                type="positive",
                title="Healthy Savings Rate",
                description=f"Your current savings rate is {summary.savings_rate:.1f}%, which meets recommended personal finance standards."
            ))
        elif summary.current_month_income > 0 and summary.savings_rate < 10:
            insights.append(SpendingInsight(
                type="warning",
                title="Low Savings Rate",
                description=f"Your savings rate is only {summary.savings_rate:.1f}%. Consider reviewing non-essential category budgets."
            ))

        return insights
