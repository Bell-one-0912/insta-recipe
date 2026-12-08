# 🍳 우리 집 인스타 레시피북 (`insta-recipe`)

인스타그램 릴스(Reels) 레시피를 **Gemini AI**로 깔끔하게 정리하고, 부부가 함께 **먹고 싶은 메뉴 투표 · 주간 식단표 · 공유 장보기 리스트 · 요리 모드**를 쓰는 PWA 웹 앱입니다.

---

## 가장 쉬운 실행 방법 (API 키만 넣으면 끝!)

### 방법 1. 부부가 핸드폰으로 같이 쓰기 — Render 무료 원클릭 배포 (추천)

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Bell-one-0912/insta-recipe)

1. 위 **Deploy to Render** 버튼을 누르고 GitHub 계정으로 로그인합니다.
2. `GEMINI_API_KEY` 칸에 [Google AI Studio](https://aistudio.google.com/apikey)에서 발급한 무료 키를 붙여넣고 **Apply**를 누릅니다. (`COUPLE_PASSCODE`는 선택)
3. 몇 분 뒤 생성되는 주소(`https://insta-recipe-xxxx.onrender.com`)를 부부 두 사람 핸드폰 브라우저에서 열고 **홈 화면에 추가**하면 앱처럼 바로 쓸 수 있습니다!

### 방법 2. 내 컴퓨터에서 한 번에 실행하기

1. 저장소를 내려받습니다.
   ```bash
   git clone https://github.com/Bell-one-0912/insta-recipe.git
   cd insta-recipe
   ```
2. **Windows**: `start.bat` 더블클릭 / **Mac·Linux**: `./start.sh` 실행
3. 브라우저에서 `http://localhost:8000`이 열리면, 화면 상단의 **API 키 입력하기** (또는 우측 상단 ⚙️ 설정)에서 **Gemini API 키**만 붙여넣고 저장하면 끝입니다!

---

## 주요 기능

- **인스타 릴스 → Gemini AI 자동 레시피 정리**: 릴스 URL(또는 캡션)을 넣으면 요리명, 조리시간, 인분, 재료(마트 코너별 분류), 조리 순서 및 꿀팁까지 한국어로 자동 정리
- **웹 화면에서 바로 API 키 설정**: `.env` 파일을 직접 편집할 필요 없이 앱 설정에서 Gemini API 키 입력·저장 가능
- **PWA & 인스타 공유**: 홈 화면에 추가하면 모바일 인스타그램 앱에서 **공유 → 레시피북**으로 바로 전송 가능
- **부부 공유 기능**: 남편 🧑‍🍳 / 아내 👩‍🍳 프로필 전환, 둘 다 먹고 싶은 메뉴 픽, 오늘 뭐 먹지 룰렛, 주간 식단표, 인분 자동 계산 장보기 리스트, 화면 꺼짐 방지 + 타이머 요리 모드, 해먹었어요! 별점·메모 후기

## 개발 / 테스트

```bash
# Backend API 테스트
cd backend && .venv/bin/pytest -v

# Frontend 타입 체크 및 빌드
cd frontend && npm run build
```
