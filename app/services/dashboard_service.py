import uuid
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.meal_entry_repository import MealEntryRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.water_log_repository import WaterLogRepository
from app.repositories.weight_log_repository import WeightLogRepository
from app.schemas.dashboard import DashboardResponse, TodaySummary
from app.schemas.meal_entry import MealEntryRead
from app.schemas.profile import NutritionTargets
from app.schemas.weight_log import WeightLogRead
from app.services.streak_service import compute_streak


class DashboardService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.profiles = ProfileRepository(session)
        self.meals = MealEntryRepository(session)
        self.water = WaterLogRepository(session)
        self.weights = WeightLogRepository(session)

    async def get_today(self, user_id: uuid.UUID) -> DashboardResponse:
        profile = await self.profiles.get_by_user_id(user_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Perfil não encontrado. Complete o onboarding primeiro.",
            )

        today = date.today()
        meals_today = await self.meals.list_for_date(user_id=user_id, day=today)
        water_today = await self.water.get_for_date(user_id=user_id, day=today)
        weekly_weight = await self.weights.last_n_days(user_id=user_id, days=7)

        active_dates = (
            await self.weights.distinct_log_dates(user_id=user_id)
            | await self.meals.distinct_log_dates(user_id=user_id)
            | await self.water.distinct_log_dates(user_id=user_id)
        )
        streak = compute_streak(active_dates, today=today)

        nutrition = NutritionTargets(
            bmi=profile.bmi,
            bmr=profile.bmr,
            daily_calories_goal=profile.daily_calories_goal,
            **profile.macro_targets_g,
        )

        return DashboardResponse(
            nutrition_targets=nutrition,
            today=TodaySummary(
                calories_consumed=sum(m.calories for m in meals_today),
                protein_g=sum(m.protein_g for m in meals_today),
                carbs_g=sum(m.carbs_g for m in meals_today),
                fat_g=sum(m.fat_g for m in meals_today),
                water_ml=water_today.amount_ml if water_today else 0,
                meals=[MealEntryRead.model_validate(m, from_attributes=True) for m in meals_today],
            ),
            weekly_weight=[WeightLogRead.model_validate(w, from_attributes=True) for w in weekly_weight],
            streak_days=streak,
            current_weight_kg=profile.weight_kg,
        )
