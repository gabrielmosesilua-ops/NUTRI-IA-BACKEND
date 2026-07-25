import pytest
from httpx import AsyncClient

from app.repositories.food_repository import FoodRepository

pytestmark = pytest.mark.asyncio


async def _seed_minimal_foods(db_session):
    repo = FoodRepository(db_session)
    await repo.upsert_by_slug(
        slug="funge-de-bombo", name="Funge de Bombó", category="Acompanhamento",
        description="Papa de mandioca.", calories_per_100g=160, protein_g=0.5, carbs_g=38,
        fat_g=0.2, fiber_g=1.0, vitamins=[], minerals=["Potássio"], benefits=["Energia rápida"],
        drawbacks=["Pouca proteína"], tags=["vegan", "base"], glycemic_index=94,
        serving_suggestion="150g", image_emoji="🍚",
    )
    await repo.upsert_by_slug(
        slug="frango-grelhado", name="Frango Grelhado", category="Proteína",
        description="Peito de frango grelhado.", calories_per_100g=165, protein_g=31, carbs_g=0,
        fat_g=3.6, fiber_g=0, vitamins=["Vitamina B6"], minerals=["Fósforo"],
        benefits=["Rico em proteína"], drawbacks=[], tags=["rico-em-proteina"],
        glycemic_index=0, serving_suggestion="120g", image_emoji="🍗",
    )
    await db_session.commit()


async def _auth_headers(client: AsyncClient, email: str) -> dict:
    register = await client.post(
        "/api/v1/auth/register", json={"email": email, "password": "SenhaForte123", "name": "User"}
    )
    return {"Authorization": f"Bearer {register.json()['access_token']}"}


async def test_list_foods_returns_seeded_items(client: AsyncClient, db_session):
    await _seed_minimal_foods(db_session)
    headers = await _auth_headers(client, "foods1@nutriai.ao")

    resp = await client.get("/api/v1/foods", headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 2
    assert len(body["items"]) == 2


async def test_search_by_name(client: AsyncClient, db_session):
    await _seed_minimal_foods(db_session)
    headers = await _auth_headers(client, "foods2@nutriai.ao")

    resp = await client.get("/api/v1/foods", params={"search": "frango"}, headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "Frango Grelhado"


async def test_filter_by_category(client: AsyncClient, db_session):
    await _seed_minimal_foods(db_session)
    headers = await _auth_headers(client, "foods3@nutriai.ao")

    resp = await client.get("/api/v1/foods", params={"category": "Proteína"}, headers=headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 1
    assert body["items"][0]["category"] == "Proteína"


async def test_pagination_limit(client: AsyncClient, db_session):
    await _seed_minimal_foods(db_session)
    headers = await _auth_headers(client, "foods4@nutriai.ao")

    resp = await client.get("/api/v1/foods", params={"limit": 1, "offset": 0}, headers=headers)
    body = resp.json()
    assert len(body["items"]) == 1
    assert body["total"] == 2  # total reflects the full match count, not just this page


async def test_list_categories(client: AsyncClient, db_session):
    await _seed_minimal_foods(db_session)
    headers = await _auth_headers(client, "foods5@nutriai.ao")

    resp = await client.get("/api/v1/foods/categories", headers=headers)
    assert resp.status_code == 200
    assert set(resp.json()) == {"Acompanhamento", "Proteína"}


async def test_get_food_by_id(client: AsyncClient, db_session):
    await _seed_minimal_foods(db_session)
    headers = await _auth_headers(client, "foods6@nutriai.ao")

    listing = await client.get("/api/v1/foods", headers=headers)
    food_id = listing.json()["items"][0]["id"]

    resp = await client.get(f"/api/v1/foods/{food_id}", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["id"] == food_id


async def test_foods_require_authentication(client: AsyncClient):
    resp = await client.get("/api/v1/foods")
    assert resp.status_code == 401
