import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ActivityLevel, Budget, Goal, Sex


class ProfileBase(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    sex: Sex
    age: int = Field(ge=10, le=120)
    height_cm: float = Field(ge=80, le=260)
    weight_kg: float = Field(ge=20, le=400)
    desired_weight_kg: float | None = Field(default=None, ge=20, le=400)
    goal: Goal
    activity_level: ActivityLevel
    budget: Budget
    allergies: list[str] = Field(default_factory=list)
    diseases: list[str] = Field(default_factory=list)
    favorite_foods: list[str] = Field(default_factory=list)
    language: str = "pt-AO"
    country: str = "Angola"
    city: str | None = None


class ProfileCreate(ProfileBase):
    """Payload sent once, at the end of onboarding."""
    pass


class ProfileUpdate(BaseModel):
    """All fields optional — partial update from the Profile screen."""
    name: str | None = Field(default=None, min_length=2, max_length=255)
    avatar_url: str | None = None
    sex: Sex | None = None
    age: int | None = Field(default=None, ge=10, le=120)
    height_cm: float | None = Field(default=None, ge=80, le=260)
    weight_kg: float | None = Field(default=None, ge=20, le=400)
    desired_weight_kg: float | None = Field(default=None, ge=20, le=400)
    goal: Goal | None = None
    activity_level: ActivityLevel | None = None
    budget: Budget | None = None
    allergies: list[str] | None = None
    diseases: list[str] | None = None
    favorite_foods: list[str] | None = None
    language: str | None = None
    country: str | None = None
    city: str | None = None


class NutritionTargets(BaseModel):
    bmi: float
    bmr: float
    daily_calories_goal: int
    protein_g: int
    carbs_g: int
    fat_g: int


class ProfileRead(ProfileBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    avatar_url: str | None
    streak_days: int
    nutrition: NutritionTargets
