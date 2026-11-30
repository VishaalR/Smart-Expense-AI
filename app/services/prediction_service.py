from sqlalchemy.orm import Session
from sqlalchemy import extract
from typing import Dict, Any, Optional
from datetime import date
from app.database.models import Transaction, Budget, Prediction
from app.ml.spending_predictor import SpendingPredictor
from app.schemas.analytics import PredictionResponse

class PredictionService:
    @staticmethod
    def generate_prediction(db: Session, user_id: int) -> PredictionResponse:
        """
        Retrieves user transactions, runs ML prediction service, computes budget comparison,
        and saves prediction entry to DB.
        """
        # Fetch all user transactions sorted by date
        transactions = db.query(Transaction).filter(
            Transaction.user_id == user_id
        ).order_by(Transaction.transaction_date.asc()).all()

        today = date.today()
        # Compute actual spending in the current ongoing month
        curr_m_exp = db.query(Transaction).filter(
            Transaction.user_id == user_id,
            Transaction.type == "EXPENSE",
            extract("month", Transaction.transaction_date) == today.month,
            extract("year", Transaction.transaction_date) == today.year
        ).all()
        current_month_actual = sum(float(t.amount) for t in curr_m_exp)

        predictor = SpendingPredictor(user_id=user_id)
        result = predictor.predict_next_month(transactions, current_month_actual)

        if result["status"] != "success":
            return PredictionResponse(
                status=result["status"],
                message=result["message"],
                training_months=result.get("training_months", 0),
                reliability=result.get("reliability", "Insufficient")
            )

        # Check overall monthly budget for current/next period
        monthly_budget_obj = db.query(Budget).filter(
            Budget.user_id == user_id,
            Budget.category == None,  # Overall budget
            Budget.month == today.month,
            Budget.year == today.year
        ).first()

        budget_amt = float(monthly_budget_obj.amount) if monthly_budget_obj else None
        pred_exp = result["predicted_expense"]
        rem_budget = (budget_amt - pred_exp) if budget_amt is not None else None

        if budget_amt is not None:
            if pred_exp > budget_amt:
                forecast_status = "Likely to exceed budget"
            else:
                forecast_status = "Within Budget"
        else:
            forecast_status = "No Budget Set"

        # Store prediction in database
        prediction_record = Prediction(
            user_id=user_id,
            prediction_month=result["prediction_month"],
            predicted_expense=pred_exp,
            model_name=result["model_name"],
            mae=result["mae"],
            rmse=result["rmse"],
            r2=result["r2"],
            training_months=result["training_months"],
            reliability=result["reliability"]
        )
        db.add(prediction_record)
        db.commit()

        return PredictionResponse(
            status="success",
            message=result["message"],
            prediction_month=result["prediction_month"],
            predicted_expense=pred_exp,
            model_name=result["model_name"],
            mae=result["mae"],
            rmse=result["rmse"],
            r2=result["r2"],
            training_months=result["training_months"],
            reliability=result["reliability"],
            confidence_status=result["confidence_status"],
            current_month_actual=round(current_month_actual, 2),
            historical_average=result["historical_average"],
            monthly_budget=budget_amt,
            expected_remaining_budget=round(rem_budget, 2) if rem_budget is not None else None,
            forecast_status=forecast_status,
            feature_importances=result.get("feature_importances")
        )

    @staticmethod
    def get_latest_prediction(db: Session, user_id: int) -> Optional[PredictionResponse]:
        """
        Returns latest saved prediction or generates new one if transactions exist.
        """
        latest = db.query(Prediction).filter(
            Prediction.user_id == user_id
        ).order_by(Prediction.created_at.desc()).first()

        if latest:
            today = date.today()
            curr_m_exp = db.query(Transaction).filter(
                Transaction.user_id == user_id,
                Transaction.type == "EXPENSE",
                extract("month", Transaction.transaction_date) == today.month,
                extract("year", Transaction.transaction_date) == today.year
            ).all()
            current_month_actual = sum(float(t.amount) for t in curr_m_exp)

            monthly_budget_obj = db.query(Budget).filter(
                Budget.user_id == user_id,
                Budget.category == None,
                Budget.month == today.month,
                Budget.year == today.year
            ).first()

            budget_amt = float(monthly_budget_obj.amount) if monthly_budget_obj else None
            pred_exp = float(latest.predicted_expense)
            rem_budget = (budget_amt - pred_exp) if budget_amt is not None else None

            if budget_amt is not None:
                forecast_status = "Likely to exceed budget" if pred_exp > budget_amt else "Within Budget"
            else:
                forecast_status = "No Budget Set"

            return PredictionResponse(
                status="success",
                message=f"Prediction is based on historical spending history ({latest.reliability} reliability).",
                prediction_month=latest.prediction_month,
                predicted_expense=pred_exp,
                model_name=latest.model_name,
                mae=latest.mae,
                rmse=latest.rmse,
                r2=latest.r2,
                training_months=latest.training_months,
                reliability=latest.reliability,
                confidence_status=f"Reliability: {latest.reliability}",
                current_month_actual=round(current_month_actual, 2),
                monthly_budget=budget_amt,
                expected_remaining_budget=round(rem_budget, 2) if rem_budget is not None else None,
                forecast_status=forecast_status
            )

        # Fallback to generating a fresh prediction
        return PredictionService.generate_prediction(db, user_id)
