from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from image_review.api.middleware import RequestMiddleware
from image_review.api.routes import router
from image_review.config import Settings
from image_review.database import create_database
from image_review.domain.errors import AppError
from image_review.repositories.images import ImageRepository
from image_review.services.analysis import AnalysisService
from image_review.services.images import ImageService


def create_app(settings=None, analyzer=None):
    settings = settings or Settings()
    engine, session_factory = create_database(settings.database_path)
    repository = ImageRepository(session_factory, settings.max_images)

    @asynccontextmanager
    async def lifespan(app):
        try:
            with engine.connect() as connection:
                if (
                    connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
                    != "0001"
                ):
                    raise RuntimeError("Chạy image-review init-db trước khi mở server.")
            yield
        finally:
            engine.dispose()

    app = FastAPI(
        title="Mây Lens — Phân loại và duyệt ảnh",
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings, app.state.repository = settings, repository
    app.state.images = ImageService(repository, analyzer or AnalysisService(settings))
    app.add_middleware(RequestMiddleware, allowed_origins=settings.allowed_origins)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    app.include_router(router)

    @app.exception_handler(AppError)
    async def app_error(request: Request, error: AppError):
        return JSONResponse(
            {
                "error": {
                    "code": error.code,
                    "message": error.message,
                    "request_id": request.state.request_id,
                }
            },
            status_code=error.status,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError):
        return JSONResponse(
            {
                "error": {
                    "code": "invalid_input",
                    "message": "Dữ liệu không đúng schema hoặc vượt giới hạn.",
                    "request_id": request.state.request_id,
                }
            },
            status_code=422,
        )

    @app.get("/api/health/ready")
    def ready():
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"status": "ready", "database": "connected", "scope": "anonymous_local_session"}

    return app


app = create_app()
