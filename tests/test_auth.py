import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_signup_success(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": "new@example.com",
            "username": "newuser",
            "password": "NewPass1234",
            "full_name": "New User",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_signup_duplicate_email(client: AsyncClient, test_user):
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": "test@example.com",
            "username": "other",
            "password": "OtherPass1234",
        },
    )
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_signup_duplicate_username(client: AsyncClient, test_user):
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": "other@example.com",
            "username": "testuser",
            "password": "OtherPass1234",
        },
    )
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_signup_weak_password(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": "weak@example.com",
            "username": "weakuser",
            "password": "weak",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_signup_password_no_digit(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": "nodigit@example.com",
            "username": "nodigit",
            "password": "NoDigitHere",
        },
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_success(client: AsyncClient, test_user):
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "test@example.com", "password": "Test1234"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_login_bad_credentials(client: AsyncClient):
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "nonexistent@example.com", "password": "Wrong1234"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient, test_user):
    login_resp = await client.post(
        "/api/v1/auth/login",
        data={"username": "test@example.com", "password": "Test1234"},
    )
    refresh_token = login_resp.json()["refresh_token"]
    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["refresh_token"] != refresh_token


@pytest.mark.asyncio
async def test_refresh_token_reuse_blocked(client: AsyncClient, test_user):
    login_resp = await client.post(
        "/api/v1/auth/login",
        data={"username": "test@example.com", "password": "Test1234"},
    )
    refresh_token = login_resp.json()["refresh_token"]
    await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 401
