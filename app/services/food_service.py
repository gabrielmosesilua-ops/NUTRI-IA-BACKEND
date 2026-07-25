import uuid

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.food_repository import FoodRepository
from app.schemas.food import FoodListResponse, FoodRead


class FoodService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = FoodRepository(session)

    async def search(
        self,
        *,
        search: str | None,
        category: str | None,
        tag: str | None,
        limit: int,
        offset: int,
    ) -> FoodListResponse:
        foods, total = await self.repo.search(
            search=search, category=category, tag=tag, limit=limit, offset=offset
        )
        return FoodListResponse(
            items=[FoodRead.model_validate(f, from_attributes=True) for f in foods],
            total=total,
            limit=limit,
            offset=offset,
        )

    async def get(self, food_id: uuid.UUID) -> FoodRead:
        food = await self.repo.get_by_id(food_id)
        if not food:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alimento não encontrado.")
        return FoodRead.model_validate(food, from_attributes=True)

    async def categories(self) -> list[str]:
        return await self.repo.list_categories()
