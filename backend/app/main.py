from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import inspect, text

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.routers import couple, grocery, meal_plan, recipes
from app.seed import seed_initial_data


def _ensure_migrations() -> None:
    inspector = inspect(engine)
    if "couple_settings" not in inspector.get_table_names():
        return
    cols = {col["name"] for col in inspector.get_columns("couple_settings")}
    with engine.begin() as conn:
        if "gemini_api_key" not in cols:
            conn.execute(text("ALTER TABLE couple_settings ADD COLUMN gemini_api_key VARCHAR(200) DEFAULT ''"))
        if "gemini_model" not in cols:
            conn.execute(
                text("ALTER TABLE couple_settings ADD COLUMN gemini_model VARCHAR(80) DEFAULT 'gemini-4-hydrogen'")
            )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _ensure_migrations()
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


def _find_frontend_dist() -> Path | None:
    candidates = [
        Path(__file__).resolve().parents[2] / "frontend" / "dist",
        Path("/app/frontend/dist"),
    ]
    for path in candidates:
        if (path / "index.html").is_file():
            return path
    return None


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="인스타 릴스 부부 레시피북 API",
        version="1.0.0",
        description="인스타그램 릴스를 Gemini로 구조화해 부부가 함께 관리하는 공유 레시피북 백엔드",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(couple.router)
    app.include_router(recipes.router)
    app.include_router(grocery.router)
    app.include_router(meal_plan.router)

    @app.get("/api/health")
    def health_check():
        return {"status": "ok"}

    dist_dir = _find_frontend_dist()
    if dist_dir:
        assets_dir = dist_dir / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
        icons_dir = dist_dir / "icons"
        if icons_dir.is_dir():
            app.mount("/icons", StaticFiles(directory=icons_dir), name="icons")

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_spa(full_path: str):
            requested = dist_dir / full_path
            if full_path and requested.is_file():
                return FileResponse(requested)
            return FileResponse(dist_dir / "index.html")

    return app


app = create_app()
