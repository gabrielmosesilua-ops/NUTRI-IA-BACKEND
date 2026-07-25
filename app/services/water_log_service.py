import uuid
from datetime import date

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.water_log_repository import WaterLogRepository
from app.schemas.water_log import WaterLogRead


class WaterLogService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repo = WaterLogRepository(session)

    async def add(self, user_id: uuid.UUID, amount_ml: int) -> WaterLogRead:
        entry = await self.repo.add_amount(user_id=user_id, day=date.today(), amount_ml=amount_ml)
        await self.session.commit()
        return WaterLogRead(log_date=entry.log_date, amount_ml=entry.amount_ml)

    async def today(self, user_id: uuid.UUID) -> WaterLogRead:
        entry = await self.repo.get_for_date(user_id=user_id, day=date.today())
        if not entry:
            return WaterLogRead(log_date=date.today(), amount_ml=0)
        return WaterLogRead(log_date=entry.log_date, amount_ml=entry.amount_ml)
