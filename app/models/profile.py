from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ARRAY, Enum, Float, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDPKMixin
from app.models.enums import ActivityLevel, Budget, Goal, Sex

if TYPE_CHECKING:
    from app.models.user import User


class Profile(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    # Identity
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    sex: Mapped[Sex] = mapped_column(Enum(Sex, name="sex_enum"), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)

    # Body
    height_cm: Mapped[float] = mapped_column(Float, nullable=False)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    desired_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Goals / routine
    goal: Mapped[Goal] = mapped_column(Enum(Goal, name="goal_enum"), nullable=False)
    activity_level: Mapped[ActivityLevel] = mapped_column(
        Enum(ActivityLevel, name="activity_level_enum"), nullable=False
    )
    budget: Mapped[Budget] = mapped_column(Enum(Budget, name="budget_enum"), nullable=False)

    # Health / preferences
    allergies: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    diseases: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)
    favorite_foods: Mapped[list[str]] = mapped_column(ARRAY(String), default=list, nullable=False)

    # Locale
    language: Mapped[str] = mapped_column(String(10), default="pt-AO", nullable=False)
    country: Mapped[str] = mapped_column(String(100), default="Angola", nullable=False)
    city: Mapped[str | None] = mapped_column(String(100), nullable=True)

    user: Mapped["User"] = relationship(back_populates="profile")

    # --- Computed nutrition (not persisted — always derived from live body data) ---
    @property
    def bmi(self) -> float:
        """Índice de Massa Corporal = peso(kg) / altura(m)²"""
        height_m = self.height_cm / 100
        return round(self.weight_kg / (height_m**2), 1)

    @property
    def bmr(self) -> float:
        """Taxa Metabólica Basal — fórmula de Mifflin-St Jeor."""
        base = 10 * self.weight_kg + 6.25 * self.height_cm - 5 * self.age
        if self.sex == Sex.masculino:
            return round(base + 5, 0)
        if self.sex == Sex.feminino:
            return round(base - 161, 0)
        return round(base - 78, 0)  # midpoint for "outro"

    @property
    def activity_factor(self) -> float:
        return {
            ActivityLevel.sedentario: 1.2,
            ActivityLevel.moderado: 1.55,
            ActivityLevel.atleta: 1.75,
        }[self.activity_level]

    @property
    def daily_calories_goal(self) -> int:
        """TDEE ajustado ao objetivo (superávit/défice de ~15%)."""
        tdee = self.bmr * self.activity_factor
        if self.goal == Goal.ganhar_massa:
            tdee *= 1.15
        elif self.goal == Goal.emagrecer:
            tdee *= 0.85
        return round(tdee)

    @property
    def macro_targets_g(self) -> dict[str, int]:
        """Divide as calorias-alvo em proteína/carbo/gordura conforme o objetivo."""
        calories = self.daily_calories_goal
        if self.goal == Goal.ganhar_massa:
            protein_pct, carbs_pct, fat_pct = 0.30, 0.45, 0.25
        elif self.goal == Goal.emagrecer:
            protein_pct, carbs_pct, fat_pct = 0.35, 0.35, 0.30
        else:
            protein_pct, carbs_pct, fat_pct = 0.25, 0.45, 0.30
        return {
            "protein_g": round(calories * protein_pct / 4),
            "carbs_g": round(calories * carbs_pct / 4),
            "fat_g": round(calories * fat_pct / 9),
        }
