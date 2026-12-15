"""Composition root: lắp auth, parser, extractor hybrid, repository và HTTP; đóng tài nguyên khi dừng."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from document_intake.api.auth_routes import router as auth_router
from document_intake.api.middleware import RequestMiddleware
from document_intake.api.routes import router
from document_intake.cli import migration_head
from document_intake.config import Settings
from document_intake.database import create_database
from document_intake.domain.errors import AppError
from document_intake.providers.cloudflare_client import CloudflareClient
from document_intake.providers.cloudflare_extractor import CloudflareExtractor
from document_intake.repositories.auth import AuthRepository
from document_intake.repositories.documents import DocumentRepository
from document_intake.services.auth import AuthService
from document_intake.services.documents import DocumentService
from document_intake.services.parsing import ParsingService


def create_app(settings=None, parser=None, extractor=None):
    settings = settings or Settings()
    logging.basicConfig(level=settings.log_level)
    engine, session_factory = create_database(settings.database_path)
    repository = DocumentRepository(session_factory, settings.max_documents)
    auth_repository = AuthRepository(session_factory, settings)
    cloudflare = CloudflareClient(settings)
    active_extractor = extractor if extractor is not None else CloudflareExtractor(cloudflare)

    @asynccontextmanager
    async def lifespan(app):
        try:
            with engine.connect() as connection:
                if (
                    connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
                    != migration_head()
                ):
                    raise RuntimeError("Chạy document-intake init-db trước khi mở server.")
            yield
        finally:
            cloudflare.close()
            engine.dispose()

    app = FastAPI(
        title="Mây Documents — Đọc, trích xuất và phê duyệt chứng từ",
        version="0.2.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    app.state.settings = settings
    app.state.session_factory = session_factory
    app.state.repository = repository
    app.state.auth = AuthService(auth_repository, settings)
    app.state.cloudflare = cloudflare
    app.state.documents = DocumentService(
        repository,
        parser or ParsingService(settings),
        extractor=active_extractor,
        extraction_mode=settings.extraction_mode,
    )
    app.add_middleware(RequestMiddleware, allowed_origins=settings.allowed_origins)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)
    app.include_router(auth_router)
    app.include_router(router)

    def error_response(request, code, message, status):
        headers = (
            {"Retry-After": "60"}
            if status == 429
            else {"Retry-After": "1"}
            if status == 503
            else None
        )
        return JSONResponse(
            {"error": {"code": code, "message": message, "request_id": request.state.request_id}},
            status_code=status,
            headers=headers,
        )

    @app.exception_handler(AppError)
    async def app_error(request: Request, error: AppError):
        return error_response(request, error.code, error.message, error.status)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, error: RequestValidationError):
        return error_response(
            request, "invalid_input", "Dữ liệu gửi lên không đúng schema hoặc vượt giới hạn.", 422
        )

    @app.get("/api/health/live")
    def live():
        return {"status": "alive"}

    @app.get("/api/health/ready")
    def ready():
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {
            "status": "ready",
            "database": "connected",
            "ocr_enabled": settings.ocr_enabled,
            "extraction_mode": settings.extraction_mode,
            "ai": cloudflare.status(),
            "ocr_model_verified": False,
        }

    return app


app = create_app()
