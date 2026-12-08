import json
import re
import httpx
from google import genai
from google.genai import types

from app.config import get_settings
from app.schemas import IngredientItem, PartnerId, RecipeCreate, StepItem

CATEGORIES = ["한식", "양식", "중식", "일식", "분식·야식", "디저트", "반찬", "기타"]
INGREDIENT_CATEGORIES = ["채소·과일", "육류·해산물", "양념·소스", "유제품·달걀", "면·곡류", "기타"]
FALLBACK_MODELS = ["gemini-4-hydrogen", "gemini-3.6-flash"]
MAX_VIDEO_BYTES = 18 * 1024 * 1024  # 18 MB inline limit for multimodal video fallback

SYSTEM_PROMPT = """당신은 부부가 함께 보는 깔끔한 한국어 레시피북 전문 편집자입니다.
인스타그램 릴스의 캡션(및 필요 시 영상)에서 핵심 요리 정보를 추출하여, 요리할 때 바로 보고 따라 할 수 있는 구조화된 JSON으로 정리하세요.

[매우 중요한 규칙]
1. 요리 제목(title) 작성 규칙:
   - 절대 릴스 첫 줄의 어그로/감탄사/홍보 문구(예: "남편이 기절한!!", "저장 필수🔥", "다이어트 끝판왕", "이거 하나로 끝", "초간단 레시피")를 그대로 제목으로 쓰지 마세요!
   - 레시피북 목록에서 다른 요리와 명확히 구분되도록 `[핵심 특징/주재료] + [정확한 요리명]` 형태로 간결하게 지으세요 (6~22자 권장, 이모지·느낌표 금지).
   - 좋은 예: "대패삼겹 숙주볶음", "노밀가루 양배추 참치전", "원팬 명란 버터 우동", "차돌박이 된장찌개"
   - 릴스의 매력 포인트나 소개 문구는 반드시 `summary`(한 줄 요약)에 담으세요.

2. 조리 순서(steps) 작성 규칙:
   - 절대 캡션 원문을 한 덩어리로 통째로 복사·붙여넣기 하지 마세요!
   - 캡션에 줄바꿈이 없거나 한 문단으로 이어져 있더라도, 실제 요리 동작 단위(재료 손질 → 볶기/굽기 → 양념 넣기 → 마무리)로 **최소 2단계 이상, 보통 3~7단계의 독립된 step**으로 명확하게 쪼개세요.
   - 각 `instruction`은 요리 중 한눈에 읽히는 자연스러운 한국어 문장 1~2개로 정리하고, 해시태그(#...), "댓글에 레시피", "팔로우/저장 부탁해요", 계정 홍보 문구는 완전히 제거하세요.
   - 릴스에 나온 불 조절·식감·대체 재료 꿀팁은 해당 단계의 `tip` 필드에 담으세요.

3. 재료(ingredients) 작성 규칙:
   - 모든 재료를 빠짐없이 추출하고, 분량(amount)은 가능하면 숫자(예: "2", "0.5", "200")로, 단위(unit)는 별도 필드(예: "큰술", "g", "개", "모")로 분리하세요.
   - 각 재료의 category는 반드시 다음 중 하나만 선택하세요: 채소·과일, 육류·해산물, 양념·소스, 유제품·달걀, 면·곡류, 기타

4. 분류 규칙:
   - category: 한식, 양식, 중식, 일식, 분식·야식, 디저트, 반찬, 기타 중 하나
   - difficulty: 쉬움, 보통, 어려움 중 하나
   - tags: 2~5개의 짧은 한글 태그 (# 제외, 예: "원팬", "15분완성", "술안주")
"""


def _needs_video_analysis(caption_text: str) -> bool:
    """Return True if caption has too little recipe content (e.g. recipe is only in video overlays/audio)."""
    stripped = re.sub(r"#\S+", "", caption_text or "").strip()
    stripped = re.sub(r"https?://\S+", "", stripped).strip()
    if len(stripped) < 45:
        return True
    recipe_hints = ["재료", "양념", "큰술", "작은술", "스푼", "g", "ml", "개", "볶", "끓", "굽", "넣", "썰", "전자레인지", "에어프라이어"]
    hits = sum(1 for h in recipe_hints if h in stripped)
    return hits < 2 and len(stripped) < 120


def _download_video_bytes(video_url: str) -> bytes | None:
    if not video_url:
        return None
    try:
        with httpx.Client(follow_redirects=True, timeout=12.0) as client:
            with client.stream("GET", video_url) as resp:
                if resp.status_code != 200:
                    return None
                chunks: list[bytes] = []
                total = 0
                for chunk in resp.iter_bytes(65536):
                    total += len(chunk)
                    if total > MAX_VIDEO_BYTES:
                        return None
                    chunks.append(chunk)
                return b"".join(chunks) if chunks else None
    except Exception:
        return None


