def get_auth_token(client, name, email):
    client.post("/api/auth/register", json={"name": name, "email": email, "password": "Password123"})
    res = client.post("/api/auth/login", json={"email": email, "password": "Password123"})
    return res.json()["access_token"]

def test_transaction_crud_and_user_isolation(client):
    token_a = get_auth_token(client, "User A", "user_tx_a@example.com")
    token_b = get_auth_token(client, "User B", "user_tx_b@example.com")

    headers_a = {"Authorization": f"Bearer {token_a}"}
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # 1. User A creates transaction
    tx_data = {
        "type": "EXPENSE",
        "amount": 2500.0,
        "category": "Food",
        "description": "User A Dinner",
        "transaction_date": "2026-08-01",
        "payment_method": "UPI",
        "source": "MANUAL"
    }
    res_create = client.post("/api/transactions", json=tx_data, headers=headers_a)
    assert res_create.status_code == 201
    tx_id_a = res_create.json()["id"]

    # 2. User A reads transactions
    res_list = client.get("/api/transactions", headers=headers_a)
    assert res_list.status_code == 200
    assert res_list.json()["total"] == 1

    # 3. User Isolation Check: User B MUST NOT see User A's transaction
    res_list_b = client.get("/api/transactions", headers=headers_b)
    assert res_list_b.status_code == 200
    assert res_list_b.json()["total"] == 0

    # User B attempting to fetch User A's transaction by ID directly -> 404/Unauthorized
    res_single_b = client.get(f"/api/transactions/{tx_id_a}", headers=headers_b)
    assert res_single_b.status_code == 404

    # 4. User A updates transaction
    res_update = client.put(f"/api/transactions/{tx_id_a}", json={"amount": 3000.0}, headers=headers_a)
    assert res_update.status_code == 200
    assert res_update.json()["amount"] == 3000.0

    # 5. User A deletes transaction
    res_del = client.delete(f"/api/transactions/{tx_id_a}", headers=headers_a)
    assert res_del.status_code == 204

def test_transaction_validation(client):
    token = get_auth_token(client, "User Val", "val@example.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Invalid negative amount
    res1 = client.post("/api/transactions", json={
        "type": "EXPENSE",
        "amount": -500.0,
        "category": "Food",
        "transaction_date": "2026-08-01"
    }, headers=headers)
    assert res1.status_code == 422

    # Invalid empty category
    res2 = client.post("/api/transactions", json={
        "type": "EXPENSE",
        "amount": 500.0,
        "category": "   ",
        "transaction_date": "2026-08-01"
    }, headers=headers)
    assert res2.status_code == 422
