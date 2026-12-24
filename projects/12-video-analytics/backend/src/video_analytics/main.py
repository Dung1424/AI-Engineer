"""Điểm lắp ráp ứng dụng FastAPI cho Mây Vision (Repo 12)."""

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from video_analytics.api.routes import router
from video_analytics.config import Settings
from video_analytics.domain.errors import AppError
from video_analytics.providers.detector import YoloByteTrackProvider
from video_analytics.providers.narrator import ShiftNarrator
from video_analytics.repositories.store import Store
from video_analytics.services.jobs import JobManager
from video_analytics.services.pipeline import VideoAnalysisPipeline
from video_analytics.services.workspace import WorkspaceService


def create_app(
    settings: Optional[Settings] = None,
    llm_transport=None,
    seed_samples: bool = True,
) -> FastAPI:
    cfg = settings or Settings()
    runtime_dir = cfg.runtime_path()
    store = Store(cfg.database_url, runtime_dir=runtime_dir)
    detector = YoloByteTrackProvider(cfg)
    narrator = ShiftNarrator(cfg, transport=llm_transport)
    pipeline = VideoAnalysisPipeline(detector_provider=detector, runtime_dir=runtime_dir)
    jobs = JobManager(store=store, pipeline=pipeline, narrator=narrator)
    service = WorkspaceService(settings=cfg, store=store, detector=detector, jobs=jobs)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if seed_samples:
            store.seed_samples_if_empty()
        try:
            yield
        finally:
            await jobs.shutdown()

    app = FastAPI(
        title="Mây Vision — Video Analytics & Zone Monitoring API",
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = cfg
    app.state.store = store
    app.state.detector = detector
    app.state.jobs = jobs
    app.state.service = service

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.origins_list(),
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppError)
    async def _handle_app_error(_request: Request, exc: AppError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.code, "message": exc.message},
        )

    app.include_router(router)
    return app


app = create_app()
