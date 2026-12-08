"""Composition root ghép các lớp và quản lý tài nguyên, không chứa thuật toán RAG."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from document_rag.api.middleware import RequestMiddleware
from document_rag.api.routes import router
from document_rag.config import Settings
from document_rag.database import create_database
from document_rag.domain.errors import AppError
from document_rag.providers.generation import ExtractiveGenerator, OllamaGenerator
from document_rag.providers.lexical import TfidfEmbedder
from document_rag.providers.semantic import SemanticEmbedder
from document_rag.repositories.indexes import IndexRepository
from document_rag.repositories.library import LibraryRepository
from document_rag.repositories.questions import QuestionRepository
from document_rag.services.answering import AnswerService
from document_rag.services.indexing import IndexingService
from document_rag.services.library import LibraryService
from document_rag.services.retrieval import RetrievalService


def create_app(settings=None, generators=None, embedders=None):
    settings = settings or Settings()
    logging.basicConfig(level=settings.log_level)
    engine, session_factory = create_database(settings.database_path)
    ollama, semantic = OllamaGenerator(settings), SemanticEmbedder(settings)
    embedders = embedders or {"tfidf": TfidfEmbedder(), "sentence_transformers": semantic}
    library_repository = LibraryRepository(session_factory, settings)
    indexes = IndexRepository(session_factory)
    questions = QuestionRepository(session_factory, settings.lease_seconds)
    retrieval = RetrievalService(embedders, settings.context_chars)

    @asynccontextmanager
    async def lifespan(application):
        try:
            with engine.connect() as connection:
                if (
                    connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
                    != "0001"
                ):
                    raise RuntimeError("Cần chạy rag-workspace init-db trước khi mở server.")
            yield
        finally:
            ollama.close()
            engine.dispose()

    app = FastAPI(
        title="Mây Knowledge — Document RAG",
        version="0.1.0",
        lifespan=lifespan,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    app.state.settings, app.state.session_factory = settings, session_factory
    app.state.library_repository, app.state.indexes, app.state.questions = (
        library_repository,
        indexes,
        questions,
    )
    app.state.ollama, app.state.semantic = ollama, semantic
    app.state.library = LibraryService(library_repository, settings)
    app.state.retrieval = retrieval
    app.state.indexing = IndexingService(library_repository, indexes, embedders)
    app.state.answering = AnswerService(
        indexes,
        questions,
        retrieval,
        generators or {"extractive": ExtractiveGenerator(), "ollama": ollama},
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
            status_code=error.status,
        )

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, error: RequestValidationError):
        return JSONResponse(
            {
                "error": {
                    "code": "validation_error",
                    "message": "Dữ liệu yêu cầu không hợp lệ. Kiểm tra các trường và giới hạn.",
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
        return {
            "status": "ready",
            "database": "connected",
            "scope": "local_baseline",
            "model_connectivity": "not_required_for_extractive",
        }

    return app


app = create_app()
