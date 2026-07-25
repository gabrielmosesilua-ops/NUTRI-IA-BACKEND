import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.food import FoodListResponse, FoodRead
from app.services.food_service import FoodService

router = APIRouter(prefix="/foods", tags=["Alimentos"])


@router.get("", response_model=FoodListResponse)
async def list_foods(
    search: str | None = Query(default=None, description="Busca por nome ou descrição"),
    category: str | None = Query(default=None),
    tag: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await FoodService(session).search(
        search=search, category=category, tag=tag, limit=limit, offset=offset
    )


@router.get("/categories", response_model=list[str])
async def list_categories(
    current_user: User = Depends(get_current_user), session: AsyncSession = Depends(get_db)
):
    return await FoodService(session).categories()


@router.get("/{food_id}", response_model=FoodRead)
async def get_food(
    food_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
):
    return await FoodService(session).get(food_id)
