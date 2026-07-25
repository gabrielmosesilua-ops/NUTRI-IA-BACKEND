from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.repositories.weight_log_repository import WeightLogRepository
from app.schemas.weight_log import WeightLogCreate, WeightLogRead
from app.services.weight_log_service import WeightLogService

router = APIRouter(prefix="/weight-logs", tags=["Progresso"])


@router.post("", response_model=WeightLogRead, status_code=status.HTTP_201_CREATED)
async def log_weight(
    payload: WeightLogCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await WeightLogService(session).log(current_user.id, payload)


@router.get("/weekly", response_model=list[WeightLogRead])
async def weekly_progress(
    current_user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)
):
    return await WeightLogService(session).weekly_progress(current_user.id)


@router.get("/history", response_model=list[WeightLogRead])
async def weight_history(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    limit: int = Query(default=30, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    """Histórico paginado, com filtro opcional por período — usado em telas
    de análise mais profunda (o dashboard usa /weekly, que é mais leve)."""
    repo = WeightLogRepository(session)
    entries = await repo.history(
        user_id=current_user.id, date_from=date_from, date_to=date_to, limit=limit, offset=offset
    )
    return [WeightLogRead.model_validate(e, from_attributes=True) for e in entries]
