"""Composition root: ghép các lớp, quản lý tài nguyên và chuẩn hóa lỗi."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from support_chat.api.auth_routes import router as auth_router
from support_chat.api.commerce_routes import router as commerce_router
from support_chat.api.dependencies import SystemDependency
from support_chat.api.middleware import RequestMiddleware
from support_chat.api.routes import router
from support_chat.api.support_routes import router as support_router
from support_chat.cli import migration_head
from support_chat.config import Settings
from support_chat.database import create_database
from support_chat.domain.errors import AppError
from support_chat.providers.cloudflare_client import CloudflareClient
from support_chat.providers.demo import DemoProvider
from support_chat.providers.ollama_client import OllamaClient
from support_chat.repositories.commerce import CommerceRepository
from support_chat.repositories.conversations import ConversationRepository
from support_chat.repositories.orders import OrderRepository
from support_chat.repositories.policies import PolicyRepository
from support_chat.repositories.tickets import TicketRepository
from support_chat.repositories.turns import TurnRepository
from support_chat.services.application import ApplicationServices
from support_chat.services.auth import AuthService
from support_chat.services.bounded_chat import BoundedChatProvider
from support_chat.services.chat import ChatService
from support_chat.services.commerce import CommerceService
from support_chat.services.conversations import ConversationService
from support_chat.services.inference_limits import InferenceLimiter
from support_chat.services.policies import PolicyService
from support_chat.services.store_tools import StoreTools
from support_chat.services.support import SupportService
from support_chat.services.system import SystemService


def create_app(settings=None, providers=None):
    settings = settings or Settings()
    logging.basicConfig(level=settings.log_level)
    engine, session_factory = create_database(
        settings.database_path, settings.sqlite_busy_timeout_ms
    )
    policies = PolicyService(PolicyRepository(session_factory))
    tools = StoreTools(OrderRepository(session_factory), policies)
    ollama = OllamaClient(settings)
    cloudflare = CloudflareClient(settings)
    limiter = InferenceLimiter(settings.max_concurrent_model_calls)
    orders = OrderRepository(session_factory)

    @asynccontextmanager
    async def lifespan(application):
        try:
            with engine.connect() as connection:
                version = connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar()
                if version != migration_head():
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
    # Session factory chỉ phục vụ công cụ bảo trì/test; route dùng dependency service.
    app.state.session_factory = session_factory
    conversations = ConversationRepository(session_factory)
    auth = AuthService(session_factory, settings)
    tickets = TicketRepository(session_factory)
    app.state.services = ApplicationServices(
        auth=auth,
        commerce=CommerceService(CommerceRepository(session_factory)),
        policies=policies,
        conversations=ConversationService(conversations, settings.default_provider),
        support=SupportService(tickets, conversations),
        system=SystemService(
            settings, engine, {"ollama": ollama, "cloudflare": cloudflare}, policies
        ),
        chat=ChatService(
            TurnRepository(session_factory, settings.turn_lease_seconds),
            providers
            if providers is not None
            else {
                "demo": DemoProvider(tools, settings.max_tool_calls),
                "ollama": BoundedChatProvider(ollama, policies, orders, settings, limiter),
                "cloudflare": BoundedChatProvider(cloudflare, policies, orders, settings, limiter),
            },
            action_provider=BoundedChatProvider(None, policies, orders, settings, limiter),
            support_repository=tickets,
        ),
    )
    app.add_middleware(RequestMiddleware, allowed_origins=settings.allowed_origins, auth=auth)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    app.include_router(auth_router)
    app.include_router(commerce_router)
    app.include_router(router)
    app.include_router(support_router)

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
            headers={"Retry-After": "1"}
            if error.code in {"database_busy", "model_busy"}
            else {"Retry-After": "60"}
            if error.status_code == 429
            else None,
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
    def ready(service: SystemDependency):
        payload, status_code = service.ready()
        return JSONResponse(payload, status_code=status_code)

    return app


app = create_app()
