import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.water_log import WaterLog


class WaterLogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_for_date(self, *, user_id: uuid.UUID, day: date) -> WaterLog | None:
        result = await self.session.execute(
            select(WaterLog).where(WaterLog.user_id == user_id, WaterLog.log_date == day)
        )
        return result.scalar_one_or_none()

    async def add_amount(self, *, user_id: uuid.UUID, day: date, amount_ml: int) -> WaterLog:
        entry = await self.get_for_date(user_id=user_id, day=day)
        if entry:
            entry.amount_ml += amount_ml
            await self.session.flush()
            return entry
        entry = WaterLog(user_id=user_id, log_date=day, amount_ml=amount_ml)
        self.session.add(entry)
        await self.session.flush()
        return entry

    async def distinct_log_dates(self, *, user_id: uuid.UUID) -> set[date]:
        result = await self.session.execute(
            select(WaterLog.log_date).where(WaterLog.user_id == user_id, WaterLog.amount_ml > 0)
        )
        return {row[0] for row in result.all()}
