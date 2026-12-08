from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field

PartnerId = Literal["partner_a", "partner_b"]
CookedBy = Literal["partner_a", "partner_b", "both"]
MealSlot = Literal["brunch", "lunch", "dinner"]


class IngredientItem(BaseModel):
    name: str
    amount: str = ""
    unit: str = ""
    category: str = "기타"


class StepItem(BaseModel):
    step_number: int
    instruction: str
    tip: str = ""


class CookLogCreate(BaseModel):
    cooked_by: CookedBy = "both"
    rating: int = Field(default=5, ge=1, le=5)
    memo: str = ""


class CookLogRead(BaseModel):
    id: int
    recipe_id: int
    cooked_by: str
    rating: int
    memo: str
    cooked_at: datetime

    model_config = {"from_attributes": True}


class RecipeBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    summary: str = ""
    category: str = "한식"
    cook_time_minutes: int = Field(default=20, ge=1, le=600)
    servings: int = Field(default=2, ge=1, le=20)
    difficulty: str = "쉬움"
    ingredients: list[IngredientItem] = Field(default_factory=list)
    steps: list[StepItem] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    source_url: str = ""
    author_handle: str = ""
    thumbnail_url: str = ""
    raw_caption: str = ""
    added_by: PartnerId = "partner_a"


class RecipeCreate(RecipeBase):
    pass


class RecipeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    summary: str | None = None
    category: str | None = None
    cook_time_minutes: int | None = Field(default=None, ge=1, le=600)
    servings: int | None = Field(default=None, ge=1, le=20)
    difficulty: str | None = None
    ingredients: list[IngredientItem] | None = None
    steps: list[StepItem] | None = None
    tags: list[str] | None = None
    source_url: str | None = None
    author_handle: str | None = None
    thumbnail_url: str | None = None
    is_favorite: bool | None = None


class RecipeRead(RecipeBase):
    id: int
    want_by_a: bool
    want_by_b: bool
    is_favorite: bool
    created_at: datetime
    updated_at: datetime
    cook_logs: list[CookLogRead] = Field(default_factory=list)
    cook_count: int = 0
    avg_rating: float | None = None


class WantToggleRequest(BaseModel):
    partner: PartnerId


class ReelsExtractRequest(BaseModel):
    url: str = ""
    caption_text: str = ""
    added_by: PartnerId = "partner_a"
    save_immediately: bool = False


class ReelsExtractResponse(BaseModel):
    draft: RecipeCreate
    used_ai: bool
    model_used: str = ""
    extraction_note: str = ""
    saved_recipe: RecipeRead | None = None


class GroceryItemCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=150)
    amount: str = ""
    category: str = "기타"
    added_by: PartnerId = "partner_a"
    recipe_id: int | None = None
    recipe_title: str = ""


class GroceryItemUpdate(BaseModel):
    name: str | None = None
    amount: str | None = None
    category: str | None = None
    checked: bool | None = None


class GroceryItemRead(BaseModel):
    id: int
    name: str
    amount: str
    category: str
    checked: bool
    added_by: str
    recipe_id: int | None
    recipe_title: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AddFromRecipeRequest(BaseModel):
    recipe_id: int
    servings_scale: float = Field(default=1.0, gt=0.1, le=10.0)
    added_by: PartnerId = "partner_a"
    selected_indices: list[int] | None = None


class MealPlanCreate(BaseModel):
    plan_date: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    meal_slot: MealSlot = "dinner"
    recipe_id: int | None = None
    custom_title: str = ""
    assigned_by: PartnerId = "partner_a"
    note: str = ""


class MealPlanRead(BaseModel):
    id: int
    plan_date: str
    meal_slot: str
    recipe_id: int | None
    recipe_title: str = ""
    recipe_thumbnail: str = ""
    custom_title: str
    assigned_by: str
    note: str
    created_at: datetime


class CoupleSettingsRead(BaseModel):
    couple_name: str
    partner_a_name: str
    partner_a_emoji: str
    partner_b_name: str
    partner_b_emoji: str
    passcode_required: bool = False
    gemini_configured: bool = False
    gemini_key_masked: str = ""
    gemini_model: str = "gemini-4-hydrogen"


class CoupleSettingsUpdate(BaseModel):
    couple_name: str | None = Field(default=None, min_length=1, max_length=100)
    partner_a_name: str | None = Field(default=None, min_length=1, max_length=40)
    partner_a_emoji: str | None = Field(default=None, min_length=1, max_length=10)
    partner_b_name: str | None = Field(default=None, min_length=1, max_length=40)
    partner_b_emoji: str | None = Field(default=None, min_length=1, max_length=10)
    gemini_api_key: str | None = Field(default=None, max_length=200)
    gemini_model: str | None = Field(default=None, max_length=80)


class PasscodeVerifyRequest(BaseModel):
    passcode: str
