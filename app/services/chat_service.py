import uuid
from collections.abc import AsyncIterator

from app.db.session import AsyncSessionLocal
from app.repositories.chat_message_repository import ChatMessageRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.chat_message import ChatMessageRead
from app.services.chat_ai_service import ChatAIError, OllamaChatService


class ChatService:
    async def stream_reply(self, user_id: uuid.UUID, user_message: str) -> AsyncIterator[str]:
        """Persists the user message, streams the AI reply chunk by chunk,
        then persists the full assistant reply once the stream ends.

        Uses its own DB session (independent from the request's) because a
        StreamingResponse keeps running after the route handler returns —
        a request-scoped `Depends(get_db)` session would already be closed
        by then.
        """
        async with AsyncSessionLocal() as session:
            profiles = ProfileRepository(session)
            messages = ChatMessageRepository(session)

            profile = await profiles.get_by_user_id(user_id)
            if not profile:
                yield "Ainda não completaste o teu perfil — termina o onboarding para eu poder ajudar-te com contexto real sobre os teus objetivos."
                return

            history = await messages.list_recent(user_id=user_id)
            await messages.create(user_id=user_id, role="user", content=user_message)
            await session.commit()

            full_reply = ""
            try:
                ai = OllamaChatService()
                async for chunk in ai.stream_reply(profile, history, user_message):
                    full_reply += chunk
                    yield chunk
            except ChatAIError as exc:
                error_text = f"\n\n[Não foi possível completar a resposta: {exc}]"
                full_reply += error_text
                yield error_text
            finally:
                if full_reply.strip():
                    await messages.create(user_id=user_id, role="assistant", content=full_reply)
                    await session.commit()

    async def get_history(self, user_id: uuid.UUID) -> list[ChatMessageRead]:
        async with AsyncSessionLocal() as session:
            repo = ChatMessageRepository(session)
            history = await repo.list_recent(user_id=user_id)
            return [ChatMessageRead.model_validate(m, from_attributes=True) for m in history]

    async def clear_history(self, user_id: uuid.UUID) -> None:
        async with AsyncSessionLocal() as session:
            repo = ChatMessageRepository(session)
            await repo.clear(user_id=user_id)
            await session.commit()
