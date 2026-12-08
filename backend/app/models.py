from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CoupleSettings(Base):
    __tablename__ = "couple_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    couple_name: Mapped[str] = mapped_column(String(100), default="우리 집 레시피북")
    partner_a_name: Mapped[str] = mapped_column(String(40), default="남편")
    partner_a_emoji: Mapped[str] = mapped_column(String(10), default="🧑‍🍳")
    partner_b_name: Mapped[str] = mapped_column(String(40), default="아내")
    partner_b_emoji: Mapped[str] = mapped_column(String(10), default="👩‍🍳")
    gemini_api_key: Mapped[str] = mapped_column(String(200), default="")
    gemini_model: Mapped[str] = mapped_column(String(80), default="gemini-4-hydrogen")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)


class Recipe(Base):
    __tablename__ = "recipes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    summary: Mapped[str] = mapped_column(Text, default="")
    category: Mapped[str] = mapped_column(String(50), default="한식", index=True)
    cook_time_minutes: Mapped[int] = mapped_column(Integer, default=20)
    servings: Mapped[int] = mapped_column(Integer, default=2)
    difficulty: Mapped[str] = mapped_column(String(20), default="쉬움")

    ingredients_json: Mapped[str] = mapped_column(Text, default="[]")
    steps_json: Mapped[str] = mapped_column(Text, default="[]")
    tags_json: Mapped[str] = mapped_column(Text, default="[]")

    source_url: Mapped[str] = mapped_column(String(500), default="")
    author_handle: Mapped[str] = mapped_column(String(100), default="")
    thumbnail_url: Mapped[str] = mapped_column(String(1000), default="")
    raw_caption: Mapped[str] = mapped_column(Text, default="")

    added_by: Mapped[str] = mapped_column(String(20), default="partner_a")
    want_by_a: Mapped[bool] = mapped_column(Boolean, default=False)
    want_by_b: Mapped[bool] = mapped_column(Boolean, default=False)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow)

    cook_logs: Mapped[list["CookLog"]] = relationship(
        "CookLog",
        back_populates="recipe",
        cascade="all, delete-orphan",
        order_by="desc(CookLog.cooked_at)",
    )


class CookLog(Base):
    __tablename__ = "cook_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    recipe_id: Mapped[int] = mapped_column(Integer, ForeignKey("recipes.id", ondelete="CASCADE"), index=True)
    cooked_by: Mapped[str] = mapped_column(String(20), default="both")
    rating: Mapped[int] = mapped_column(Integer, default=5)
    memo: Mapped[str] = mapped_column(Text, default="")
    cooked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    recipe: Mapped[Recipe] = relationship("Recipe", back_populates="cook_logs")


class MealPlan(Base):
    __tablename__ = "meal_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    plan_date: Mapped[str] = mapped_column(String(10), index=True)  # YYYY-MM-DD
    meal_slot: Mapped[str] = mapped_column(String(20), default="dinner")  # lunch | dinner | brunch
    recipe_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("recipes.id", ondelete="SET NULL"), nullable=True)
    custom_title: Mapped[str] = mapped_column(String(200), default="")
    assigned_by: Mapped[str] = mapped_column(String(20), default="partner_a")
    note: Mapped[str] = mapped_column(String(300), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    recipe: Mapped[Recipe | None] = relationship("Recipe")


class GroceryItem(Base):
    __tablename__ = "grocery_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    amount: Mapped[str] = mapped_column(String(80), default="")
    category: Mapped[str] = mapped_column(String(40), default="기타")
    checked: Mapped[bool] = mapped_column(Boolean, default=False)
    added_by: Mapped[str] = mapped_column(String(20), default="partner_a")
    recipe_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("recipes.id", ondelete="SET NULL"), nullable=True)
    recipe_title: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
