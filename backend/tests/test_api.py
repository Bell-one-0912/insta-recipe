from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import create_app


def _make_client() -> TestClient:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    app = create_app()

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_health_and_couple_settings():
    client = _make_client()
    assert client.get("/api/health").status_code == 200

    res = client.get("/api/couple/settings")
    assert res.status_code == 200
    data = res.json()
    assert data["partner_a_name"] == "남편"
    assert data["partner_b_name"] == "아내"

    upd = client.patch("/api/couple/settings", json={"couple_name": "민수♥지영 레시피북"})
    assert upd.status_code == 200
    assert upd.json()["couple_name"] == "민수♥지영 레시피북"


def test_recipe_extract_and_crud_and_want_toggle():
    client = _make_client()

    extract_res = client.post(
        "/api/recipes/extract",
        json={
            "caption_text": (
                "초간단 간장계란밥\n"
                "재료\n"
                "- 계란 2개\n"
                "- 진간장 1큰술\n"
                "- 참기름 1큰술\n"
                "만드는 법\n"
                "1. 계란 반숙 프라이를 굽는다.\n"
                "2. 따뜻한 밥 위에 올리고 간장, 참기름을 두른다.\n"
                "#5분요리 #자취요리"
            ),
            "added_by": "partner_a",
            "save_immediately": True,
        },
    )
    assert extract_res.status_code == 200
    body = extract_res.json()
    assert body["saved_recipe"] is not None
    recipe_id = body["saved_recipe"]["id"]
    assert body["saved_recipe"]["title"] == "초간단 간장계란밥"
    assert len(body["saved_recipe"]["ingredients"]) >= 3
    assert len(body["saved_recipe"]["steps"]) == 2
    assert body["saved_recipe"]["want_by_a"] is True
    assert body["saved_recipe"]["want_by_b"] is False

    # Partner B also wants to eat it -> both want!
    toggle = client.post(f"/api/recipes/{recipe_id}/want", json={"partner": "partner_b"})
    assert toggle.status_code == 200
    assert toggle.json()["want_by_b"] is True

    both_list = client.get("/api/recipes", params={"want": "both"})
    assert both_list.status_code == 200
    assert len(both_list.json()) == 1

    # Add a cook log
    log_res = client.post(
        f"/api/recipes/{recipe_id}/cook-logs",
        json={"cooked_by": "both", "rating": 5, "memo": "버터 한 조각 추가하니 더 맛있음!"},
    )
    assert log_res.status_code == 201

    detail = client.get(f"/api/recipes/{recipe_id}").json()
    assert detail["cook_count"] == 1
    assert detail["avg_rating"] == 5.0


def test_grocery_and_meal_plan_flow():
    client = _make_client()

    create_res = client.post(
        "/api/recipes",
        json={
            "title": "토마토 계란 볶음",
            "category": "중식",
            "cook_time_minutes": 10,
            "servings": 2,
            "difficulty": "쉬움",
            "ingredients": [
                {"name": "토마토", "amount": "2", "unit": "개", "category": "채소·과일"},
                {"name": "계란", "amount": "3", "unit": "개", "category": "유제품·달걀"},
            ],
            "steps": [{"step_number": 1, "instruction": "볶는다", "tip": ""}],
            "added_by": "partner_b",
        },
    )
    assert create_res.status_code == 201
    recipe_id = create_res.json()["id"]

    # Add scaled ingredients (2x) to grocery
    g_res = client.post(
        "/api/grocery/from-recipe",
        json={"recipe_id": recipe_id, "servings_scale": 2.0, "added_by": "partner_a"},
    )
    assert g_res.status_code == 201
    items = g_res.json()
    assert len(items) == 2
    assert items[0]["amount"] == "4개"
    assert items[1]["amount"] == "6개"

    # Check off first item and clear checked
    patch_res = client.patch(f"/api/grocery/{items[0]['id']}", json={"checked": True})
    assert patch_res.status_code == 200
    assert patch_res.json()["checked"] is True

    clear_res = client.delete("/api/grocery/checked")
    assert clear_res.status_code == 200
    assert clear_res.json()["deleted"] == 1

    # Meal plan + export to grocery
    mp_res = client.post(
        "/api/meal-plans",
        json={
            "plan_date": "2026-12-08",
            "meal_slot": "dinner",
            "recipe_id": recipe_id,
            "assigned_by": "partner_a",
        },
    )
    assert mp_res.status_code == 201
    assert mp_res.json()["recipe_title"] == "토마토 계란 볶음"

    exp_res = client.post(
        "/api/meal-plans/export-grocery",
        params={"start_date": "2026-12-07", "end_date": "2026-12-13", "added_by": "partner_b"},
    )
    assert exp_res.status_code == 200
    assert exp_res.json()["added_count"] == 2


