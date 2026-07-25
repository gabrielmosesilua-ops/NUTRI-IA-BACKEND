import uuid
from datetime import date, datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.meal_entry_repository import MealEntryRepository
from app.schemas.meal_entry import MealEntryCreate, MealEntryRead


class MealEntryService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = MealEntryRepository(session)

    async def create(self, user_id: uuid.UUID, payload: MealEntryCreate) -> MealEntryRead:
        entry = await self.repo.create(
            user_id=user_id,
            name=payload.name,
            meal_type=payload.meal_type,
            calories=payload.calories,
            protein_g=payload.protein_g,
            carbs_g=payload.carbs_g,
            fat_g=payload.fat_g,
            consumed_at=payload.consumed_at or datetime.now(timezone.utc),
        )
        await self.session.commit()
        await self.session.refresh(entry)
        return MealEntryRead.model_validate(entry, from_attributes=True)

    async def list_for_date(self, user_id: uuid.UUID, day: date | None = None) -> list[MealEntryRead]:
        entries = await self.repo.list_for_date(user_id=user_id, day=day or date.today())
        return [MealEntryRead.model_validate(e, from_attributes=True) for e in entries]

    async def delete(self, user_id: uuid.UUID, entry_id: uuid.UUID) -> None:
        entry = await self.repo.get_by_id(entry_id, user_id)
        if not entry:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Refeição não encontrada.")
        await self.repo.delete(entry)
        await self.session.commit()
