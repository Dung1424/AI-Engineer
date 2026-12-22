from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from signal_lab.api.middleware import RequestMiddleware
from signal_lab.api.routes import router
from signal_lab.config import Settings
from signal_lab.database import create_database
from signal_lab.domain.errors import AppError
from signal_lab.providers.cloudflare import CloudflareOpsAdvisor
from signal_lab.providers.pipeline import TrainingPipeline
from signal_lab.repositories.store import Store
from signal_lab.services.jobs import JobManager
from signal_lab.services.workspace import WorkspaceService


def create_app(settings=None, pipeline=None, advisor=None):
    settings = settings or Settings()
    engine, session_factory = create_database(settings.database_path)
    repository = Store(session_factory)
    pipeline = pipeline or TrainingPipeline(settings)
    advisor = advisor or CloudflareOpsAdvisor(
        settings.cloudflare_account_id,
        settings.cloudflare_api_token,
        settings.cloudflare_model,
    )
    manager = JobManager(repository, pipeline)

    @asynccontextmanager
    async def lifespan(app):
        initialized = False
        try:
            with engine.connect() as connection:
                if (
                    connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
                    != "0001"
                ):
                    raise RuntimeError("Chạy signal-lab init-db trước khi mở server.")
            repository.interrupt()
            initialized = True
            yield
        finally:
            if initialized:
                manager.close()
            else:
                manager.stop.set()
                manager.executor.shutdown(wait=True)
            engine.dispose()

    app = FastAPI(
        title="Mây Signals — Dự đoán và đối chiếu",
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings, app.state.store = settings, repository
    app.state.workspace = WorkspaceService(repository, manager, advisor)
    app.state.manager = manager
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
        return {"status": "ready", "database": "connected", "scope": "local_workspace"}

    return app


app = create_app()
