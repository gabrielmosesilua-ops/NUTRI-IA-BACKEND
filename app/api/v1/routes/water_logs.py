from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.water_log import WaterLogAdd, WaterLogRead
from app.services.water_log_service import WaterLogService

router = APIRouter(prefix="/water-logs", tags=["Hidratação"])


@router.post("", response_model=WaterLogRead)
async def add_water(
    payload: WaterLogAdd,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await WaterLogService(session).add(current_user.id, payload.amount_ml)


@router.get("/today", response_model=WaterLogRead)
async def water_today(
    current_user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)
):
    return await WaterLogService(session).today(current_user.id)
