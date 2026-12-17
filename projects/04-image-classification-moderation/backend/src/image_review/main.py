from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from image_review.api.auth_routes import router as auth_router
from image_review.api.middleware import RequestMiddleware
from image_review.api.routes import router
from image_review.cli import migration_head
from image_review.config import Settings
from image_review.database import create_database
from image_review.domain.errors import AppError
from image_review.repositories.auth import AuthRepository
from image_review.repositories.images import ImageRepository
from image_review.services.analysis import AnalysisService
from image_review.services.auth import AuthService
from image_review.services.images import ImageService
from image_review.services.jobs import AnalysisJobWorker


def create_app(settings=None, analyzer=None, vision_client=None):
    from image_review.providers.vision_client import CloudflareVisionClient

    settings = settings or Settings()
    engine, session_factory = create_database(settings.database_path)
    repository = ImageRepository(session_factory, settings.max_images)
    auth_repository = AuthRepository(session_factory, settings)
    auth_service = AuthService(auth_repository, settings)
    vision = vision_client or CloudflareVisionClient(settings)
    active_analyzer = analyzer or AnalysisService(settings)
    worker = AnalysisJobWorker(repository, active_analyzer, vision, settings)
    expected_head = migration_head()

    @asynccontextmanager
    async def lifespan(app):
        try:
            with engine.connect() as connection:
                if (
                    connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
                    != expected_head
                ):
                    raise RuntimeError("Chạy image-review init-db trước khi mở server.")
            worker.start()
            yield
        finally:
            worker.stop()
            if hasattr(vision, "close"):
                vision.close()
            engine.dispose()

    app = FastAPI(
        title="Mây Lens — Phân loại và duyệt ảnh",
        version="0.3.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.repository = repository
    app.state.auth = auth_service
    app.state.vision = vision
    app.state.worker = worker
    app.state.images = ImageService(
        repository,
        active_analyzer,
        vision_client=vision,
        worker=worker,
        settings=settings,
    )
    app.add_middleware(RequestMiddleware, allowed_origins=settings.allowed_origins)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)
    app.include_router(auth_router)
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
        return {
            "status": "ready",
            "database": "connected",
            "scope": "authenticated_workspace_rbac",
        }

    return app


app = create_app()
