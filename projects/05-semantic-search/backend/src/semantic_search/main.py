from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from semantic_search.api.auth_routes import router as auth_router
from semantic_search.api.middleware import RequestMiddleware
from semantic_search.api.routes import router
from semantic_search.cli import migration_head
from semantic_search.config import Settings
from semantic_search.database import create_database
from semantic_search.domain.errors import AppError
from semantic_search.providers.encoder import LocalEncoder
from semantic_search.providers.translator import QueryTranslator
from semantic_search.repositories.auth import AuthRepository
from semantic_search.repositories.catalog import CatalogRepository
from semantic_search.services.auth import AuthService
from semantic_search.services.search import SearchService


def create_app(settings=None, encoder=None, translator=None):
    settings = settings or Settings()
    engine, session_factory = create_database(settings.database_path)
    repository = CatalogRepository(session_factory)
    auth_repository = AuthRepository(session_factory, settings)
    auth_service = AuthService(auth_repository, settings)
    active_encoder = encoder or LocalEncoder(settings)
    active_translator = translator or QueryTranslator(settings)
    expected_head = migration_head()

    @asynccontextmanager
    async def lifespan(app):
        try:
            with engine.connect() as connection:
                if (
                    connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
                    != expected_head
                ):
                    raise RuntimeError("Chạy semantic-search init-db trước khi mở server.")
            yield
        finally:
            if hasattr(active_encoder, "close"):
                active_encoder.close()
            if hasattr(active_translator, "close"):
                active_translator.close()
            engine.dispose()

    app = FastAPI(
        title="Mây Search — Tìm kiếm đa phương thức",
        version="0.2.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.repository = repository
    app.state.auth = auth_service
    app.state.encoder = active_encoder
    app.state.translator = active_translator
    app.state.search = SearchService(
        repository,
        active_encoder,
        translator=active_translator,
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
