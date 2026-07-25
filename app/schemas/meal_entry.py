import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MealEntryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    meal_type: str = Field(default="outro", pattern="^(pequeno-almoco|almoco|lanche|jantar|outro)$")
    calories: float = Field(ge=0, le=10000)
    protein_g: float = Field(default=0, ge=0, le=1000)
    carbs_g: float = Field(default=0, ge=0, le=1000)
    fat_g: float = Field(default=0, ge=0, le=1000)
    consumed_at: datetime | None = None


class MealEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    meal_type: str
    calories: float
    protein_g: float
    carbs_g: float
    fat_g: float
    consumed_at: datetime
