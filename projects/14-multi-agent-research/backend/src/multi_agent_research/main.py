"""Khởi tạo ứng dụng FastAPI cho Mini Anthropic Multi-Agent Deep Research (cổng 8024)."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from multi_agent_research.api.routes import create_router
from multi_agent_research.config import Settings, get_settings
from multi_agent_research.services.research_service import ResearchService


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    service = ResearchService(cfg)

    app = FastAPI(
        title="Mây Research — Mini Anthropic Orchestrator–Worker Deep Research",
        version="0.2.0",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(create_router(service))
    app.state.service = service
    return app


app = create_app()
