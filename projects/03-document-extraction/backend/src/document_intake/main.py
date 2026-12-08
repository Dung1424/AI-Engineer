"""Composition root: lắp parser, service, repository và HTTP, đóng tài nguyên khi dừng."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from document_intake.api.middleware import RequestMiddleware
from document_intake.api.routes import router
from document_intake.config import Settings
from document_intake.database import create_database
from document_intake.domain.errors import AppError
from document_intake.repositories.documents import DocumentRepository
from document_intake.services.documents import DocumentService
from document_intake.services.parsing import ParsingService


def create_app(settings=None, parser=None):
    settings = settings or Settings()
    engine, session_factory = create_database(settings.database_path)
    repository = DocumentRepository(session_factory, settings.max_documents)

    @asynccontextmanager
    async def lifespan(app):
        try:
            with engine.connect() as connection:
                if (
                    connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
                    != "0001"
                ):
                    raise RuntimeError("Chạy document-intake init-db trước khi mở server.")
            yield
        finally:
            engine.dispose()

    app = FastAPI(
        title="Mây Documents — Đọc và đối chiếu tài liệu",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    app.state.settings, app.state.repository = settings, repository
    app.state.documents = DocumentService(repository, parser or ParsingService(settings))
    app.add_middleware(RequestMiddleware, allowed_origins=settings.allowed_origins)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
    app.include_router(router)

    def error_response(request, code, message, status):
        return JSONResponse(
            {"error": {"code": code, "message": message, "request_id": request.state.request_id}},
            status_code=status,
        )

    @app.exception_handler(AppError)
    async def app_error(request: Request, error: AppError):
        return error_response(request, error.code, error.message, error.status)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError):
        return error_response(
            request, "invalid_input", "Dữ liệu gửi lên không đúng schema hoặc vượt giới hạn.", 422
        )

    @app.get("/api/health/ready")
    def ready():
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {
            "status": "ready",
            "database": "connected",
            "ocr_enabled": settings.ocr_enabled,
            "ocr_model_verified": False,
        }

    return app


app = create_app()
