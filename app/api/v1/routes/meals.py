from datetime import date

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.meal_entry import MealEntryCreate, MealEntryRead
from app.services.meal_entry_service import MealEntryService

router = APIRouter(prefix="/meals", tags=["Refeições"])


@router.post("", response_model=MealEntryRead, status_code=status.HTTP_201_CREATED)
async def log_meal(
    payload: MealEntryCreate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MealEntryService(session).create(current_user.id, payload)


@router.get("", response_model=list[MealEntryRead])
async def list_meals(
    log_date: date | None = Query(default=None, description="Padrão: hoje"),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await MealEntryService(session).list_for_date(current_user.id, log_date)


@router.delete("/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_meal(
    entry_id: str,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    import uuid as _uuid

    await MealEntryService(session).delete(current_user.id, _uuid.UUID(entry_id))
