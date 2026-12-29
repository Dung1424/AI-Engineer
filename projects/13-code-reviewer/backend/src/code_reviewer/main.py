"""Điểm khởi chạy FastAPI cho Mây Guard (AI Code Reviewer & PR Security Auditor)."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from code_reviewer.api.routes import build_router
from code_reviewer.config import Settings, load_settings
from code_reviewer.repositories.store import ReviewStore
from code_reviewer.services.reviewer import CodeReviewerService


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or load_settings()
    store = ReviewStore(cfg.db_path)
    service = CodeReviewerService(cfg, store)

    app = FastAPI(
        title="Mây Guard — AI Code Reviewer & PR Security Auditor",
        version="0.1.0",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(build_router(service))
    return app


app = create_app()
