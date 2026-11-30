def test_register_and_login_user(client):
    # 1. Register User A
    reg_data = {
        "name": "Test User A",
        "email": "usera@example.com",
        "password": "Password123"
    }
    response = client.post("/api/auth/register", json=reg_data)
    assert response.status_code == 201
    user_json = response.json()
    assert user_json["email"] == "usera@example.com"
    assert "id" in user_json

    # 2. Duplicate registration attempt
    response_dup = client.post("/api/auth/register", json=reg_data)
    assert response_dup.status_code == 400
    assert "already exists" in response_dup.json()["detail"]

    # 3. Login User A
    login_data = {
        "email": "usera@example.com",
        "password": "Password123"
    }
    response_login = client.post("/api/auth/login", json=login_data)
    assert response_login.status_code == 200
    token_json = response_login.json()
    assert "access_token" in token_json
    token = token_json["access_token"]

    # 4. Access Protected Route /api/auth/me
    headers = {"Authorization": f"Bearer {token}"}
    response_me = client.get("/api/auth/me", headers=headers)
    assert response_me.status_code == 200
    assert response_me.json()["email"] == "usera@example.com"

def test_unauthorized_access(client):
    response = client.get("/api/auth/me")
    assert response.status_code == 401
