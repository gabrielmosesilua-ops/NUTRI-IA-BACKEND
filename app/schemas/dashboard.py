from app.schemas.meal_entry import MealEntryRead
from app.schemas.profile import NutritionTargets
from app.schemas.weight_log import WeightLogRead
from pydantic import BaseModel


class TodaySummary(BaseModel):
    calories_consumed: float
    protein_g: float
    carbs_g: float
    fat_g: float
    water_ml: int
    meals: list[MealEntryRead]


class DashboardResponse(BaseModel):
    nutrition_targets: NutritionTargets
    today: TodaySummary
    weekly_weight: list[WeightLogRead]
    streak_days: int
    current_weight_kg: float
