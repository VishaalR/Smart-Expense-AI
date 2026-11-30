from tests.test_transactions import get_auth_token

def test_analytics_summary_and_breakdown(client):
    token = get_auth_token(client, "Analytics User", "analytics@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Add Income
    client.post("/api/transactions", json={
        "type": "INCOME",
        "amount": 50000.0,
        "category": "Salary",
        "transaction_date": "2026-08-01"
    }, headers=headers)

    # Add Expenses
    client.post("/api/transactions", json={
        "type": "EXPENSE",
        "amount": 15000.0,
        "category": "Rent",
        "transaction_date": "2026-08-02"
    }, headers=headers)
    client.post("/api/transactions", json={
        "type": "EXPENSE",
        "amount": 5000.0,
        "category": "Food",
        "transaction_date": "2026-08-05"
    }, headers=headers)

    # Summary Check
    res_summary = client.get("/api/analytics/summary", headers=headers)
    assert res_summary.status_code == 200
    s = res_summary.json()
    assert s["total_income"] == 50000.0
    assert s["total_expense"] == 20000.0
    assert s["net_balance"] == 30000.0
    assert s["savings"] == 30000.0
    assert s["savings_rate"] == 60.0

    # Category Breakdown Check
    res_cat = client.get("/api/analytics/category-breakdown", headers=headers)
    assert res_cat.status_code == 200
    cats = res_cat.json()
    assert len(cats) == 2
    assert cats[0]["category"] == "Rent"
    assert cats[0]["amount"] == 15000.0
