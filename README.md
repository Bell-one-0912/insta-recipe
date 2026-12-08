# 🍳 우리 집 인스타 레시피북 (`insta-recipe`)

인스타그램 릴스(Reels) 레시피를 **Gemini 4 Hydrogen**으로 깔끔하게 정리하고, 부부가 함께 **먹고 싶은 메뉴 투표 · 주간 식단표 · 공유 장보기 리스트 · 요리 모드**를 쓰는 PWA 웹 앱입니다.

---

## 가장 쉬운 평생 무료 배포 — Render + Neon 조합 (기록 영구 보존!)

Render 무료 서버만 쓰면 서버 재시작 시 데이터가 초기화되지만, 영구 무료 DB인 **Neon (PostgreSQL)** 을 연결하면 **레시피·식단·장보기·API 키가 절대 날아가지 않습니다.**

### 1단계. Neon 무료 DB 주소 1분 만에 받기
1. [neon.tech](https://neon.tech)에 GitHub 계정으로 무료 가입 → **Create Project** 클릭
2. 대시보드의 **Connect** → **Connection string** 복사 (`postgresql://...` 형태)

### 2단계. Render 원클릭 배포

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Bell-one-0912/insta-recipe)

1. 위 **Deploy to Render** 버튼을 누릅니다.
2. 환경 변수 2가지만 붙여넣고 **Apply** 클릭:
   - `DATABASE_URL`: 1단계에서 복사한 Neon 주소 (`postgres://` / `postgresql://` 그대로 붙여넣으면 자동 변환됨)
   - `GEMINI_API_KEY`: [Google AI Studio](https://aistudio.google.com/apikey)에서 발급한 무료 키 (`COUPLE_PASSCODE`는 선택)
3. 생성된 웹 주소를 부부 핸드폰에서 열면 끝! (API 키는 앱 우측 상단 ⚙️ 설정에서도 언제든 입력/변경할 수 있습니다.)

---

## 인스타 릴스에서 복사·붙여넣기 없이 바로 내보내기

앱 우측 상단의 **공유 아이콘(📲)** 을 누르면 기종별 설정 안내와 원클릭 복사 버튼이 제공됩니다.

- **갤럭시 / Android**: 크롬에서 **홈 화면에 추가(앱 설치)** → 인스타 릴스에서 **공유(종이비행기) → 외부 공유 → 레시피북** 선택 시 앱이 열리며 자동 추출!
- **아이폰 / iOS**: 앱 내 **📲 바로 공유 설정**에서 제공하는 URL 템플릿으로 **단축어(Shortcuts)** 1회 등록 → 인스타 공유 시트에서 **레시피북 저장** 1탭으로 자동 추출 (또는 즉시 자동 저장)!

---

## 내 컴퓨터에서 한 번에 실행하기

```bash
git clone https://github.com/Bell-one-0912/insta-recipe.git
cd insta-recipe
# Mac / Linux
./start.sh
# Windows: start.bat 더블클릭
```

브라우저에서 `http://localhost:8000`이 열리면 우측 상단 ⚙️ 설정에서 Gemini API 키만 입력하시면 됩니다.

## 주요 개선 및 기술 스택

- **AI 모델**: `gemini-4-hydrogen` (무료 티어 지원 최신 모델, 실패 시 `gemini-3.6-flash` 자동 폴백)
- **릴스 추출**: `/share/reel/...` 공유 링크 리다이렉트 해석 → `/embed/captioned/` 전체 캡션(줄바꿈 보존) → `yt-dlp` → 캡션이 비어 있을 때 멀티모달 영상 분석 보조
- **제목·조리순서 정제**: 릴스 첫 줄 어그로 문구 대신 구분되는 정확한 요리명 생성 + 동작 단위 단계별 분리
- **DB**: SQLite(로컬) & Neon PostgreSQL(`psycopg3`, `pool_pre_ping` 지원)
