import os
import joblib
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime, date
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.dummy import DummyRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score

MODELS_DIR = "models"
os.makedirs(MODELS_DIR, exist_ok=True)

class SpendingPredictor:
    """
    ML Spending Predictor for forecasting future monthly personal expenses.
    Enforces minimum historical data requirements, chronological time-series splitting,
    and rigorous evaluation.
    """

    def __init__(self, user_id: int):
        self.user_id = user_id
        self.model_path = os.path.join(MODELS_DIR, f"user_{user_id}_predictor.joblib")

    def prepare_monthly_dataframe(self, transactions: List[Any]) -> pd.DataFrame:
        """
        Converts raw database transactions into a monthly aggregated DataFrame.
        """
        if not transactions:
            return pd.DataFrame()

        records = []
        for t in transactions:
            records.append({
                "id": t.id,
                "type": t.type,
                "amount": float(t.amount),
                "category": t.category.lower().strip(),
                "date": pd.to_datetime(t.transaction_date)
            })

        df = pd.DataFrame(records)
        df["month_str"] = df["date"].dt.to_period("M").astype(str)

        # Aggregate monthly stats
        grouped = df.groupby(["month_str", "type"]).agg(
            total_amount=("amount", "sum"),
            tx_count=("amount", "count"),
            avg_tx=("amount", "mean")
        ).reset_index()

        # Pivot by type
        pivot_expense = grouped[grouped["type"] == "EXPENSE"].set_index("month_str")
        pivot_income = grouped[grouped["type"] == "INCOME"].set_index("month_str")

        # Category expense breakdown per month
        expense_df = df[df["type"] == "EXPENSE"]
        category_pivot = pd.pivot_table(
            expense_df,
            values="amount",
            index="month_str",
            columns="category",
            aggfunc="sum",
            fill_value=0.0
        )

        all_months = sorted(list(set(df["month_str"])))
        if not all_months:
            return pd.DataFrame()

        monthly_rows = []
        for m in all_months:
            exp_row = pivot_expense.loc[m] if m in pivot_expense.index else None
            inc_row = pivot_income.loc[m] if m in pivot_income.index else None

            exp_total = float(exp_row["total_amount"]) if exp_row is not None else 0.0
            tx_cnt = int(exp_row["tx_count"]) if exp_row is not None else 0
            avg_tx = float(exp_row["avg_tx"]) if exp_row is not None else 0.0
            inc_total = float(inc_row["total_amount"]) if inc_row is not None else 0.0

            # Categories
            cats = category_pivot.loc[m].to_dict() if m in category_pivot.index else {}
            food_exp = cats.get("food", 0.0)
            shopping_exp = cats.get("shopping", 0.0)
            transport_exp = cats.get("transport", 0.0)
            ent_exp = cats.get("entertainment", 0.0)
            util_exp = cats.get("utilities", 0.0)
            health_exp = cats.get("healthcare", 0.0) or cats.get("health", 0.0)
            other_exp = exp_total - (food_exp + shopping_exp + transport_exp + ent_exp + util_exp + health_exp)

            monthly_rows.append({
                "month_str": m,
                "expense": exp_total,
                "income": inc_total,
                "tx_count": tx_cnt,
                "avg_tx": avg_tx,
                "food_expense": food_exp,
                "shopping_expense": shopping_exp,
                "transport_expense": transport_exp,
                "entertainment_expense": ent_exp,
                "utilities_expense": util_exp,
                "health_expense": health_exp,
                "other_expense": max(0.0, float(other_exp))
            })

        res_df = pd.DataFrame(monthly_rows)
        res_df = res_df.sort_values("month_str").reset_index(drop=True)
        return res_df

    def create_features(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
        """
        Creates time-lagged features for predicting target expense.
        Target: expense of month t
        Features: derived from months <= t-1 (no data leakage).
        """
        df = df.copy()
        df["month_index"] = np.arange(len(df))
        df["prev_expense"] = df["expense"].shift(1)
        df["rolling_3_avg"] = df["expense"].shift(1).rolling(window=3, min_periods=1).mean()
        df["rolling_3_std"] = df["expense"].shift(1).rolling(window=3, min_periods=1).std().fillna(0.0)
        df["prev_tx_count"] = df["tx_count"].shift(1)
        df["prev_avg_tx"] = df["avg_tx"].shift(1)
        df["prev_income"] = df["income"].shift(1)
        df["savings_amount"] = df["prev_income"] - df["prev_expense"]
        df["savings_rate"] = (df["savings_amount"] / df["prev_income"].replace(0, 1.0)).clip(lower=-1.0, upper=1.0)

        df["prev_food"] = df["food_expense"].shift(1)
        df["prev_shopping"] = df["shopping_expense"].shift(1)
        df["prev_transport"] = df["transport_expense"].shift(1)
        df["prev_entertainment"] = df["entertainment_expense"].shift(1)
        df["prev_utilities"] = df["utilities_expense"].shift(1)
        df["prev_health"] = df["health_expense"].shift(1)
        df["prev_other"] = df["other_expense"].shift(1)

        # Drop first row since lag is NaN
        data = df.dropna(subset=["prev_expense"]).copy()

        feature_cols = [
            "month_index", "prev_expense", "rolling_3_avg", "rolling_3_std",
            "prev_tx_count", "prev_avg_tx", "prev_income", "savings_amount",
            "savings_rate", "prev_food", "prev_shopping", "prev_transport",
            "prev_entertainment", "prev_utilities", "prev_health", "prev_other"
        ]

        X = data[feature_cols].fillna(0.0)
        y = data["expense"]
        return X, y

    def predict_next_month(self, transactions: List[Any], current_month_actual: float = 0.0) -> Dict[str, Any]:
        """
        Main entry point for generating next-month expense prediction.
        """
        df = self.prepare_monthly_dataframe(transactions)
        
        # Check complete months requirement
        total_months = len(df) if not df.empty else 0

        if total_months < 3:
            return {
                "status": "insufficient_data",
                "message": "Not enough historical data for a reliable prediction. Add transactions for at least 3 months to enable expense forecasting.",
                "training_months": total_months,
                "reliability": "Insufficient"
            }

        # Data reliability rating
        if total_months < 6:
            reliability = "Limited"
            confidence_msg = "Prediction is based on limited historical data (3-5 months)."
        elif total_months < 12:
            reliability = "Good"
            confidence_msg = "Prediction is based on sufficient historical spending history (6-11 months)."
        else:
            reliability = "High"
            confidence_msg = "Prediction is based on extensive multi-month historical data (12+ months)."

        X, y = self.create_features(df)
        if len(X) < 2:
            return {
                "status": "insufficient_data",
                "message": "Not enough data points after time-lag feature creation. At least 3 complete months are required.",
                "training_months": total_months,
                "reliability": "Insufficient"
            }

        # Chronological train-test split: last month for testing, prior for training
        split_idx = max(1, len(X) - 1)
        X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
        y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

        # Train candidate models
        models = {
            "RandomForestRegressor": RandomForestRegressor(n_estimators=50, random_state=42, max_depth=5),
            "LinearRegression": LinearRegression(),
            "BaselineMean": DummyRegressor(strategy="mean")
        }

        best_model_name = "BaselineMean"
        best_model = models["BaselineMean"]
        best_mae = float("inf")
        best_rmse = float("inf")
        best_r2 = 0.0

        for name, m in models.items():
            try:
                m.fit(X_train, y_train)
                y_pred = m.predict(X_test)

                # Compute metrics
                mae = float(mean_absolute_error(y_test, y_pred))
                rmse = float(root_mean_squared_error(y_test, y_pred))
                
                # R2 can be erratic on single test sample, compute standard or dummy R2
                if len(y_test) > 1 and np.var(y_test) > 0:
                    r2_val = float(r2_score(y_test, y_pred))
                else:
                    # Approximation relative to mean variance
                    test_val = float(y_test.iloc[0]) if len(y_test) > 0 else 1.0
                    pred_val = float(y_pred[0]) if len(y_pred) > 0 else test_val
                    err_pct = abs(test_val - pred_val) / max(test_val, 1.0)
                    r2_val = max(0.0, 1.0 - err_pct)

                if mae < best_mae:
                    best_mae = mae
                    best_rmse = rmse
                    best_r2 = r2_val
                    best_model_name = name
                    best_model = m
            except Exception:
                continue

        # Retrain best model on ALL available historical data for final prediction
        best_model.fit(X, y)

        # Feature vector for NEXT month prediction derived from the latest month (t)
        latest_row = df.iloc[-1]
        next_month_idx = len(df)
        prev_exp = float(latest_row["expense"])
        rolling_3_avg = float(df["expense"].tail(3).mean())
        rolling_3_std = float(df["expense"].tail(3).std()) if len(df) >= 3 else 0.0
        prev_tx_cnt = int(latest_row["tx_count"])
        prev_avg_tx = float(latest_row["avg_tx"])
        prev_inc = float(latest_row["income"])
        sav_amt = prev_inc - prev_exp
        sav_rate = max(-1.0, min(1.0, sav_amt / prev_inc if prev_inc > 0 else 0.0))

        next_features = pd.DataFrame([{
            "month_index": next_month_idx,
            "prev_expense": prev_exp,
            "rolling_3_avg": rolling_3_avg,
            "rolling_3_std": 0.0 if (np.isnan(rolling_3_std) or np.isinf(rolling_3_std)) else float(rolling_3_std),
            "prev_tx_count": prev_tx_cnt,
            "prev_avg_tx": prev_avg_tx,
            "prev_income": prev_inc,
            "savings_amount": sav_amt,
            "savings_rate": sav_rate,
            "prev_food": float(latest_row.get("food_expense", 0.0)),
            "prev_shopping": float(latest_row.get("shopping_expense", 0.0)),
            "prev_transport": float(latest_row.get("transport_expense", 0.0)),
            "prev_entertainment": float(latest_row.get("entertainment_expense", 0.0)),
            "prev_utilities": float(latest_row.get("utilities_expense", 0.0)),
            "prev_health": float(latest_row.get("health_expense", 0.0)),
            "prev_other": float(latest_row.get("other_expense", 0.0))
        }])

        raw_pred = float(best_model.predict(next_features)[0])
        # Non-negativity check
        predicted_expense = max(0.0, round(raw_pred, 2))

        # Extract feature importances if available
        feature_importances = {}
        if hasattr(best_model, "feature_importances_"):
            importances = best_model.feature_importances_
            feature_names = next_features.columns
            for name, imp in zip(feature_names, importances):
                if imp > 0.01:
                    feature_importances[name] = round(float(imp), 4)

        # Save model joblib artifact
        try:
            joblib.dump(best_model, self.model_path)
        except Exception:
            pass

        # Calculate prediction month string (e.g. next month)
        latest_month_period = pd.Period(latest_row["month_str"], freq="M")
        next_month_str = str(latest_month_period + 1)
        hist_avg = float(df["expense"].mean())

        return {
            "status": "success",
            "message": confidence_msg,
            "prediction_month": next_month_str,
            "predicted_expense": round(predicted_expense, 2),
            "model_name": best_model_name,
            "mae": round(best_mae, 2),
            "rmse": round(best_rmse, 2),
            "r2": round(best_r2, 2),
            "training_months": total_months,
            "reliability": reliability,
            "confidence_status": confidence_msg,
            "current_month_actual": round(current_month_actual, 2),
            "historical_average": round(hist_avg, 2),
            "feature_importances": feature_importances
        }
