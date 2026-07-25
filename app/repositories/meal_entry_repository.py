import uuid
from datetime import date, datetime, time, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.meal_entry import MealEntry


class MealEntryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, *, user_id: uuid.UUID, **fields) -> MealEntry:
        entry = MealEntry(user_id=user_id, **fields)
        self.session.add(entry)
        await self.session.flush()
        return entry

    async def get_by_id(self, entry_id: uuid.UUID, user_id: uuid.UUID) -> MealEntry | None:
        result = await self.session.execute(
            select(MealEntry).where(MealEntry.id == entry_id, MealEntry.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def list_for_date(self, *, user_id: uuid.UUID, day: date) -> list[MealEntry]:
        start = datetime.combine(day, time.min, tzinfo=timezone.utc)
        end = datetime.combine(day, time.max, tzinfo=timezone.utc)
        result = await self.session.execute(
            select(MealEntry)
            .where(
                MealEntry.user_id == user_id,
                MealEntry.consumed_at >= start,
                MealEntry.consumed_at <= end,
            )
            .order_by(MealEntry.consumed_at.asc())
        )
        return list(result.scalars().all())

    async def delete(self, entry: MealEntry) -> None:
        await self.session.delete(entry)
        await self.session.flush()

    async def distinct_log_dates(self, *, user_id: uuid.UUID) -> set[date]:
        result = await self.session.execute(
            select(MealEntry.consumed_at).where(MealEntry.user_id == user_id)
        )
        return {row[0].date() for row in result.all()}
