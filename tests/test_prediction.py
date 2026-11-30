from tests.test_transactions import get_auth_token

def test_ml_prediction_insufficient_data(client):
    token = get_auth_token(client, "ML User New", "mlnew@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Add transactions for only 1 month
    client.post("/api/transactions", json={
        "type": "EXPENSE",
        "amount": 18000.0,
        "category": "Food",
        "transaction_date": "2026-08-01"
    }, headers=headers)

    res = client.get("/api/predictions/latest", headers=headers)
    assert res.status_code == 200
    p = res.json()
    assert p["status"] == "insufficient_data"
    assert "Not enough historical data" in p["message"]

def test_ml_prediction_with_sufficient_data(client):
    token = get_auth_token(client, "ML User Pro", "mlpro@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Add expense transactions spanning 4 complete months
    months_data = [
        ("2026-01-15", 18000.0),
        ("2026-02-15", 19500.0),
        ("2026-03-15", 21000.0),
        ("2026-04-15", 20500.0),
    ]
    for dt, amt in months_data:
        client.post("/api/transactions", json={
            "type": "EXPENSE",
            "amount": amt,
            "category": "Food",
            "transaction_date": dt
        }, headers=headers)

    res = client.post("/api/predictions/generate", json={}, headers=headers)
    assert res.status_code == 200
    p = res.json()
    assert p["status"] == "success"
    assert p["predicted_expense"] >= 0.0  # Non-negativity check
    assert p["mae"] is not None
    assert p["rmse"] is not None
    assert p["r2"] is not None
    assert p["training_months"] == 4
