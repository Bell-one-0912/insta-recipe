import json
import re
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import asc
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import GroceryItem, Recipe
from app.routers.auth import verify_passcode_header
from app.schemas import (
    AddFromRecipeRequest,
    GroceryItemCreate,
    GroceryItemRead,
    GroceryItemUpdate,
)

router = APIRouter(
    prefix="/api/grocery",
    tags=["grocery"],
    dependencies=[Depends(verify_passcode_header)],
)


def _scale_amount(amount: str, unit: str, scale: float) -> str:
    raw = amount.strip()
    if not raw:
        return unit.strip()
    if abs(scale - 1.0) < 1e-6:
        return f"{raw}{unit}".strip()

    # Handle fractions like 1/2
    frac_match = re.fullmatch(r"(\d+)\s*/\s*(\d+)", raw)
    num: float | None = None
    if frac_match:
        denom = int(frac_match.group(2))
        if denom:
            num = int(frac_match.group(1)) / denom
    else:
        try:
            num = float(raw)
        except ValueError:
            num = None

    if num is None:
        return f"{raw}{unit}".strip()

    scaled = num * scale
    formatted = str(int(scaled)) if scaled.is_integer() else f"{scaled:.1f}".rstrip("0").rstrip(".")
    return f"{formatted}{unit}".strip()


@router.get("", response_model=list[GroceryItemRead])
def list_grocery_items(db: Session = Depends(get_db)):
    rows = (
        db.query(GroceryItem)
        .order_by(asc(GroceryItem.checked), asc(GroceryItem.category), asc(GroceryItem.id))
        .all()
    )
    return [GroceryItemRead.model_validate(r) for r in rows]


@router.post("", response_model=GroceryItemRead, status_code=status.HTTP_201_CREATED)
def create_grocery_item(payload: GroceryItemCreate, db: Session = Depends(get_db)):
    row = GroceryItem(
        name=payload.name.strip(),
        amount=payload.amount.strip(),
        category=payload.category,
        added_by=payload.added_by,
        recipe_id=payload.recipe_id,
        recipe_title=payload.recipe_title.strip(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return GroceryItemRead.model_validate(row)


@router.post("/from-recipe", response_model=list[GroceryItemRead], status_code=status.HTTP_201_CREATED)
def add_grocery_from_recipe(payload: AddFromRecipeRequest, db: Session = Depends(get_db)):
    recipe = db.get(Recipe, payload.recipe_id)
    if not recipe:
        raise HTTPException(status_code=404, detail="레시피를 찾을 수 없습니다.")

    ingredients = json.loads(recipe.ingredients_json or "[]")
    selected = set(payload.selected_indices) if payload.selected_indices is not None else None

    created: list[GroceryItem] = []
    for idx, item in enumerate(ingredients):
        if selected is not None and idx not in selected:
            continue
        name = str(item.get("name", "")).strip()
        if not name:
            continue
        amount_text = _scale_amount(
            str(item.get("amount", "")),
            str(item.get("unit", "")),
            payload.servings_scale,
        )
        row = GroceryItem(
            name=name,
            amount=amount_text,
            category=str(item.get("category", "기타")),
            added_by=payload.added_by,
            recipe_id=recipe.id,
            recipe_title=recipe.title,
        )
        db.add(row)
        created.append(row)

    db.commit()
    for row in created:
        db.refresh(row)
    return [GroceryItemRead.model_validate(r) for r in created]


@router.delete("/checked", status_code=status.HTTP_200_OK)
def clear_checked_items(db: Session = Depends(get_db)):
    deleted = db.query(GroceryItem).filter(GroceryItem.checked.is_(True)).delete()
    db.commit()
    return {"deleted": deleted}


@router.patch("/{item_id}", response_model=GroceryItemRead)
def update_grocery_item(item_id: int, payload: GroceryItemUpdate, db: Session = Depends(get_db)):
    row = db.get(GroceryItem, item_id)
    if not row:
        raise HTTPException(status_code=404, detail="장보기 항목을 찾을 수 없습니다.")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return GroceryItemRead.model_validate(row)


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_grocery_item(item_id: int, db: Session = Depends(get_db)):
    row = db.get(GroceryItem, item_id)
    if not row:
        raise HTTPException(status_code=404, detail="장보기 항목을 찾을 수 없습니다.")
    db.delete(row)
    db.commit()
