"""Composition root: ghép các lớp, quản lý tài nguyên và chuẩn hóa lỗi."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from support_chat.api.middleware import RequestMiddleware
from support_chat.api.routes import router
from support_chat.config import Settings
from support_chat.database import create_database
from support_chat.domain.errors import AppError
from support_chat.providers.cloudflare import CloudflareProvider
from support_chat.providers.demo import DemoProvider
from support_chat.providers.ollama import OllamaProvider
from support_chat.repositories.conversations import ConversationRepository
from support_chat.repositories.orders import OrderRepository
from support_chat.repositories.turns import TurnRepository
from support_chat.services.chat import ChatService
from support_chat.services.store_tools import StoreTools


def create_app(settings=None, providers=None):
    settings = settings or Settings()
    logging.basicConfig(level=settings.log_level)
    engine, session_factory = create_database(settings.database_path)
    tools = StoreTools(OrderRepository(session_factory))
    ollama = OllamaProvider(settings, tools)
    cloudflare = CloudflareProvider(settings, tools)

    @asynccontextmanager
    async def lifespan(application):
        try:
            with engine.connect() as connection:
                version = connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar()
                if version != "0001":
                    raise RuntimeError("Database cần cập nhật migration.")
            yield
        finally:
            ollama.close()
            cloudflare.close()
            engine.dispose()

    app = FastAPI(
        title="Mây Support API",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    app.state.settings = settings
    app.state.session_factory = session_factory
    app.state.ollama = ollama
    app.state.cloudflare = cloudflare
    app.state.conversations = ConversationRepository(session_factory)
    app.state.chat = ChatService(
        TurnRepository(session_factory, settings.turn_lease_seconds),
        providers or {"demo": DemoProvider(tools), "ollama": ollama, "cloudflare": cloudflare},
    )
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
            status_code=error.status_code,
        )

    @app.exception_handler(RequestValidationError)
    async def invalid_request(request: Request, error: RequestValidationError):
        return JSONResponse(
            {
                "error": {
                    "code": "validation_error",
                    "message": "Dữ liệu không hợp lệ. Kiểm tra nội dung và độ dài các trường.",
                    "request_id": request.state.request_id,
                }
            },
            status_code=422,
        )

    @app.get("/api/health/live")
    def live():
        return {"status": "alive"}

    @app.get("/api/health/ready")
    def ready():
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        provider_status = {"state": "demo"}
        if settings.default_provider == "ollama":
            provider_status = ollama.status()
        elif settings.default_provider == "cloudflare":
            provider_status = cloudflare.status()
        is_ready = provider_status["state"] in {"available", "demo", "configured"}
        return JSONResponse(
            {
                "status": "ready" if is_ready else "degraded",
                "database": "connected",
                "provider": provider_status,
            },
            status_code=200 if is_ready else 503,
        )

    return app


app = create_app()
