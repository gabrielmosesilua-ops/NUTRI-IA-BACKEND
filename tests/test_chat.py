from collections.abc import AsyncIterator
from unittest.mock import patch

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def _fake_stream(*_args, **_kwargs) -> AsyncIterator[str]:
    for chunk in ["Olá! ", "Com o teu objetivo, ", "sugiro priorizar proteína magra."]:
        yield chunk


async def _auth_with_profile(client: AsyncClient, email: str) -> dict:
    register = await client.post(
        "/api/v1/auth/register", json={"email": email, "password": "SenhaForte123", "name": "User"}
    )
    headers = {"Authorization": f"Bearer {register.json()['access_token']}"}
    await client.post(
        "/api/v1/profile",
        headers=headers,
        json={
            "name": "Chat Tester",
            "sex": "masculino",
            "age": 28,
            "height_cm": 178,
            "weight_kg": 75,
            "goal": "manter-peso",
            "activity_level": "moderado",
            "budget": "medio",
        },
    )
    return headers


@patch("app.services.chat_ai_service.OllamaChatService.stream_reply", new=_fake_stream)
async def test_stream_chat_reply_and_persist(client: AsyncClient):
    headers = await _auth_with_profile(client, "chat1@nutriai.ao")

    async with client.stream(
        "POST", "/api/v1/chat/stream", headers=headers, json={"content": "O que devo comer hoje?"}
    ) as resp:
        assert resp.status_code == 200
        full_text = ""
        async for chunk in resp.aiter_text():
            full_text += chunk

    assert full_text == "Olá! Com o teu objetivo, sugiro priorizar proteína magra."

    history = await client.get("/api/v1/chat/history", headers=headers)
    assert history.status_code == 200
    body = history.json()
    assert len(body) == 2
    assert body[0]["role"] == "user"
    assert body[0]["content"] == "O que devo comer hoje?"
    assert body[1]["role"] == "assistant"
    assert body[1]["content"] == full_text


@patch("app.services.chat_ai_service.OllamaChatService.stream_reply", new=_fake_stream)
async def test_chat_history_accumulates_across_messages(client: AsyncClient):
    headers = await _auth_with_profile(client, "chat2@nutriai.ao")

    for text in ["Primeira pergunta", "Segunda pergunta"]:
        async with client.stream(
            "POST", "/api/v1/chat/stream", headers=headers, json={"content": text}
        ) as resp:
            async for _ in resp.aiter_text():
                pass

    history = await client.get("/api/v1/chat/history", headers=headers)
    assert len(history.json()) == 4  # 2 user + 2 assistant


async def test_chat_without_profile_returns_guidance_message(client: AsyncClient):
    register = await client.post(
        "/api/v1/auth/register",
        json={"email": "chatnoprofile@nutriai.ao", "password": "SenhaForte123", "name": "NoProfile"},
    )
    headers = {"Authorization": f"Bearer {register.json()['access_token']}"}

    async with client.stream(
        "POST", "/api/v1/chat/stream", headers=headers, json={"content": "Olá"}
    ) as resp:
        full_text = ""
        async for chunk in resp.aiter_text():
            full_text += chunk

    assert "onboarding" in full_text.lower()


@patch("app.services.chat_ai_service.OllamaChatService.stream_reply", new=_fake_stream)
async def test_clear_chat_history(client: AsyncClient):
    headers = await _auth_with_profile(client, "chat3@nutriai.ao")

    async with client.stream(
        "POST", "/api/v1/chat/stream", headers=headers, json={"content": "Oi"}
    ) as resp:
        async for _ in resp.aiter_text():
            pass

    cleared = await client.delete("/api/v1/chat/history", headers=headers)
    assert cleared.status_code == 204

    history = await client.get("/api/v1/chat/history", headers=headers)
    assert history.json() == []


async def test_chat_requires_authentication(client: AsyncClient):
    resp = await client.post("/api/v1/chat/stream", json={"content": "Oi"})
    assert resp.status_code == 401
