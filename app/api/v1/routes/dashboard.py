from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.dashboard import DashboardResponse
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/today", response_model=DashboardResponse)
async def dashboard_today(
    current_user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)
):
    """Um único call para tudo o que o painel inicial precisa:
    metas nutricionais, consumo de hoje, peso semanal e sequência real."""
    return await DashboardService(session).get_today(current_user.id)
