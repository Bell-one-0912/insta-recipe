# 🍳 우리 집 인스타 레시피북 (`insta-recipe`)

인스타그램 릴스(Reels)에서 발견한 맛있는 레시피를 **Gemini AI**로 구조화해 저장하고, 부부가 함께 **먹고 싶은 메뉴 투표 · 주간 식단표 · 공유 장보기 리스트 · 요리 모드**까지 한 번에 관리하는 **FastAPI + React PWA** 웹 앱입니다.

## 주요 기능

- **인스타 릴스 → Gemini AI 자동 레시피 정리**
  - 릴스 URL(또는 캡션 텍스트)을 붙여넣으면 `yt-dlp` / OpenGraph 메타데이터 추출 후 **Gemini 2.5 Flash**가 요리명, 카테고리, 조리 시간, 인분, 재료(카테고리·분량 분리), 단계별 조리 순서 및 꿀팁, 태그까지 한국어 JSON으로 깔끔하게 정리합니다.
  - `GEMINI_API_KEY`가 비어 있어도 기본 데모 파서로 즉시 체험할 수 있습니다.
- **PWA & 인스타그램 앱 직접 공유 (`Web Share Target`)**
  - 홈 화면에 앱으로 설치(PWA)하면 모바일 인스타그램 앱에서 **공유 → 레시피북**으로 릴스 링크를 바로 보낼 수 있습니다.
  - Service Worker로 오프라인에서도 저장된 레시피를 열람할 수 있습니다.
- **부부 공유 기능**
  - 상단에서 **남편 🧑‍🍳 / 아내 👩‍🍳** 프로필을 간편 전환 (애칭·이모지 커스터마이징 가능, 선택적 공유 패스코드 지원).
  - **먹고 싶어요 ❤️ & 둘 다 픽!**: 두 사람 모두 찜한 메뉴를 자동으로 모아 보여줍니다.
  - **오늘 뭐 먹지? 룰렛**: 저녁 메뉴 고민될 때 랜덤 추천.
  - **주간 식단표**: 월~일 점심/저녁 식단을 함께 짜고 버튼 한 번으로 이번 주 식단 재료를 장보기 리스트에 일괄 추가.
  - **공유 장보기 리스트**: 인분 조절(1~10인분)에 맞춰 재료 분량이 자동 계산되어 마트 코너별(채소·과일, 육류·해산물, 양념·소스 등)로 정리됩니다.
  - **요리 모드 & 해먹었어요! 후기**: 화면 꺼짐 방지(Screen Wake Lock) + 내장 타이머가 있는 큰 글씨 요리 모드와 별점·메모 후기 기록.

## 기술 스택

| 영역 | 기술 |
| --- | --- |
| Backend | FastAPI, SQLAlchemy 2.0, SQLite (WAL), Pydantic v2, `google-genai`, `yt-dlp` |
| Frontend | React 18, TypeScript, Vite 6, Vanilla CSS, PWA (`manifest.webmanifest` + `sw.js`) |
| Deploy | Docker & Docker Compose (`nginx` + `uvicorn`) |

## 프로젝트 구조

```text
insta-recipe/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI 앱 및 초기 샘플 시드
│   │   ├── config.py              # 환경 변수 설정
│   │   ├── database.py            # SQLite WAL 엔진
│   │   ├── models.py              # Recipe, CookLog, MealPlan, GroceryItem, CoupleSettings
│   │   ├── schemas.py             # Pydantic v2 스키마
│   │   ├── routers/               # recipes, grocery, meal_plan, couple
│   │   └── services/
│   │       ├── reels_extractor.py # 인스타 릴스 메타데이터 추출
│   │       └── gemini_parser.py   # Gemini 2.5 Flash 구조화 파서 (+ 데모 폴백)
│   └── tests/test_api.py          # Pytest API 테스트
├── frontend/
│   ├── public/
│   │   ├── manifest.webmanifest   # PWA 매니페스트 (Web Share Target 포함)
│   │   └── sw.js                  # 오프라인 캐싱 Service Worker
│   └── src/                       # React UI 컴포넌트 & API 클라이언트
├── docker-compose.yml
└── .env.example
```

## 빠른 시작

### 1. 환경 변수 설정

```bash
cp .env.example .env
# .env 파일에 GEMINI_API_KEY (선택: COUPLE_PASSCODE)를 입력하세요.
```

### 2. Docker Compose로 한 번에 실행

```bash
docker compose up --build -d
```

- 웹 앱: `http://localhost:3000`
- API 문서 (Swagger): `http://localhost:8000/docs`

### 3. 로컬 개발 실행

**Backend (FastAPI)**

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Frontend (React + Vite)**

```bash
cd frontend
npm install
npm run dev
```

브라우저에서 `http://localhost:5173`으로 접속합니다.

## 테스트

```bash
# Backend API 테스트
cd backend && .venv/bin/pytest -v

# Frontend 타입 체크 및 프로덕션 빌드
cd frontend && npm run build
```
