from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from recommendation.api.auth_routes import router as auth_router
from recommendation.api.middleware import RequestMiddleware
from recommendation.api.routes import router
from recommendation.cli import migration_head
from recommendation.config import Settings
from recommendation.database import create_database
from recommendation.domain.errors import AppError
from recommendation.providers.dataset import load_dataset
from recommendation.repositories.auth import AuthRepository
from recommendation.repositories.profiles import ProfileRepository
from recommendation.services.auth import AuthService
from recommendation.services.recommendations import RecommendationService


def create_app(settings=None):
    settings = settings or Settings()
    engine, session_factory = create_database(settings.database_path)
    auth_repository = AuthRepository(session_factory, settings)
    repository = ProfileRepository(session_factory)
    expected_head = migration_head()

    @asynccontextmanager
    async def lifespan(app):
        try:
            with engine.connect() as connection:
                if (
                    connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
                    != expected_head
                ):
                    raise RuntimeError("Chạy recommendation init-db trước khi mở server.")
            yield
        finally:
            engine.dispose()

    app = FastAPI(
        title="Mây Picks — Hệ thống gợi ý thông minh",
        version="0.2.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.repository = repository
    app.state.auth = AuthService(auth_repository)
    app.state.recommendations = RecommendationService(
        repository, load_dataset(settings.data_directory), settings.model_path
    )
    app.add_middleware(
        RequestMiddleware,
        allowed_origins=settings.allowed_origins,
        cookie_secure=settings.cookie_secure,
    )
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
            "scope": "authenticated_rbac",
            "model_ready": app.state.recommendations.model is not None,
        }

    return app


app = create_app()
