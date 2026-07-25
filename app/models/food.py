from __future__ import annotations

from sqlalchemy import ARRAY, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPKMixin


class Food(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "foods"

    slug: Mapped[str] = mapped_column(String(120), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    # Macronutrients — per 100g, the universal reference basis
    calories_per_100g: Mapped[float] = mapped_column(Float, nullable=False)
    protein_g: Mapped[float] = mapped_column(Float, nullable=False)
    carbs_g: Mapped[float] = mapped_column(Float, nullable=False)
    fat_g: Mapped[float] = mapped_column(Float, nullable=False)
    fiber_g: Mapped[float] = mapped_column(Float, default=0, nullable=False)

    vitamins: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    minerals: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    benefits: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    drawbacks: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    tags: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)

    glycemic_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    serving_suggestion: Mapped[str] = mapped_column(String(255), nullable=False)
    image_emoji: Mapped[str] = mapped_column(String(8), default="🍽️", nullable=False)
