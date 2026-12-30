"""Điểm vào ứng dụng FastAPI cho Mây Pilot — Web Browser Automation Agent."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from browser_agent.api.routes import build_router
from browser_agent.config import Settings, get_settings
from browser_agent.services.event_bus import RunEventBus
from browser_agent.services.pilot_service import PilotService
from browser_agent.storage.repository import RunRepository


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    cfg.screenshots_dir.mkdir(parents=True, exist_ok=True)
    repo = RunRepository(cfg.db_path)
    bus = RunEventBus()
    service = PilotService(cfg, repo, bus)

    app = FastAPI(
        title="Mây Pilot — Web Browser Automation Agent API",
        version="0.1.0",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(build_router(cfg, service, bus))
    app.state.settings = cfg
    app.state.pilot_service = service
    app.state.event_bus = bus
    return app


app = create_app()
