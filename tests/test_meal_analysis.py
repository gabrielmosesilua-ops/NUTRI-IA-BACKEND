import io
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from app.schemas.meal_analysis import MealAnalysisAIResult

pytestmark = pytest.mark.asyncio

FAKE_AI_RESULT = MealAnalysisAIResult(
    identified_foods=["Funge de Bombó", "Muamba de Galinha"],
    calories=520,
    protein_g=22,
    carbs_g=48,
    fat_g=24,
    fiber_g=3,
    nutritional_score="C",
    advantages=["Boa fonte de proteína"],
    disadvantages=["Rico em gordura saturada (óleo de palma)"],
    ingredients=["Frango", "Óleo de palma", "Farinha de mandioca"],
    healthy_alternatives=["Reduzir a quantidade de óleo de palma"],
    notes="Estimativa baseada em porção visual média.",
)


def _fake_image_file():
    # 1x1 pixel PNG — content-type is what matters for our validation, not real image data.
    png_bytes = bytes.fromhex(
        "89504e470d0a1a0a0000000d49484452000000010000000108020000009077"
        "3df40000000a49444154789c6360000002000100feff030000000049454e44ae426082"
    )
    return io.BytesIO(png_bytes)


async def _auth_headers(client: AsyncClient, email: str) -> dict:
    register = await client.post(
        "/api/v1/auth/register", json={"email": email, "password": "SenhaForte123", "name": "User"}
    )
    return {"Authorization": f"Bearer {register.json()['access_token']}"}


@patch("app.services.meal_analysis_service.OllamaVisionService")
async def test_analyze_meal_photo_persists_result(mock_vision_cls, client: AsyncClient, tmp_path):
    mock_instance = mock_vision_cls.return_value
    mock_instance.analyze_meal_photo = AsyncMock(return_value=FAKE_AI_RESULT)

    headers = await _auth_headers(client, "analysis1@nutriai.ao")
    files = {"file": ("meal.png", _fake_image_file(), "image/png")}

    resp = await client.post("/api/v1/meal-analysis", headers=headers, files=files)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["identified_foods"] == ["Funge de Bombó", "Muamba de Galinha"]
    assert body["calories"] == 520
    assert body["nutritional_score"] == "C"
    assert body["logged_meal_entry_id"] is None


@patch("app.services.meal_analysis_service.OllamaVisionService")
async def test_rejects_unsupported_content_type(mock_vision_cls, client: AsyncClient):
    headers = await _auth_headers(client, "analysis2@nutriai.ao")
    files = {"file": ("meal.txt", io.BytesIO(b"not an image"), "text/plain")}

    resp = await client.post("/api/v1/meal-analysis", headers=headers, files=files)
    assert resp.status_code == 415


@patch("app.services.meal_analysis_service.OllamaVisionService")
async def test_vision_provider_failure_returns_502(mock_vision_cls, client: AsyncClient):
    from app.services.vision_service import VisionAnalysisError

    mock_instance = mock_vision_cls.return_value
    mock_instance.analyze_meal_photo = AsyncMock(side_effect=VisionAnalysisError("chave inválida"))

    headers = await _auth_headers(client, "analysis3@nutriai.ao")
    files = {"file": ("meal.png", _fake_image_file(), "image/png")}

    resp = await client.post("/api/v1/meal-analysis", headers=headers, files=files)
    assert resp.status_code == 502


@patch("app.services.meal_analysis_service.OllamaVisionService")
async def test_log_analysis_as_meal_creates_meal_entry(mock_vision_cls, client: AsyncClient):
    mock_instance = mock_vision_cls.return_value
    mock_instance.analyze_meal_photo = AsyncMock(return_value=FAKE_AI_RESULT)

    headers = await _auth_headers(client, "analysis4@nutriai.ao")
    files = {"file": ("meal.png", _fake_image_file(), "image/png")}
    analysis = await client.post("/api/v1/meal-analysis", headers=headers, files=files)
    analysis_id = analysis.json()["id"]

    logged = await client.post(f"/api/v1/meal-analysis/{analysis_id}/log-meal", headers=headers)
    assert logged.status_code == 200
    assert logged.json()["calories"] == 520

    meals = await client.get("/api/v1/meals", headers=headers)
    assert len(meals.json()) == 1

    # Logging the same analysis twice should be rejected.
    second_attempt = await client.post(f"/api/v1/meal-analysis/{analysis_id}/log-meal", headers=headers)
    assert second_attempt.status_code == 409


@patch("app.services.meal_analysis_service.OllamaVisionService")
async def test_list_recent_analyses(mock_vision_cls, client: AsyncClient):
    mock_instance = mock_vision_cls.return_value
    mock_instance.analyze_meal_photo = AsyncMock(return_value=FAKE_AI_RESULT)

    headers = await _auth_headers(client, "analysis5@nutriai.ao")
    files = {"file": ("meal.png", _fake_image_file(), "image/png")}
    await client.post("/api/v1/meal-analysis", headers=headers, files=files)

    listing = await client.get("/api/v1/meal-analysis", headers=headers)
    assert listing.status_code == 200
    assert len(listing.json()) == 1
