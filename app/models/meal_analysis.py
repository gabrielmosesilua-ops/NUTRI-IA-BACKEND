from __future__ import annotations

import uuid

from sqlalchemy import ARRAY, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPKMixin


class MealAnalysis(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "meal_analyses"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    image_path: Mapped[str] = mapped_column(String(500), nullable=False)

    identified_foods: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    calories: Mapped[float] = mapped_column(Float, nullable=False)
    protein_g: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    carbs_g: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    fat_g: Mapped[float] = mapped_column(Float, default=0, nullable=False)
    fiber_g: Mapped[float] = mapped_column(Float, default=0, nullable=False)

    nutritional_score: Mapped[str] = mapped_column(String(2), nullable=False)  # A-E
    advantages: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    disadvantages: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    ingredients: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    healthy_alternatives: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)

    # If the user confirms and logs this analysis as an actual meal, we
    # link back to the resulting MealEntry (nullable — most analyses might
    # just be browsed, not logged).
    logged_meal_entry_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("meal_entries.id", ondelete="SET NULL"), nullable=True
    )
