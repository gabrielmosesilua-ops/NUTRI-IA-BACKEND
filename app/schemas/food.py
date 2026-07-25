import uuid

from pydantic import BaseModel, ConfigDict


class FoodRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    slug: str
    name: str
    category: str
    description: str
    calories_per_100g: float
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    vitamins: list[str]
    minerals: list[str]
    benefits: list[str]
    drawbacks: list[str]
    tags: list[str]
    glycemic_index: int | None
    serving_suggestion: str
    image_emoji: str


class FoodListResponse(BaseModel):
    items: list[FoodRead]
    total: int
    limit: int
    offset: int
