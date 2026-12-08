import json
import re
from google import genai
from google.genai import types

from app.config import get_settings
from app.schemas import IngredientItem, PartnerId, RecipeCreate, StepItem

CATEGORIES = ["한식", "양식", "중식", "일식", "분식·야식", "디저트", "반찬", "기타"]
INGREDIENT_CATEGORIES = ["채소·과일", "육류·해산물", "양념·소스", "유제품·달걀", "면·곡류", "기타"]

SYSTEM_PROMPT = """당신은 부부가 함께 보는 깔끔한 한국어 레시피북 편집자입니다.
인스타그램 릴스 캡션, 메모, URL 정보를 바탕으로 따라 하기 쉬운 구조화된 레시피 JSON을 추출하세요.

규칙:
1. 모든 텍스트는 자연스럽고 간결한 한국어로 작성하세요.
2. category는 반드시 다음 중 하나만 선택하세요: 한식, 양식, 중식, 일식, 분식·야식, 디저트, 반찬, 기타
3. difficulty는 반드시 다음 중 하나만 선택하세요: 쉬움, 보통, 어려움
4. 각 재료의 category는 반드시 다음 중 하나만 선택하세요: 채소·과일, 육류·해산물, 양념·소스, 유제품·달걀, 면·곡류, 기타
5. 분량(amount)은 가능하면 숫자(예: "2", "0.5", "200")로, 단위(unit)는 별도 필드(예: "큰술", "g", "개", "모")로 분리하세요.
6. 조리 단계(steps)는 실제 요리하면서 보기 좋게 한 단계씩 명확히 나누고, 릴스에 꿀팁이 있으면 tip 필드에 담으세요.
7. tags는 2~5개의 짧은 한글 태그(예: "원팬", "15분완성", "술안주", "다이어트")로 작성하세요.
8. 정보가 일부 부족해도 요리 상식에 맞게 실용적으로 보완하되, 과장하지 마세요.
"""


def _extract_with_gemini(
    source_text: str,
    source_url: str,
    author_handle: str,
    thumbnail_url: str,
    added_by: PartnerId,
    api_key: str,
) -> RecipeCreate:
    settings = get_settings()
    client = genai.Client(api_key=api_key)

    user_prompt = f"""다음 인스타그램 릴스 정보를 레시피 JSON으로 정리해 주세요.

[릴스 URL]
{source_url or '(없음)'}

[작성자]
{author_handle or '(알 수 없음)'}

[캡션 / 메모]
{source_text}

반드시 아래 JSON 스키마에 맞춰 응답하세요:
{{
  "title": "요리 이름",
  "summary": "한 줄 소개",
  "category": "한식|양식|중식|일식|분식·야식|디저트|반찬|기타",
  "cook_time_minutes": 15,
  "servings": 2,
  "difficulty": "쉬움|보통|어려움",
  "ingredients": [
    {{"name": "재료명", "amount": "2", "unit": "큰술", "category": "양념·소스"}}
  ],
  "steps": [
    {{"step_number": 1, "instruction": "조리 설명", "tip": "선택적 팁"}}
  ],
  "tags": ["태그1", "태그2"]
}}
"""

    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )

    raw_json = (response.text or "").strip()
    data = json.loads(raw_json)

    category = data.get("category", "한식")
    if category not in CATEGORIES:
        category = "기타"

    difficulty = data.get("difficulty", "쉬움")
    if difficulty not in ("쉬움", "보통", "어려움"):
        difficulty = "쉬움"

    ingredients: list[IngredientItem] = []
    for item in data.get("ingredients", []):
        ing_cat = item.get("category", "기타")
        if ing_cat not in INGREDIENT_CATEGORIES:
            ing_cat = "기타"
        ingredients.append(
            IngredientItem(
                name=str(item.get("name", "")).strip(),
                amount=str(item.get("amount", "")).strip(),
                unit=str(item.get("unit", "")).strip(),
                category=ing_cat,
            )
        )
    ingredients = [i for i in ingredients if i.name]

    steps: list[StepItem] = []
    for idx, step in enumerate(data.get("steps", []), start=1):
        instruction = str(step.get("instruction", "")).strip()
        if instruction:
            steps.append(
                StepItem(
                    step_number=int(step.get("step_number") or idx),
                    instruction=instruction,
                    tip=str(step.get("tip", "")).strip(),
                )
            )

    tags = [str(t).strip().lstrip("#") for t in data.get("tags", []) if str(t).strip()][:6]

    return RecipeCreate(
        title=str(data.get("title", "인스타 릴스 레시피")).strip() or "인스타 릴스 레시피",
        summary=str(data.get("summary", "")).strip(),
        category=category,
        cook_time_minutes=max(1, min(600, int(data.get("cook_time_minutes") or 20))),
        servings=max(1, min(20, int(data.get("servings") or 2))),
        difficulty=difficulty,
        ingredients=ingredients,
        steps=steps,
        tags=tags,
        source_url=source_url,
        author_handle=author_handle,
        thumbnail_url=thumbnail_url,
        raw_caption=source_text,
        added_by=added_by,
    )


def _guess_ingredient_category(name: str) -> str:
    if any(k in name for k in ["양파", "대파", "마늘", "고추", "버섯", "양배추", "토마토", "시금치", "당근", "감자", "애호박", "부추", "깻잎", "레몬"]):
        return "채소·과일"
    if any(k in name for k in ["삼겹", "돼지", "소고기", "닭", "새우", "베이컨", "스팸", "참치", "오징어", "차돌", "우삼겹", "두부"]):
        return "육류·해산물"
    if any(k in name for k in ["간장", "고추장", "고춧가루", "설탕", "소금", "후추", "굴소스", "참기름", "올리브유", "식초", "마요", "케첩", "버터", "된장", "물엿", "알룰로스", "미림"]):
        return "양념·소스"
    if any(k in name for k in ["달걀", "계란", "우유", "치즈", "생크림", "요거트"]):
        return "유제품·달걀"
    if any(k in name for k in ["면", "파스타", "우동", "라면", "밥", "떡", "빵", "또띠아", "소면"]):
        return "면·곡류"
    return "기타"


