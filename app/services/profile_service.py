import uuid
from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import Profile
from app.repositories.meal_entry_repository import MealEntryRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.water_log_repository import WaterLogRepository
from app.repositories.weight_log_repository import WeightLogRepository
from app.schemas.profile import NutritionTargets, ProfileCreate, ProfileRead, ProfileUpdate
from app.services.streak_service import compute_streak


class ProfileService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.profiles = ProfileRepository(session)
        self.weights = WeightLogRepository(session)
        self.meals = MealEntryRepository(session)
        self.water = WaterLogRepository(session)

    async def _to_read_schema(self, profile: Profile) -> ProfileRead:
        nutrition = NutritionTargets(
            bmi=profile.bmi,
            bmr=profile.bmr,
            daily_calories_goal=profile.daily_calories_goal,
            **profile.macro_targets_g,
        )
        active_dates = (
            await self.weights.distinct_log_dates(user_id=profile.user_id)
            | await self.meals.distinct_log_dates(user_id=profile.user_id)
            | await self.water.distinct_log_dates(user_id=profile.user_id)
        )
        streak = compute_streak(active_dates, today=date.today())

        return ProfileRead(
            id=profile.id,
            user_id=profile.user_id,
            avatar_url=profile.avatar_url,
            streak_days=streak,
            name=profile.name,
            sex=profile.sex,
            age=profile.age,
            height_cm=profile.height_cm,
            weight_kg=profile.weight_kg,
            desired_weight_kg=profile.desired_weight_kg,
            goal=profile.goal,
            activity_level=profile.activity_level,
            budget=profile.budget,
            allergies=profile.allergies,
            diseases=profile.diseases,
            favorite_foods=profile.favorite_foods,
            language=profile.language,
            country=profile.country,
            city=profile.city,
            nutrition=nutrition,
        )

    async def get_for_user(self, user_id: uuid.UUID) -> ProfileRead | None:
        profile = await self.profiles.get_by_user_id(user_id)
        return await self._to_read_schema(profile) if profile else None

    async def create_from_onboarding(self, user_id: uuid.UUID, payload: ProfileCreate) -> ProfileRead:
        existing = await self.profiles.get_by_user_id(user_id)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="O perfil já foi criado. Utilize a atualização de perfil.",
            )
        profile = await self.profiles.create(user_id=user_id, **payload.model_dump())
        await self.session.commit()
        await self.session.refresh(profile)
        return await self._to_read_schema(profile)

    async def update(self, user_id: uuid.UUID, payload: ProfileUpdate) -> ProfileRead:
        profile = await self.profiles.get_by_user_id(user_id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Perfil não encontrado. Complete o onboarding primeiro.",
            )
        updated = await self.profiles.update(
            profile, **payload.model_dump(exclude_unset=True)
        )
        await self.session.commit()
        await self.session.refresh(updated)
        return await self._to_read_schema(updated)
