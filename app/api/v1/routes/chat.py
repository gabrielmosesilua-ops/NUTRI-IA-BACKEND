from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse

from app.api.v1.deps import get_current_user
from app.models.user import User
from app.schemas.chat_message import ChatMessageCreate, ChatMessageRead
from app.services.chat_service import ChatService

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("/stream")
async def stream_chat_reply(
    payload: ChatMessageCreate,
    current_user: User = Depends(get_current_user),
):
    """Envia uma mensagem e recebe a resposta da IA em streaming (texto puro,
    chunk a chunk) — o frontend lê via fetch + ReadableStream."""
    service = ChatService()
    return StreamingResponse(
        service.stream_reply(current_user.id, payload.content),
        media_type="text/plain",
    )


@router.get("/history", response_model=list[ChatMessageRead])
async def get_chat_history(current_user: User = Depends(get_current_user)):
    return await ChatService().get_history(current_user.id)


@router.delete("/history", status_code=status.HTTP_204_NO_CONTENT)
async def clear_chat_history(current_user: User = Depends(get_current_user)):
    await ChatService().clear_history(current_user.id)
