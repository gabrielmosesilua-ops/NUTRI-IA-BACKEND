import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_register_creates_user_and_returns_tokens(client: AsyncClient):
    resp = await client.post(
        "/api/v1/auth/register",
        json={"email": "maria@nutriai.ao", "password": "SenhaForte123", "name": "Maria"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert "access_token" in body
    assert "refresh_token" in body
    assert body["token_type"] == "bearer"


async def test_register_duplicate_email_returns_409(client: AsyncClient):
    payload = {"email": "dup@nutriai.ao", "password": "SenhaForte123", "name": "Dup"}
    first = await client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201

    second = await client.post("/api/v1/auth/register", json=payload)
    assert second.status_code == 409


async def test_login_with_wrong_password_returns_401(client: AsyncClient):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "joao@nutriai.ao", "password": "SenhaForte123", "name": "Joao"},
    )
    resp = await client.post(
        "/api/v1/auth/login", json={"email": "joao@nutriai.ao", "password": "errada"}
    )
    assert resp.status_code == 401


async def test_me_requires_authentication(client: AsyncClient):
    resp = await client.get("/api/v1/auth/me")
    assert resp.status_code == 401


async def test_me_returns_current_user_with_valid_token(client: AsyncClient):
    register = await client.post(
        "/api/v1/auth/register",
        json={"email": "ana@nutriai.ao", "password": "SenhaForte123", "name": "Ana"},
    )
    token = register.json()["access_token"]

    resp = await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    assert resp.json()["email"] == "ana@nutriai.ao"
    assert resp.json()["name"] == "Ana"  # nome do registo tem de ser persistido, não descartado


async def test_refresh_token_rotation_invalidates_old_token(client: AsyncClient):
    register = await client.post(
        "/api/v1/auth/register",
        json={"email": "rotate@nutriai.ao", "password": "SenhaForte123", "name": "Rot"},
    )
    old_refresh = register.json()["refresh_token"]

    refreshed = await client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert refreshed.status_code == 200

    reused = await client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert reused.status_code == 401


async def test_logout_revokes_refresh_token(client: AsyncClient):
    register = await client.post(
        "/api/v1/auth/register",
        json={"email": "logout@nutriai.ao", "password": "SenhaForte123", "name": "Lo"},
    )
    refresh_token = register.json()["refresh_token"]

    logout = await client.post("/api/v1/auth/logout", json={"refresh_token": refresh_token})
    assert logout.status_code == 204

    after_logout = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
    assert after_logout.status_code == 401
