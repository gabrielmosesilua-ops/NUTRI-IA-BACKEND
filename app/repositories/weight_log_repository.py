import uuid
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.weight_log import WeightLog


class WeightLogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def upsert(
        self, *, user_id: uuid.UUID, log_date: date, weight_kg: float, adherence_pct: int | None
    ) -> WeightLog:
        result = await self.session.execute(
            select(WeightLog).where(WeightLog.user_id == user_id, WeightLog.log_date == log_date)
        )
        existing = result.scalar_one_or_none()
        if existing:
            existing.weight_kg = weight_kg
            if adherence_pct is not None:
                existing.adherence_pct = adherence_pct
            await self.session.flush()
            return existing

        entry = WeightLog(
            user_id=user_id, log_date=log_date, weight_kg=weight_kg, adherence_pct=adherence_pct
        )
        self.session.add(entry)
        await self.session.flush()
        return entry

    async def last_n_days(self, *, user_id: uuid.UUID, days: int = 7) -> list[WeightLog]:
        since = date.today() - timedelta(days=days - 1)
        result = await self.session.execute(
            select(WeightLog)
            .where(WeightLog.user_id == user_id, WeightLog.log_date >= since)
            .order_by(WeightLog.log_date.asc())
        )
        return list(result.scalars().all())

    async def history(
        self,
        *,
        user_id: uuid.UUID,
        date_from: date | None = None,
        date_to: date | None = None,
        limit: int = 30,
        offset: int = 0,
    ) -> list[WeightLog]:
        query = select(WeightLog).where(WeightLog.user_id == user_id)
        if date_from:
            query = query.where(WeightLog.log_date >= date_from)
        if date_to:
            query = query.where(WeightLog.log_date <= date_to)
        query = query.order_by(WeightLog.log_date.desc()).limit(limit).offset(offset)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def distinct_log_dates(self, *, user_id: uuid.UUID) -> set[date]:
        result = await self.session.execute(
            select(WeightLog.log_date).where(WeightLog.user_id == user_id)
        )
        return {row[0] for row in result.all()}
