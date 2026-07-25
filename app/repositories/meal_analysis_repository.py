import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.meal_analysis import MealAnalysis


class MealAnalysisRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, *, user_id: uuid.UUID, **fields) -> MealAnalysis:
        analysis = MealAnalysis(user_id=user_id, **fields)
        self.session.add(analysis)
        await self.session.flush()
        return analysis

    async def get_by_id(self, analysis_id: uuid.UUID, user_id: uuid.UUID) -> MealAnalysis | None:
        result = await self.session.execute(
            select(MealAnalysis).where(
                MealAnalysis.id == analysis_id, MealAnalysis.user_id == user_id
            )
        )
        return result.scalar_one_or_none()

    async def list_recent(self, *, user_id: uuid.UUID, limit: int = 20) -> list[MealAnalysis]:
        result = await self.session.execute(
            select(MealAnalysis)
            .where(MealAnalysis.user_id == user_id)
            .order_by(MealAnalysis.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