def test_normalize_database_url_for_neon():
    from app.database import normalize_database_url

    assert normalize_database_url("postgres://u:p@ep-cool.neon.tech/neondb?sslmode=require").startswith(
        "postgresql+psycopg://u:p@ep-cool.neon.tech/neondb"
    )
    assert normalize_database_url("postgresql://u:p@ep-cool.neon.tech/neondb").startswith(
        "postgresql+psycopg://u:p@ep-cool.neon.tech/neondb"
    )
    assert normalize_database_url("sqlite:///./data/insta_recipe.db") == "sqlite:///./data/insta_recipe.db"


def test_reels_embed_html_and_url_normalization():
    import json
    from app.services.reels_extractor import normalize_instagram_url, parse_embed_html

    assert (
        normalize_instagram_url("릴스 보세요 https://www.instagram.com/share/reel/AbCd123/?igsh=xyz")
        == "https://www.instagram.com/share/reel/AbCd123/"
    )
    assert (
        normalize_instagram_url("https://www.instagram.com/reels/XyZ987/?igsh=abc")
        == "https://www.instagram.com/reel/XyZ987/"
    )

    payload = {
        "gql_data": {
            "shortcode_media": {
                "shortcode": "XyZ987",
                "edge_media_to_caption": {
                    "edges": [{"node": {"text": "차돌박이 된장찌개\n재료: 차돌박이 200g, 된장 2큰술\n1. 고기를 볶는다.\n2. 물을 붓고 끓인다."}}]
                },
                "owner": {"username": "couple_cook"},
                "thumbnail_src": "https://cdn.example.com/thumb.jpg",
                "video_url": "https://cdn.example.com/video.mp4",
            }
        }
    }
    encoded = json.dumps(json.dumps(payload))[1:-1]
    fake_html = f'<script>"contextJSON":"{encoded}"</script>'
    meta = parse_embed_html(fake_html, "XyZ987")
    assert meta is not None
    assert meta.author_handle == "@couple_cook"
    assert "차돌박이 된장찌개" in meta.caption
    assert "\n" in meta.caption
    assert meta.video_url == "https://cdn.example.com/video.mp4"


def test_heuristic_skips_clickbait_title_and_splits_inline_steps():
    from app.services.gemini_parser import _heuristic_parse

    recipe = _heuristic_parse(
        source_text=(
            "저장 필수!! 남편이 기절한 오늘 저녁 레시피🔥\n"
            "차돌박이 숙주볶음\n"
            "1. 차돌박이를 팬에 구워준다. 2. 숙주와 굴소스 1큰술을 넣고 센 불에 1분 볶는다.\n"
            "#차돌박이숙주볶음 #10분요리"
        ),
        source_url="https://www.instagram.com/reel/test/",
        author_handle="@chef",
        thumbnail_url="",
        added_by="partner_a",
    )
    assert recipe.title == "차돌박이 숙주볶음"
    assert len(recipe.steps) == 2
    assert "차돌박이" in recipe.steps[0].instruction
    assert "숙주" in recipe.steps[1].instruction

