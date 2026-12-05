def test_auth_workflow(client):
    # 1. Register organization first
    reg_data = {
        "name": "ValPharma Auth Test",
        "slug": "valpharma-auth",
        "description": "Auth test division",
        "admin_email": "auth.admin@valpharma.com",
        "admin_password": "SecurePassword123!",
        "admin_name": "Auth Admin"
    }
    reg_res = client.post("/api/v1/auth/register-organization", json=reg_data)
    assert reg_res.status_code == 200

    # 2. Invalid password
    res = client.post("/api/v1/auth/login", json={
        "email": "auth.admin@valpharma.com",
        "password": "WrongPassword"
    })
    assert res.status_code == 401

    # 3. Valid login
    res = client.post("/api/v1/auth/login", json={
        "email": "auth.admin@valpharma.com",
        "password": "SecurePassword123!"
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert "Organization Admin" in data["roles"]

    # 4. Create user under org
    headers = {"Authorization": f"Bearer {data['access_token']}"}
    create_user_res = client.post("/api/v1/auth/users", json={
        "email": "tester.new@valpharma.com",
        "password": "TesterPassword123!",
        "full_name": "Alex Tester",
        "role_names": ["Test Executor"]
    }, headers=headers)
    assert create_user_res.status_code == 200
    assert create_user_res.json()["email"] == "tester.new@valpharma.com"
