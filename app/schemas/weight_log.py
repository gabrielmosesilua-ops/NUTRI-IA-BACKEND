import uuid
from datetime import date

from pydantic import BaseModel, ConfigDict, Field


class WeightLogCreate(BaseModel):
    log_date: date
    weight_kg: float = Field(ge=20, le=400)
    adherence_pct: int | None = Field(default=None, ge=0, le=100)


class WeightLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    log_date: date
    weight_kg: float
    adherence_pct: int | None