def _heuristic_parse(
    source_text: str,
    source_url: str,
    author_handle: str,
    thumbnail_url: str,
    added_by: PartnerId,
) -> RecipeCreate:
    """Fallback parser when GEMINI_API_KEY is not configured."""
    lines = [line.strip() for line in source_text.splitlines() if line.strip()]
    tags = [m.lstrip("#") for m in re.findall(r"#([가-힣A-Za-z0-9_]+)", source_text)][:5]

    title = "인스타 릴스 레시피"
    for line in lines:
        clean = re.sub(r"#\S+", "", line).strip(" ✨🔥🍳🍽️❤️📌[]")
        if clean and len(clean) <= 50 and not re.match(r"^(재료|만드는\s*법|레시피|조리\s*순서)", clean):
            title = clean
            break

    ingredients: list[IngredientItem] = []
    steps: list[StepItem] = []
    mode = "none"

    for line in lines:
        if re.search(r"(재료|양념|준비물)", line) and len(line) < 25:
            mode = "ingredients"
            continue
        if re.search(r"(만드는\s*법|조리\s*순서|레시피|순서|방법)", line) and len(line) < 25:
            mode = "steps"
            continue
        if line.startswith("#"):
            continue

        step_match = re.match(r"^(\d+)[.)\]]\s*(.+)$", line)
        if step_match:
            steps.append(StepItem(step_number=len(steps) + 1, instruction=step_match.group(2).strip()))
            continue

        if mode == "ingredients" or re.match(r"^[-•·*✅]\s*", line):
            clean_ing = re.sub(r"^[-•·*✅]\s*", "", line).strip()
            if not clean_ing:
                continue
            m = re.match(r"^([가-힣A-Za-z0-9\s]+?)\s+([\d./~]+)\s*([가-힣A-Za-z]+)?$", clean_ing)
            if m:
                ing_name = m.group(1).strip()
                ingredients.append(
                    IngredientItem(
                        name=ing_name,
                        amount=m.group(2).strip(),
                        unit=(m.group(3) or "").strip(),
                        category=_guess_ingredient_category(ing_name),
                    )
                )
            else:
                ingredients.append(
                    IngredientItem(
                        name=clean_ing[:60],
                        category=_guess_ingredient_category(clean_ing),
                    )
                )
        elif mode == "steps":
            steps.append(StepItem(step_number=len(steps) + 1, instruction=line))

    if not ingredients:
        ingredients = [
            IngredientItem(name="메인 재료 (릴스 확인 후 수정)", amount="1", unit="인분", category="기타"),
        ]
    if not steps:
        steps = [
            StepItem(
                step_number=1,
                instruction=source_text[:280].strip() or "릴스 영상을 보며 조리 순서를 입력해 주세요.",
            )
        ]

    category = "한식"
    joined = source_text.lower()
    if any(k in joined for k in ["파스타", "스테이크", "리조또", "오일", "크림", "샐러드", "토스트"]):
        category = "양식"
    elif any(k in joined for k in ["우동", "덮밥", "오야코동", "가츠", "소바", "텐동", "라멘"]):
        category = "일식"
    elif any(k in joined for k in ["마라", "짜장", "짬뽕", "볶음밥", "깐풍", "마파"]):
        category = "중식"
    elif any(k in joined for k in ["떡볶이", "라면", "김밥", "야식", "토스트", "주먹밥"]):
        category = "분식·야식"
    elif any(k in joined for k in ["케이크", "쿠키", "브라우니", "티라미수", "디저트", "팬케이크"]):
        category = "디저트"

    return RecipeCreate(
        title=title,
        summary="릴스 캡션에서 자동으로 정리된 초안입니다. 필요에 따라 자유롭게 수정해 보세요.",
        category=category,
        cook_time_minutes=15,
        servings=2,
        difficulty="쉬움",
        ingredients=ingredients,
        steps=steps,
        tags=tags or ["인스타레시피", "집밥"],
        source_url=source_url,
        author_handle=author_handle,
        thumbnail_url=thumbnail_url,
        raw_caption=source_text,
        added_by=added_by,
    )


def parse_recipe_from_text(
    source_text: str,
    source_url: str,
    author_handle: str,
    thumbnail_url: str,
    added_by: PartnerId,
    api_key_override: str = "",
) -> tuple[RecipeCreate, bool, str]:
    settings = get_settings()
    effective_key = api_key_override.strip() or settings.gemini_api_key.strip()
    if effective_key:
        try:
            recipe = _extract_with_gemini(
                source_text=source_text,
                source_url=source_url,
                author_handle=author_handle,
                thumbnail_url=thumbnail_url,
                added_by=added_by,
                api_key=effective_key,
            )
            return recipe, True, f"Gemini ({settings.gemini_model})로 레시피를 정리했습니다."
        except Exception as exc:
            fallback = _heuristic_parse(source_text, source_url, author_handle, thumbnail_url, added_by)
            return fallback, False, f"Gemini 호출 중 오류가 발생해 기본 파서로 정리했습니다: {exc}"

    fallback = _heuristic_parse(source_text, source_url, author_handle, thumbnail_url, added_by)
    return fallback, False, "우측 상단 ⚙️ 설정에서 Gemini API 키를 입력하면 AI 자동 추출이 바로 활성화됩니다."
