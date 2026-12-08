@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   우리 집 인스타 레시피북 시작 중...
echo ==================================================

if not exist "frontend\dist\index.html" (
  echo [1/2] 프론트엔드 최초 1회 빌드 중...
  pushd frontend
  call npm install
  call npm run build
  popd
)

if not exist "backend\.venv\Scripts\python.exe" (
  echo [2/2] 파이썬 환경 최초 1회 설치 중...
  python -m venv backend\.venv
  backend\.venv\Scripts\pip.exe install -q -r backend\requirements.txt
)

echo.
echo 준비 완료! 브라우저가 자동으로 열립니다: http://localhost:8000
echo (앱 우측 상단 설정에서 Gemini API 키만 넣으면 바로 AI 추출이 켜집니다!)
echo.
start http://localhost:8000

cd backend
.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
