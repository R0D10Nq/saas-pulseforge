import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_success(client: AsyncClient):
    payload = {
        "email": "newuser@test.com",
        "password": "SecurePassword123!",
        "first_name": "Иван",
        "last_name": "Петров",
        "workspace_name": "Компания Ивана",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    payload = {
        "email": "duplicate@test.com",
        "password": "SecurePassword123!",
        "first_name": "Анна",
        "last_name": "Сидорова",
        "workspace_name": "Воркспейс 1",
    }
    resp1 = await client.post("/api/v1/auth/register", json=payload)
    assert resp1.status_code == 201

    resp2 = await client.post("/api/v1/auth/register", json=payload)
    assert resp2.status_code == 400
    assert resp2.json()["error"]["code"] == "EMAIL_ALREADY_EXISTS"


@pytest.mark.asyncio
async def test_login_and_me(client: AsyncClient):
    # 1. Register
    reg_payload = {
        "email": "loginuser@test.com",
        "password": "LoginPassword123!",
        "first_name": "Ольга",
        "last_name": "Смирнова",
        "workspace_name": "Воркспейс Ольги",
    }
    reg_res = await client.post("/api/v1/auth/register", json=reg_payload)
    assert reg_res.status_code == 201

    # 2. Login
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "loginuser@test.com", "password": "LoginPassword123!"},
    )
    assert login_resp.status_code == 200
    tokens = login_resp.json()
    access_token = tokens["access_token"]

    # 3. Get /me
    me_resp = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert me_resp.status_code == 200
    user_data = me_resp.json()
    assert user_data["email"] == "loginuser@test.com"
    assert user_data["first_name"] == "Ольга"


@pytest.mark.asyncio
async def test_login_invalid_credentials(client: AsyncClient):
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "nonexistent@test.com", "password": "WrongPassword"},
    )
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "INVALID_CREDENTIALS"


@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient):
    # Register
    reg_resp = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "refreshtest@test.com",
            "password": "RefreshPassword123!",
            "first_name": "Тест",
            "last_name": "Рефреш",
            "workspace_name": "Тест Рефреш Воркспейс",
        },
    )
    assert reg_resp.status_code == 201
    tokens = reg_resp.json()
    refresh_tok = tokens["refresh_token"]

    # Refresh
    ref_resp = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_tok},
    )
    assert ref_resp.status_code == 200
    new_tokens = ref_resp.json()
    assert "access_token" in new_tokens
    assert "refresh_token" in new_tokens
