import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def _auth_with_profile(client: AsyncClient, email: str) -> dict:
    register = await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "SenhaForte123", "name": "User"},
    )
    token = register.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    await client.post(
        "/api/v1/profile",
        headers=headers,
        json={
            "name": "Teste Dashboard",
            "sex": "masculino",
            "age": 30,
            "height_cm": 175,
            "weight_kg": 80,
            "goal": "manter-peso",
            "activity_level": "moderado",
            "budget": "medio",
        },
    )
    return headers


async def test_log_meal_and_list_today(client: AsyncClient):
    headers = await _auth_with_profile(client, "meals1@nutriai.ao")

    resp = await client.post(
        "/api/v1/meals",
        headers=headers,
        json={"name": "Funge com muamba", "calories": 650, "protein_g": 30, "carbs_g": 80, "fat_g": 20},
    )
    assert resp.status_code == 201

    listing = await client.get("/api/v1/meals", headers=headers)
    assert listing.status_code == 200
    assert len(listing.json()) == 1
    assert listing.json()[0]["name"] == "Funge com muamba"


async def test_delete_meal(client: AsyncClient):
    headers = await _auth_with_profile(client, "meals2@nutriai.ao")
    created = await client.post(
        "/api/v1/meals", headers=headers, json={"name": "Lanche", "calories": 200}
    )
    entry_id = created.json()["id"]

    deleted = await client.delete(f"/api/v1/meals/{entry_id}", headers=headers)
    assert deleted.status_code == 204

    listing = await client.get("/api/v1/meals", headers=headers)
    assert listing.json() == []


async def test_water_log_accumulates(client: AsyncClient):
    headers = await _auth_with_profile(client, "water1@nutriai.ao")

    await client.post("/api/v1/water-logs", headers=headers, json={"amount_ml": 250})
    resp = await client.post("/api/v1/water-logs", headers=headers, json={"amount_ml": 300})
    assert resp.status_code == 200
    assert resp.json()["amount_ml"] == 550

    today = await client.get("/api/v1/water-logs/today", headers=headers)
    assert today.json()["amount_ml"] == 550


async def test_dashboard_aggregates_real_data(client: AsyncClient):
    headers = await _auth_with_profile(client, "dash1@nutriai.ao")

    await client.post(
        "/api/v1/meals",
        headers=headers,
        json={"name": "Almoço", "calories": 800, "protein_g": 40, "carbs_g": 90, "fat_g": 25},
    )
    await client.post("/api/v1/water-logs", headers=headers, json={"amount_ml": 500})

    resp = await client.get("/api/v1/dashboard/today", headers=headers)
    assert resp.status_code == 200
    body = resp.json()

    assert body["today"]["calories_consumed"] == 800
    assert body["today"]["protein_g"] == 40
    assert body["today"]["water_ml"] == 500
    assert len(body["today"]["meals"]) == 1
    assert body["streak_days"] == 1  # logged something today
    assert body["current_weight_kg"] == 80
    assert body["nutrition_targets"]["daily_calories_goal"] > 0


async def test_dashboard_without_profile_returns_404(client: AsyncClient):
    register = await client.post(
        "/api/v1/auth/register",
        json={"email": "noprofile@nutriai.ao", "password": "SenhaForte123", "name": "Xavier"},
    )
    assert register.status_code == 201, register.text
    headers = {"Authorization": f"Bearer {register.json()['access_token']}"}
    resp = await client.get("/api/v1/dashboard/today", headers=headers)
    assert resp.status_code == 404
