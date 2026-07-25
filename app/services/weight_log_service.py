import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.weight_log_repository import WeightLogRepository
from app.schemas.weight_log import WeightLogCreate, WeightLogRead


class WeightLogService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = WeightLogRepository(session)

    async def log(self, user_id: uuid.UUID, payload: WeightLogCreate) -> WeightLogRead:
        entry = await self.repo.upsert(
            user_id=user_id,
            log_date=payload.log_date,
            weight_kg=payload.weight_kg,
            adherence_pct=payload.adherence_pct,
        )
        await self.session.commit()
        return WeightLogRead.model_validate(entry, from_attributes=True)

    async def weekly_progress(self, user_id: uuid.UUID) -> list[WeightLogRead]:
        entries = await self.repo.last_n_days(user_id=user_id, days=7)
        return [WeightLogRead.model_validate(e, from_attributes=True) for e in entries]
