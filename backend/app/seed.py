import json
from sqlalchemy.orm import Session

from app.models import CoupleSettings, Recipe

SAMPLE_RECIPES = [
    {
        "title": "10분 원팬 대패삼겹 숙주볶음",
        "summary": "퇴근 후 10분 만에 뚝딱 만드는 바삭·아삭 밥도둑 술안주",
        "category": "한식",
        "cook_time_minutes": 10,
        "servings": 2,
        "difficulty": "쉬움",
        "ingredients": [
            {"name": "대패삼겹살", "amount": "250", "unit": "g", "category": "육류·해산물"},
            {"name": "숙주나물", "amount": "200", "unit": "g", "category": "채소·과일"},
            {"name": "대파", "amount": "0.5", "unit": "대", "category": "채소·과일"},
            {"name": "다진 마늘", "amount": "1", "unit": "큰술", "category": "채소·과일"},
            {"name": "굴소스", "amount": "1.5", "unit": "큰술", "category": "양념·소스"},
            {"name": "진간장", "amount": "1", "unit": "큰술", "category": "양념·소스"},
            {"name": "후추", "amount": "0.5", "unit": "작은술", "category": "양념·소스"},
        ],
        "steps": [
            {"step_number": 1, "instruction": "달군 팬에 대패삼겹살과 다진 마늘을 넣고 노릇하게 구워줍니다.", "tip": "기름이 너무 많이 나오면 키친타월로 살짝 닦아내세요."},
            {"step_number": 2, "instruction": "고기가 익으면 팬 가장자리에 진간장을 둘러 불향을 입히고 굴소스를 넣습니다.", "tip": ""},
            {"step_number": 3, "instruction": "씻어둔 숙주와 송송 썬 대파를 올리고 센 불에서 1분간 빠르게 볶아 완성합니다.", "tip": "숙주는 숨이 살짝 죽기 직전에 불을 꺼야 아삭해요!"},
        ],
        "tags": ["10분완성", "원팬", "퇴근요리", "술안주"],
        "source_url": "https://www.instagram.com/reel/sample_pork_bean_sprouts/",
        "author_handle": "@homecook_couple",
        "added_by": "partner_a",
        "want_by_a": True,
        "want_by_b": True,
        "is_favorite": True,
    },
    {
        "title": "명란 버터 크림 우동",
        "summary": "우유와 명란젓만으로 꾸덕하고 고소하게 즐기는 주말 브런치",
        "category": "일식",
        "cook_time_minutes": 15,
        "servings": 2,
        "difficulty": "쉬움",
        "ingredients": [
            {"name": "우동 사리", "amount": "2", "unit": "개", "category": "면·곡류"},
            {"name": "명란젓", "amount": "2", "unit": "덩이", "category": "육류·해산물"},
            {"name": "우유", "amount": "300", "unit": "ml", "category": "유제품·달걀"},
            {"name": "버터", "amount": "20", "unit": "g", "category": "양념·소스"},
            {"name": "다진 마늘", "amount": "1", "unit": "큰술", "category": "채소·과일"},
            {"name": "체다치즈", "amount": "1", "unit": "장", "category": "유제품·달걀"},
            {"name": "김가루", "amount": "1", "unit": "줌", "category": "기타"},
        ],
        "steps": [
            {"step_number": 1, "instruction": "명란젓은 껍질을 갈라 알만 긁어내고, 우동 사리는 끓는 물에 1분만 풀어 건집니다.", "tip": ""},
            {"step_number": 2, "instruction": "팬에 버터를 녹이고 다진 마늘을 약불에서 향이 올라올 때까지 볶습니다.", "tip": "마늘이 타지 않게 약불을 유지하세요."},
            {"step_number": 3, "instruction": "우유와 체다치즈를 넣고 끓어오르면 우동 사리와 명란 절반을 넣어 꾸덕하게 졸입니다.", "tip": ""},
            {"step_number": 4, "instruction": "그릇에 담고 남은 명란과 김가루, 쪽파를 올려 마무리합니다.", "tip": "노른자 하나 톡 올리면 레스토랑 비주얼!"},
        ],
        "tags": ["주말브런치", "면요리", "꾸덕크림"],
        "source_url": "https://www.instagram.com/reel/sample_mentaiko_udon/",
        "author_handle": "@sunday_noodle",
        "added_by": "partner_b",
        "want_by_a": True,
        "want_by_b": True,
        "is_favorite": False,
    },
    {
        "title": "양배추 참치 계란전 (밀가루 NO)",
        "summary": "밀가루 없이 양배추와 계란으로 바삭하게 구운 가벼운 저녁",
        "category": "분식·야식",
        "cook_time_minutes": 12,
        "servings": 2,
        "difficulty": "쉬움",
        "ingredients": [
            {"name": "양배추", "amount": "200", "unit": "g", "category": "채소·과일"},
            {"name": "계란", "amount": "3", "unit": "개", "category": "유제품·달걀"},
            {"name": "참치캔", "amount": "1", "unit": "캔", "category": "육류·해산물"},
            {"name": "굴소스", "amount": "0.5", "unit": "큰술", "category": "양념·소스"},
            {"name": "스리라차 마요", "amount": "2", "unit": "큰술", "category": "양념·소스"},
        ],
        "steps": [
            {"step_number": 1, "instruction": "양배추를 가늘게 채 썰고, 기름 뺀 참치·계란·굴소스를 볼에 모두 섞습니다.", "tip": ""},
            {"step_number": 2, "instruction": "기름을 두른 팬에 반죽을 동그랗게 펴서 중약불로 뚜껑을 덮고 4분간 굽습니다.", "tip": "접시를 이용해 뒤집으면 찢어지지 않아요."},
            {"step_number": 3, "instruction": "뒤집어서 3분 더 노릇하게 굽고 스리라차 마요를 뿌려 완성합니다.", "tip": ""},
        ],
        "tags": ["다이어트", "가벼운저녁", "노밀가루"],
        "source_url": "https://www.instagram.com/reel/sample_cabbage_pancake/",
        "author_handle": "@light_table_kr",
        "added_by": "partner_b",
        "want_by_a": False,
        "want_by_b": True,
        "is_favorite": False,
    },
]


def seed_initial_data(db: Session) -> None:
    if not db.get(CoupleSettings, 1):
        db.add(CoupleSettings(id=1))
        db.commit()

    if db.query(Recipe).count() == 0:
        for item in SAMPLE_RECIPES:
            db.add(
                Recipe(
                    title=item["title"],
                    summary=item["summary"],
                    category=item["category"],
                    cook_time_minutes=item["cook_time_minutes"],
                    servings=item["servings"],
                    difficulty=item["difficulty"],
                    ingredients_json=json.dumps(item["ingredients"], ensure_ascii=False),
                    steps_json=json.dumps(item["steps"], ensure_ascii=False),
                    tags_json=json.dumps(item["tags"], ensure_ascii=False),
                    source_url=item["source_url"],
                    author_handle=item["author_handle"],
                    added_by=item["added_by"],
                    want_by_a=item["want_by_a"],
                    want_by_b=item["want_by_b"],
                    is_favorite=item["is_favorite"],
                )
            )
        db.commit()
