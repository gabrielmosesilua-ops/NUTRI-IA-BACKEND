import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def _register_and_auth_headers(client: AsyncClient, email: str) -> dict:
    register = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "SenhaForte123", "name": "User"},
    )
    token = register.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def test_create_profile_computes_nutrition_targets(client: AsyncClient):
    headers = await _register_and_auth_headers(client, "profile1@nutriai.ao")

    resp = await client.post(
        "/api/v1/profile",
        headers=headers,
        json={
            "name": "Gabriel Sebastião",
            "sex": "masculino",
            "age": 27,
            "height_cm": 176,
            "weight_kg": 78.4,
            "goal": "ganhar-massa",
            "activity_level": "moderado",
            "budget": "medio",
        },
    )
    assert resp.status_code == 201
    body = resp.json()

    # Mifflin-St Jeor para homem: 10*78.4 + 6.25*176 - 5*27 + 5 = 1754
    assert body["nutrition"]["bmr"] == 1754.0
    assert body["nutrition"]["bmi"] == 25.3
    # TDEE = 1754 * 1.55 * 1.15 (superávit p/ ganho de massa) ~ 3127
    assert body["nutrition"]["daily_calories_goal"] == 3127


async def test_cannot_create_profile_twice(client: AsyncClient):
    headers = await _register_and_auth_headers(client, "profile2@nutriai.ao")
    payload = {
        "name": "Teste",
        "sex": "feminino",
        "age": 30,
        "height_cm": 165,
        "weight_kg": 60,
        "goal": "emagrecer",
        "activity_level": "sedentario",
        "budget": "baixo",
    }
    first = await client.post("/api/v1/profile", headers=headers, json=payload)
    assert first.status_code == 201

    second = await client.post("/api/v1/profile", headers=headers, json=payload)
    assert second.status_code == 409


async def test_get_profile_without_onboarding_returns_404(client: AsyncClient):
    headers = await _register_and_auth_headers(client, "profile3@nutriai.ao")
    resp = await client.get("/api/v1/profile", headers=headers)
    assert resp.status_code == 404


async def test_update_profile_partial_fields(client: AsyncClient):
    headers = await _register_and_auth_headers(client, "profile4@nutriai.ao")
    await client.post(
        "/api/v1/profile",
        headers=headers,
        json={
            "name": "Teste",
            "sex": "masculino",
            "age": 25,
            "height_cm": 180,
            "weight_kg": 80,
            "goal": "manter-peso",
            "activity_level": "atleta",
            "budget": "alto",
        },
    )

    resp = await client.patch("/api/v1/profile", headers=headers, json={"weight_kg": 79.5, "city": "Benguela"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["weight_kg"] == 79.5
    assert body["city"] == "Benguela"
    assert body["name"] == "Teste"  # unchanged fields stay intact
