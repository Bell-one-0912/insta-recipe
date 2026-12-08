#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "🍳 우리 집 인스타 레시피북 시작 중..."

if [ ! -f "$ROOT_DIR/frontend/dist/index.html" ]; then
  echo "📦 프론트엔드(React PWA) 최초 1회 빌드 중..."
  (cd "$ROOT_DIR/frontend" && npm install && npm run build)
fi

if [ ! -d "$ROOT_DIR/backend/.venv" ]; then
  echo "🐍 파이썬 환경 최초 1회 설치 중..."
  python3 -m venv "$ROOT_DIR/backend/.venv"
  "$ROOT_DIR/backend/.venv/bin/pip" install -q -r "$ROOT_DIR/backend/requirements.txt"
fi

echo ""
echo "✅ 준비 완료! 브라우저에서 아래 주소로 접속하세요:"
echo "   👉 http://localhost:8000"
echo "   (앱 우측 상단 ⚙️ 설정에서 Gemini API 키만 넣으면 바로 AI 추출이 켜집니다!)"
echo ""

cd "$ROOT_DIR/backend"
exec .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
