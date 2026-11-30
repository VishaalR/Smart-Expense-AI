import numpy as np
import pandas as pd
from typing import List, Dict, Any
from sklearn.ensemble import IsolationForest

class AnomalyDetector:
    """
    Detects unusual spending transactions using IsolationForest and statistical robust Z-Scores.
    Strictly avoids calling transactions 'fraud'. Uses 'Unusual spending' terminology.
    """

    def __init__(self, user_id: int):
        self.user_id = user_id

    def detect_anomalies(self, transactions: List[Any]) -> List[Dict[str, Any]]:
        """
        Analyzes expense transactions and identifies statistical outliers.
        """
        # Filter expense transactions
        expenses = [t for t in transactions if t.type == "EXPENSE"]
        if len(expenses) < 5:
            # Need minimum 5 transactions for sensible statistical baseline
            return []

        df = pd.DataFrame([{
            "id": t.id,
            "date": str(t.transaction_date),
            "category": t.category,
            "amount": float(t.amount),
            "description": t.description or "Expense"
        } for t in expenses])

        amounts = df["amount"].values.reshape(-1, 1)
        mean_amount = float(df["amount"].mean())
        std_amount = float(df["amount"].std()) if len(df) > 1 else 0.0

        # Method 1: IsolationForest for multi-dimensional anomaly detection if enough samples
        anomalies = []
        if len(df) >= 10:
            iso = IsolationForest(contamination=0.05, random_state=42)
            preds = iso.fit_predict(amounts)
            df["is_anomaly_iso"] = preds == -1
        else:
            df["is_anomaly_iso"] = False

        # Method 2: Statistical Z-Score > 2.5 or amount > 2.5 * category mean
        cat_means = df.groupby("category")["amount"].transform("mean")
        cat_stds = df.groupby("category")["amount"].transform("std").fillna(1.0)
        z_scores = (df["amount"] - mean_amount) / (std_amount if std_amount > 0 else 1.0)
        cat_z_scores = (df["amount"] - cat_means) / cat_stds.replace(0, 1.0)

        df["is_anomaly_stat"] = (z_scores > 2.5) | (cat_z_scores > 2.5) | (df["amount"] > 3.0 * mean_amount)

        is_anomalous = df["is_anomaly_iso"] | df["is_anomaly_stat"]
        anom_df = df[is_anomalous].sort_values(by="amount", ascending=False)

        for _, row in anom_df.iterrows():
            amt = float(row["amount"])
            cat = str(row["category"])
            cat_mean_val = float(df[df["category"] == cat]["amount"].mean())
            
            anomalies.append({
                "transaction_id": int(row["id"]),
                "date": str(row["date"]),
                "category": cat,
                "amount": amt,
                "description": str(row["description"]),
                "historical_avg": round(cat_mean_val, 2),
                "message": f"₹{amt:,.2f} {cat} transaction is unusually high compared to your historical average of ₹{cat_mean_val:,.2f}."
            })

        return anomalies
