import json
import random
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import desc
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import CookLog, CoupleSettings, Recipe
from app.routers.auth import verify_passcode_header
from app.schemas import (
    CookLogCreate,
    CookLogRead,
    IngredientItem,
    RecipeCreate,
    RecipeRead,
    RecipeUpdate,
    ReelsExtractRequest,
    ReelsExtractResponse,
    StepItem,
    WantToggleRequest,
)
from app.services.gemini_parser import parse_recipe_from_text
from app.services.reels_extractor import extract_reels_metadata

router = APIRouter(
    prefix="/api/recipes",
    tags=["recipes"],
    dependencies=[Depends(verify_passcode_header)],
)


def serialize_recipe(recipe: Recipe) -> RecipeRead:
    ingredients = [IngredientItem(**item) for item in json.loads(recipe.ingredients_json or "[]")]
    steps = [StepItem(**item) for item in json.loads(recipe.steps_json or "[]")]
    tags = json.loads(recipe.tags_json or "[]")
    logs = [CookLogRead.model_validate(log) for log in recipe.cook_logs]
    cook_count = len(logs)
    avg_rating = round(sum(l.rating for l in logs) / cook_count, 1) if cook_count else None

    return RecipeRead(
        id=recipe.id,
        title=recipe.title,
        summary=recipe.summary,
        category=recipe.category,
        cook_time_minutes=recipe.cook_time_minutes,
        servings=recipe.servings,
        difficulty=recipe.difficulty,
        ingredients=ingredients,
        steps=steps,
        tags=tags,
        source_url=recipe.source_url,
        author_handle=recipe.author_handle,
        thumbnail_url=recipe.thumbnail_url,
        raw_caption=recipe.raw_caption,
        added_by=recipe.added_by,  # type: ignore[arg-type]
        want_by_a=recipe.want_by_a,
        want_by_b=recipe.want_by_b,
        is_favorite=recipe.is_favorite,
        created_at=recipe.created_at,
        updated_at=recipe.updated_at,
        cook_logs=logs,
        cook_count=cook_count,
        avg_rating=avg_rating,
    )


