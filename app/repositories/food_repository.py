import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.food import Food


class FoodRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def _base_query(self, *, search: str | None, category: str | None, tag: str | None):
        query = select(Food)
        if search:
            like = f"%{search.lower()}%"
            query = query.where(
                or_(func.lower(Food.name).like(like), func.lower(Food.description).like(like))
            )
        if category:
            query = query.where(func.lower(Food.category) == category.lower())
        if tag:
            query = query.where(Food.tags.any(tag))
        return query

    async def search(
        self,
        *,
        search: str | None = None,
        category: str | None = None,
        tag: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Food], int]:
        base = self._base_query(search=search, category=category, tag=tag)

        count_result = await self.session.execute(
            select(func.count()).select_from(base.subquery())
        )
        total = count_result.scalar_one()

        result = await self.session.execute(
            base.order_by(Food.name.asc()).limit(limit).offset(offset)
        )
        return list(result.scalars().all()), total

    async def get_by_id(self, food_id: uuid.UUID) -> Food | None:
        result = await self.session.execute(select(Food).where(Food.id == food_id))
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Food | None:
        result = await self.session.execute(select(Food).where(Food.slug == slug))
        return result.scalar_one_or_none()

    async def list_categories(self) -> list[str]:
        result = await self.session.execute(
            select(Food.category).distinct().order_by(Food.category.asc())
        )
        return [row[0] for row in result.all()]

    async def upsert_by_slug(self, *, slug: str, **fields) -> Food:
        existing = await self.get_by_slug(slug)
        if existing:
            for key, value in fields.items():
                setattr(existing, key, value)
            await self.session.flush()
            return existing
        food = Food(slug=slug, **fields)
        self.session.add(food)
        await self.session.flush()
        return food
