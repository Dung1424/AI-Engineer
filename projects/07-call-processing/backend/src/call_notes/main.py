from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from call_notes.api.auth_routes import router as auth_router
from call_notes.api.middleware import RequestMiddleware
from call_notes.api.routes import router
from call_notes.cli import migration_head
from call_notes.config import Settings
from call_notes.database import create_database
from call_notes.domain.errors import AppError
from call_notes.providers.pipeline import CloudflarePipeline
from call_notes.repositories.auth import AuthRepository
from call_notes.repositories.calls import CallRepository
from call_notes.services.auth import AuthService
from call_notes.services.calls import CallService
from call_notes.services.jobs import JobManager


def create_app(settings=None, pipeline=None):
    settings = settings or Settings()
    engine, session_factory = create_database(settings.database_path)
    repository = CallRepository(session_factory)
    auth_repository = AuthRepository(session_factory, settings)
    auth_service = AuthService(auth_repository)
    pipeline = pipeline or CloudflarePipeline(settings)
    manager = JobManager(repository, pipeline)
    expected_head = migration_head()

    @asynccontextmanager
    async def lifespan(app):
        initialized = False
        try:
            with engine.connect() as connection:
                if (
                    connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
                    != expected_head
                ):
                    raise RuntimeError("Chạy call-notes init-db trước khi mở server.")
            repository.interrupt_pending()
            initialized = True
            yield
        finally:
            if initialized:
                manager.shutdown()
            else:
                manager.stop.set()
                manager.executor.shutdown(wait=True)
            engine.dispose()

    app = FastAPI(
        title="Mây Notes — Call Center Intelligence & Grounded QA",
        version="0.2.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.repository = repository
    app.state.auth_repository = auth_repository
    app.state.auth = auth_service
    app.state.calls = CallService(repository, pipeline, manager, settings)
    app.state.manager = manager
    app.add_middleware(
        RequestMiddleware,
        allowed_origins=settings.allowed_origins,
        cookie_secure=settings.cookie_secure,
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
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