def _create_recipe_row(db: Session, payload: RecipeCreate) -> Recipe:
    row = Recipe(
        title=payload.title.strip(),
        summary=payload.summary.strip(),
        category=payload.category,
        cook_time_minutes=payload.cook_time_minutes,
        servings=payload.servings,
        difficulty=payload.difficulty,
        ingredients_json=json.dumps([i.model_dump() for i in payload.ingredients], ensure_ascii=False),
        steps_json=json.dumps([s.model_dump() for s in payload.steps], ensure_ascii=False),
        tags_json=json.dumps(payload.tags, ensure_ascii=False),
        source_url=payload.source_url.strip(),
        author_handle=payload.author_handle.strip(),
        thumbnail_url=payload.thumbnail_url.strip(),
        raw_caption=payload.raw_caption.strip(),
        added_by=payload.added_by,
        want_by_a=payload.added_by == "partner_a",
        want_by_b=payload.added_by == "partner_b",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("", response_model=list[RecipeRead])
def list_recipes(
    q: str = Query(default="", description="제목, 재료, 태그 검색"),
    category: str = Query(default="", description="카테고리 필터"),
    want: str = Query(default="all", description="all | both | partner_a | partner_b"),
    favorite_only: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    query = db.query(Recipe).options(selectinload(Recipe.cook_logs)).order_by(desc(Recipe.created_at))
    if category and category != "전체":
        query = query.filter(Recipe.category == category)
    if favorite_only:
        query = query.filter(Recipe.is_favorite.is_(True))
    if want == "both":
        query = query.filter(Recipe.want_by_a.is_(True), Recipe.want_by_b.is_(True))
    elif want == "partner_a":
        query = query.filter(Recipe.want_by_a.is_(True))
    elif want == "partner_b":
        query = query.filter(Recipe.want_by_b.is_(True))

    rows = query.all()
    if q.strip():
        needle = q.strip().lower()
        rows = [
            r
            for r in rows
            if needle in r.title.lower()
            or needle in r.summary.lower()
            or needle in r.ingredients_json.lower()
            or needle in r.tags_json.lower()
            or needle in r.author_handle.lower()
        ]
    return [serialize_recipe(r) for r in rows]


@router.get("/random", response_model=RecipeRead)
def pick_random_recipe(
    both_want_only: bool = Query(default=False),
    category: str = Query(default=""),
    db: Session = Depends(get_db),
):
    query = db.query(Recipe).options(selectinload(Recipe.cook_logs))
    if both_want_only:
        query = query.filter(Recipe.want_by_a.is_(True), Recipe.want_by_b.is_(True))
    if category and category != "전체":
        query = query.filter(Recipe.category == category)
    rows = query.all()
    if not rows:
        raise HTTPException(status_code=404, detail="조건에 맞는 레시피가 아직 없습니다.")
    return serialize_recipe(random.choice(rows))


@router.post("/extract", response_model=ReelsExtractResponse)
async def extract_from_reels(payload: ReelsExtractRequest, db: Session = Depends(get_db)):
    if not payload.url.strip() and not payload.caption_text.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="인스타그램 릴스 URL 또는 캡션 텍스트 중 하나 이상을 입력해 주세요.",
        )

    meta = await extract_reels_metadata(payload.url)
    combined_parts = [p for p in [payload.caption_text.strip(), meta.caption.strip()] if p]
    combined_text = "\n\n".join(combined_parts)

    if not combined_text and meta.title_hint:
        combined_text = meta.title_hint

    couple_row = db.get(CoupleSettings, 1)
    db_api_key = (couple_row.gemini_api_key or "") if couple_row else ""
    db_model = (couple_row.gemini_model or "") if couple_row else ""

    draft, used_ai, model_used, ai_note = parse_recipe_from_text(
        source_text=combined_text,
        source_url=meta.url or payload.url.strip(),
        author_handle=meta.author_handle,
        thumbnail_url=meta.thumbnail_url,
        added_by=payload.added_by,
        api_key_override=db_api_key,
        model_override=db_model,
        video_url=meta.video_url,
    )

    notes = [n for n in [meta.note, ai_note] if n]
    saved_recipe: RecipeRead | None = None
    if payload.save_immediately:
        row = _create_recipe_row(db, draft)
        saved_recipe = serialize_recipe(row)

    return ReelsExtractResponse(
        draft=draft,
        used_ai=used_ai,
        model_used=model_used,
        extraction_note=" ".join(notes),
        saved_recipe=saved_recipe,
    )


@router.post("", response_model=RecipeRead, status_code=status.HTTP_201_CREATED)
def create_recipe(payload: RecipeCreate, db: Session = Depends(get_db)):
    row = _create_recipe_row(db, payload)
    return serialize_recipe(row)


@router.get("/{recipe_id}", response_model=RecipeRead)
def get_recipe(recipe_id: int, db: Session = Depends(get_db)):
    row = (
        db.query(Recipe)
        .options(selectinload(Recipe.cook_logs))
        .filter(Recipe.id == recipe_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="레시피를 찾을 수 없습니다.")
    return serialize_recipe(row)


@router.patch("/{recipe_id}", response_model=RecipeRead)
def update_recipe(recipe_id: int, payload: RecipeUpdate, db: Session = Depends(get_db)):
    row = (
        db.query(Recipe)
        .options(selectinload(Recipe.cook_logs))
        .filter(Recipe.id == recipe_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="레시피를 찾을 수 없습니다.")

    updates = payload.model_dump(exclude_unset=True)
    if "ingredients" in updates and updates["ingredients"] is not None:
        row.ingredients_json = json.dumps(updates.pop("ingredients"), ensure_ascii=False)
    if "steps" in updates and updates["steps"] is not None:
        row.steps_json = json.dumps(updates.pop("steps"), ensure_ascii=False)
    if "tags" in updates and updates["tags"] is not None:
        row.tags_json = json.dumps(updates.pop("tags"), ensure_ascii=False)

    for key, value in updates.items():
        setattr(row, key, value)

    db.commit()
    db.refresh(row)
    return serialize_recipe(row)


@router.delete("/{recipe_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_recipe(recipe_id: int, db: Session = Depends(get_db)):
    row = db.get(Recipe, recipe_id)
    if not row:
        raise HTTPException(status_code=404, detail="레시피를 찾을 수 없습니다.")
    db.delete(row)
    db.commit()


@router.post("/{recipe_id}/want", response_model=RecipeRead)
def toggle_want_to_eat(recipe_id: int, payload: WantToggleRequest, db: Session = Depends(get_db)):
    row = (
        db.query(Recipe)
        .options(selectinload(Recipe.cook_logs))
        .filter(Recipe.id == recipe_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="레시피를 찾을 수 없습니다.")

    if payload.partner == "partner_a":
        row.want_by_a = not row.want_by_a
    else:
        row.want_by_b = not row.want_by_b

    db.commit()
    db.refresh(row)
    return serialize_recipe(row)


@router.post("/{recipe_id}/favorite", response_model=RecipeRead)
def toggle_favorite(recipe_id: int, db: Session = Depends(get_db)):
    row = (
        db.query(Recipe)
        .options(selectinload(Recipe.cook_logs))
        .filter(Recipe.id == recipe_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="레시피를 찾을 수 없습니다.")
    row.is_favorite = not row.is_favorite
    db.commit()
    db.refresh(row)
    return serialize_recipe(row)


@router.post("/{recipe_id}/cook-logs", response_model=CookLogRead, status_code=status.HTTP_201_CREATED)
def add_cook_log(recipe_id: int, payload: CookLogCreate, db: Session = Depends(get_db)):
    row = db.get(Recipe, recipe_id)
    if not row:
        raise HTTPException(status_code=404, detail="레시피를 찾을 수 없습니다.")
    log = CookLog(
        recipe_id=recipe_id,
        cooked_by=payload.cooked_by,
        rating=payload.rating,
        memo=payload.memo.strip(),
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return CookLogRead.model_validate(log)


@router.delete("/{recipe_id}/cook-logs/{log_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_cook_log(recipe_id: int, log_id: int, db: Session = Depends(get_db)):
    log = db.query(CookLog).filter(CookLog.id == log_id, CookLog.recipe_id == recipe_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="요리 후기를 찾을 수 없습니다.")
    db.delete(log)
    db.commit()
