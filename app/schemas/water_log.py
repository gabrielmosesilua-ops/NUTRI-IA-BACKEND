from datetime import date

from pydantic import BaseModel, Field


class WaterLogAdd(BaseModel):
    """Adds (not replaces) to today's total — matches the '+250ml' tap UX."""
    amount_ml: int = Field(ge=1, le=5000)


class WaterLogRead(BaseModel):
    log_date: date
    amount_ml: int
