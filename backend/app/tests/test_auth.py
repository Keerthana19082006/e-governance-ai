import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_citizen_success(client: AsyncClient):
    payload = {
        "name": "Priya Ramesh",
        "email": "priya.ramesh@test.in",
        "password": "SecurePassword123!",
        "role": "citizen",
        "phone": "+91 98888 77777",
        "state": "Karnataka",
    }
    response = await client.post("/api/auth/register", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "user" in data
    assert "token" in data
    assert data["user"]["email"] == "priya.ramesh@test.in"
    assert data["user"]["role"] == "citizen"


@pytest.mark.asyncio
async def test_register_duplicate_email_fails(client: AsyncClient):
    payload = {
        "name": "Duplicate User",
        "email": "citizen@test.gov.in",
        "password": "Password123!",
    }
    response = await client.post("/api/auth/register", json=payload)
    assert response.status_code == 400
    assert "already exists" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient):
    payload = {
        "email": "citizen@test.gov.in",
        "password": "Citizen@123",
    }
    response = await client.post("/api/auth/login", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "token" in data
    assert "refreshToken" in data
    assert data["user"]["email"] == "citizen@test.gov.in"


@pytest.mark.asyncio
async def test_login_invalid_password_fails(client: AsyncClient):
    payload = {
        "email": "citizen@test.gov.in",
        "password": "WrongPassword!",
    }
    response = await client.post("/api/auth/login", json=payload)
    assert response.status_code == 401
    assert "invalid" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_get_current_user_me(client: AsyncClient, citizen_auth_headers: dict):
    response = await client.get("/api/auth/me", headers=citizen_auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "usr-citizen-test"
    assert data["email"] == "citizen@test.gov.in"
    assert data["role"] == "citizen"


@pytest.mark.asyncio
async def test_get_me_unauthorized(client: AsyncClient):
    response = await client.get("/api/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient):
    login_res = await client.post(
        "/api/auth/login",
        json={"email": "citizen@test.gov.in", "password": "Citizen@123"},
    )
    refresh_token = login_res.json()["refreshToken"]

    response = await client.post("/api/auth/refresh", json={"refreshToken": refresh_token})
    assert response.status_code == 200
    data = response.json()
    assert "accessToken" in data
    assert data["tokenType"] == "bearer"


@pytest.mark.asyncio
async def test_logout(client: AsyncClient, citizen_auth_headers: dict):
    response = await client.post("/api/auth/logout", headers=citizen_auth_headers)
    assert response.status_code == 200
    assert response.json()["status"] == "success"
