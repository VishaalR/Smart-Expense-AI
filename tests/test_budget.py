from tests.test_transactions import get_auth_token

def test_budget_creation_and_status(client):
    token = get_auth_token(client, "Budget User", "budget@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Add expense transaction
    client.post("/api/transactions", json={
        "type": "EXPENSE",
        "amount": 4200.0,
        "category": "Food",
        "transaction_date": "2026-08-10"
    }, headers=headers)

    # 2. Set Food budget = ₹5000
    res_b = client.post("/api/budgets", json={
        "category": "Food",
        "amount": 5000.0,
        "month": 8,
        "year": 2026
    }, headers=headers)
    assert res_b.status_code == 201

    # 3. Check status
    res_status = client.get("/api/budgets/status?month=8&year=2026", headers=headers)
    assert res_status.status_code == 200
    statuses = res_status.json()
    assert len(statuses) == 1
    item = statuses[0]
    assert item["category"] == "Food"
    assert item["actual_spent"] == 4200.0
    assert item["remaining_amount"] == 800.0
    assert item["percentage_used"] == 84.0
    assert item["is_exceeded"] is False