def _clean_title(raw_title: str) -> str:
    t = re.sub(r"#\S+", "", raw_title or "")
    t = re.sub(r"[🔥✨❤️😍👍🙌🍽️🍳📌👇👉✔️✅]+", "", t)
    t = re.sub(r"[!！?？]{2,}", "", t).strip(" []()\"'·-•")
    return t[:60] if t else "인스타 릴스 레시피"


def _extract_with_gemini(
    source_text: str,
    source_url: str,
    author_handle: str,
    thumbnail_url: str,
    added_by: PartnerId,
    api_key: str,
    model_name: str,
    video_bytes: bytes | None = None,
) -> RecipeCreate:
    client = genai.Client(api_key=api_key)

    user_prompt = f"""다음 인스타그램 릴스 정보를 부부 레시피북 JSON으로 정리해 주세요.

[릴스 URL]
{source_url or '(없음)'}

[작성자]
{author_handle or '(알 수 없음)'}

[캡션 / 메모]
{source_text or '(캡션 없음 — 첨부된 영상을 보고 요리명, 재료, 조리 순서를 추출해 주세요)'}

반드시 아래 JSON 스키마에 맞춰 응답하세요:
{{
  "title": "명확하고 구분되는 요리 이름 (릴스 첫 줄 어그로 문구 금지)",
  "summary": "한 줄 소개",
  "category": "한식|양식|중식|일식|분식·야식|디저트|반찬|기타",
  "cook_time_minutes": 15,
  "servings": 2,
  "difficulty": "쉬움|보통|어려움",
  "ingredients": [
    {{"name": "재료명", "amount": "2", "unit": "큰술", "category": "양념·소스"}}
  ],
  "steps": [
    {{"step_number": 1, "instruction": "첫 번째 조리 동작", "tip": "선택적 팁"}},
    {{"step_number": 2, "instruction": "두 번째 조리 동작", "tip": ""}}
  ],
  "tags": ["태그1", "태그2"]
}}
"""

    contents: list | str
    if video_bytes:
        contents = [
            types.Part.from_bytes(data=video_bytes, mime_type="video/mp4"),
            user_prompt,
        ]
    else:
        contents = user_prompt

    response = client.models.generate_content(
        model=model_name,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            temperature=0.2,
        ),
    )

    raw_json = (response.text or "").strip()
    if raw_json.startswith("```"):
        raw_json = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_json, flags=re.S).strip()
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
                    step_number=idx,
                    instruction=instruction,
                    tip=str(step.get("tip", "")).strip(),
                )
            )

    tags = [str(t).strip().lstrip("#") for t in data.get("tags", []) if str(t).strip()][:6]

    return RecipeCreate(
        title=_clean_title(str(data.get("title", "인스타 릴스 레시피"))),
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


_DISH_SUFFIXES = (
    "볶음", "찌개", "국", "탕", "전", "구이", "조림", "무침", "덮밥", "볶음밥", "비빔밥",
    "파스타", "우동", "라면", "국수", "소면", "떡볶이", "샐러드", "토스트", "샌드위치",
    "스테이크", "리조또", "카레", "김밥", "주먹밥", "계란말이", "계란찜", "수프", "스프",
)
_CLICKBAIT_PATTERNS = re.compile(
    r"(저장\s*필수|팔로우|댓글|기절|미쳤|난리|끝판왕|무조건|꼭\s*만들어|레시피\s*공유|오늘\s*저녁)",
    re.IGNORECASE,
)


def _pick_heuristic_title(lines: list[str], tags: list[str]) -> str:
    # Prefer a clean line that contains an actual dish name rather than a clickbait hook
    for line in lines:
        clean = _clean_title(line)
        if not clean or len(clean) > 36:
            continue
        if re.match(r"^(재료|양념|만드는\s*법|레시피|조리\s*순서|준비물)", clean):
            continue
        if any(suffix in clean for suffix in _DISH_SUFFIXES) and not _CLICKBAIT_PATTERNS.search(clean):
            return clean

    for tag in tags:
        if any(suffix in tag for suffix in _DISH_SUFFIXES) and len(tag) <= 20:
            return tag

    for line in lines:
        clean = _clean_title(line)
        if clean and len(clean) <= 36 and not re.match(r"^(재료|양념|만드는\s*법|레시피|조리\s*순서)", clean):
            return clean
    return "인스타 릴스 레시피"


def _heuristic_parse(
    source_text: str,
    source_url: str,
    author_handle: str,
    thumbnail_url: str,
    added_by: PartnerId,
) -> RecipeCreate:
    """Fallback parser when GEMINI_API_KEY is not configured or API fails."""
    # Expand inline numbered steps like "1. ... 2. ..." or "① ... ② ..." into separate lines
    normalized = re.sub(r"\s+(?=(?:\d+[.)\]]|[①②③④⑤⑥⑦⑧⑨⑩])\s*)", "\n", source_text or "")
    lines = [line.strip() for line in normalized.splitlines() if line.strip()]
    tags = [m.lstrip("#") for m in re.findall(r"#([가-힣A-Za-z0-9_]+)", source_text or "")][:5]

    title = _pick_heuristic_title(lines, tags)

    ingredients: list[IngredientItem] = []
    steps: list[StepItem] = []
    mode = "none"

    for line in lines:
        if line.startswith("#") or _CLICKBAIT_PATTERNS.search(line) and len(line) < 40 and mode == "none":
            continue
        if re.search(r"(재료|양념|준비물)", line) and len(line) < 25:
            mode = "ingredients"
            continue
        if re.search(r"(만드는\s*법|조리\s*순서|조리\s*방법|레시피|순서|방법)", line) and len(line) < 25:
            mode = "steps"
            continue

        step_match = re.match(r"^(?:\d+[.)\]]|[①②③④⑤⑥⑦⑧⑨⑩])\s*(.+)$", line)
        if step_match:
            steps.append(StepItem(step_number=len(steps) + 1, instruction=step_match.group(1).strip()))
            continue

        if mode == "ingredients" or re.match(r"^[-•·*✅☑️▪️]\s*", line):
            clean_ing = re.sub(r"^[-•·*✅☑️▪️]\s*", "", line).strip()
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
        # Split remaining non-hashtag prose into clean sentences instead of dumping raw caption blob
        prose = re.sub(r"#\S+", "", source_text or "").strip()
        sentences = [s.strip() for s in re.split(r"(?:\n+|(?<=[.!?다요])\s+)", prose) if len(s.strip()) >= 6]
        for idx, sent in enumerate(sentences[:6], start=1):
            steps.append(StepItem(step_number=idx, instruction=sent))
        if not steps:
            steps = [StepItem(step_number=1, instruction="릴스 영상을 보며 조리 순서를 입력해 주세요.")]

    category = "한식"
    joined = (source_text or "").lower()
    if any(k in joined for k in ["파스타", "스테이크", "리조또", "오일", "크림", "샐러드", "토스트"]):
        category = "양식"
    elif any(k in joined for k in ["우동", "덮밥", "오야코동", "가츠", "소바", "텐동", "라멘"]):
        category = "일식"
    elif any(k in joined for k in ["마라", "짜장", "짬뽕", "볶음밥", "깐풍", "마파"]):
        category = "중식"
    elif any(k in joined for k in ["떡볶이", "라면", "김밥", "야식", "주먹밥"]):
        category = "분식·야식"
    elif any(k in joined for k in ["케이크", "쿠키", "브라우니", "티라미수", "디저트", "팬케이크"]):
        category = "디저트"

    return RecipeCreate(
        title=title,
        summary="기본 파서로 정리된 초안입니다. Gemini API 키를 연결하면 훨씬 정확하게 정리됩니다.",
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
    model_override: str = "",
    video_url: str = "",
) -> tuple[RecipeCreate, bool, str, str]:
    """Return (RecipeCreate, used_ai, model_used, note)."""
    settings = get_settings()
    effective_key = api_key_override.strip() or settings.gemini_api_key.strip()
    preferred_model = model_override.strip() or settings.gemini_model.strip() or "gemini-4-hydrogen"

    if effective_key:
        video_bytes: bytes | None = None
        used_video = False
        if video_url and _needs_video_analysis(source_text):
            video_bytes = _download_video_bytes(video_url)
            used_video = video_bytes is not None

        candidate_models = [preferred_model] + [m for m in FALLBACK_MODELS if m != preferred_model]
        last_error: Exception | None = None

        for model_name in candidate_models:
            try:
                recipe = _extract_with_gemini(
                    source_text=source_text,
                    source_url=source_url,
                    author_handle=author_handle,
                    thumbnail_url=thumbnail_url,
                    added_by=added_by,
                    api_key=effective_key,
                    model_name=model_name,
                    video_bytes=video_bytes,
                )
                extra = " (영상 분석 포함)" if used_video else ""
                return recipe, True, model_name, f"Gemini ({model_name})로 레시피를 정리했습니다.{extra}"
            except Exception as exc:
                last_error = exc
                continue

        fallback = _heuristic_parse(source_text, source_url, author_handle, thumbnail_url, added_by)
        return fallback, False, "", f"Gemini 호출 오류로 기본 파서로 정리했습니다: {last_error}"

    fallback = _heuristic_parse(source_text, source_url, author_handle, thumbnail_url, added_by)
    return fallback, False, "", "우측 상단 ⚙️ 설정에서 Gemini API 키를 입력하면 Gemini 4 Hydrogen으로 자동 정리됩니다."
