import json
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import asc
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import GroceryItem, MealPlan
from app.routers.auth import verify_passcode_header
from app.schemas import MealPlanCreate, MealPlanRead, PartnerId

router = APIRouter(
    prefix="/api/meal-plans",
    tags=["meal-plans"],
    dependencies=[Depends(verify_passcode_header)],
)


def _serialize_plan(plan: MealPlan) -> MealPlanRead:
    return MealPlanRead(
        id=plan.id,
        plan_date=plan.plan_date,
        meal_slot=plan.meal_slot,
        recipe_id=plan.recipe_id,
        recipe_title=plan.recipe.title if plan.recipe else "",
        recipe_thumbnail=plan.recipe.thumbnail_url if plan.recipe else "",
        custom_title=plan.custom_title,
        assigned_by=plan.assigned_by,
        note=plan.note,
        created_at=plan.created_at,
    )


@router.get("", response_model=list[MealPlanRead])
def list_meal_plans(
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(MealPlan).options(selectinload(MealPlan.recipe)).order_by(asc(MealPlan.plan_date), asc(MealPlan.id))
    if start_date:
        query = query.filter(MealPlan.plan_date >= start_date)
    if end_date:
        query = query.filter(MealPlan.plan_date <= end_date)
    return [_serialize_plan(p) for p in query.all()]


@router.post("", response_model=MealPlanRead, status_code=status.HTTP_201_CREATED)
def create_meal_plan(payload: MealPlanCreate, db: Session = Depends(get_db)):
    if not payload.recipe_id and not payload.custom_title.strip():
        raise HTTPException(status_code=400, detail="레시피를 선택하거나 메뉴 이름을 입력해 주세요.")

    plan = MealPlan(
        plan_date=payload.plan_date,
        meal_slot=payload.meal_slot,
        recipe_id=payload.recipe_id,
        custom_title=payload.custom_title.strip(),
        assigned_by=payload.assigned_by,
        note=payload.note.strip(),
    )
    db.add(plan)
    db.commit()
    plan = (
        db.query(MealPlan)
        .options(selectinload(MealPlan.recipe))
        .filter(MealPlan.id == plan.id)
        .first()
    )
    assert plan is not None
    return _serialize_plan(plan)


@router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_meal_plan(plan_id: int, db: Session = Depends(get_db)):
    plan = db.get(MealPlan, plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="식단 항목을 찾을 수 없습니다.")
    db.delete(plan)
    db.commit()


@router.post("/export-grocery")
def export_meal_plan_to_grocery(
    start_date: str = Query(...),
    end_date: str = Query(...),
    added_by: PartnerId = Query(default="partner_a"),
    db: Session = Depends(get_db),
):
    plans = (
        db.query(MealPlan)
        .options(selectinload(MealPlan.recipe))
        .filter(MealPlan.plan_date >= start_date, MealPlan.plan_date <= end_date)
        .all()
    )
    added_count = 0
    for plan in plans:
        if not plan.recipe:
            continue
        ingredients = json.loads(plan.recipe.ingredients_json or "[]")
        for item in ingredients:
            name = str(item.get("name", "")).strip()
            if not name:
                continue
            amount = f"{item.get('amount', '')}{item.get('unit', '')}".strip()
            db.add(
                GroceryItem(
                    name=name,
                    amount=amount,
                    category=str(item.get("category", "기타")),
                    added_by=added_by,
                    recipe_id=plan.recipe.id,
                    recipe_title=plan.recipe.title,
                )
            )
            added_count += 1
    db.commit()
    return {"added_count": added_count}
