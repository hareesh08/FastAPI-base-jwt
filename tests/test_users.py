import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_me(client: AsyncClient, auth_headers):
    response = await client.get("/api/v1/users/me", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test@example.com"
    assert data["username"] == "testuser"
    assert "hashed_password" not in data


@pytest.mark.asyncio
async def test_put_me(client: AsyncClient, auth_headers):
    response = await client.put(
        "/api/v1/users/me",
        json={"full_name": "Updated Name"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated Name"


@pytest.mark.asyncio
async def test_patch_me(client: AsyncClient, auth_headers):
    response = await client.patch(
        "/api/v1/users/me",
        json={"username": "updateduser"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["username"] == "updateduser"


@pytest.mark.asyncio
async def test_change_password_success(client: AsyncClient, auth_headers):
    response = await client.post(
        "/api/v1/users/me/change-password",
        json={"old_password": "Test1234", "new_password": "NewPass1234"},
        headers=auth_headers,
    )
    assert response.status_code == 200
    assert response.json()["id"]


@pytest.mark.asyncio
async def test_change_password_wrong_old(client: AsyncClient, auth_headers):
    response = await client.post(
        "/api/v1/users/me/change-password",
        json={"old_password": "WrongPass1", "new_password": "NewPass1234"},
        headers=auth_headers,
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_delete_me(client: AsyncClient, auth_headers):
    response = await client.delete("/api/v1/users/me", headers=auth_headers)
    assert response.status_code == 204


@pytest.mark.asyncio
async def test_unauthorized_access(client: AsyncClient):
    response = await client.get("/api/v1/users/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_non_superuser_admin_route(client: AsyncClient, auth_headers):
    response = await client.get("/api/v1/users/", headers=auth_headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_superuser_get_user(client: AsyncClient, superuser_headers, test_user):
    response = await client.get(
        f"/api/v1/users/{test_user.id}", headers=superuser_headers
    )
    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"


@pytest.mark.asyncio
async def test_superuser_list_users(client: AsyncClient, superuser_headers):
    response = await client.get("/api/v1/users/", headers=superuser_headers)
    assert response.status_code == 200
    assert isinstance(response.json(), list)


@pytest.mark.asyncio
async def test_superuser_get_nonexistent_user(client: AsyncClient, superuser_headers):
    response = await client.get(
        "/api/v1/users/nonexistent-id", headers=superuser_headers
    )
    assert response.status_code == 404
