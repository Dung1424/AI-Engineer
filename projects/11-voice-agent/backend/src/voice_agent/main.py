"""Điểm khởi tạo ứng dụng FastAPI cho Mây Voice (Repo 11)."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from voice_agent.api.routes import router
from voice_agent.api.ws import ws_router
from voice_agent.config import Settings
from voice_agent.domain.errors import AppError
from voice_agent.providers.agent import VoiceAgentBrain
from voice_agent.providers.speech import SpeechProvider
from voice_agent.repositories.store import Store
from voice_agent.services.livekit_worker import LiveKitCallManager
from voice_agent.services.voice_service import VoiceService


def create_app(
    settings: Settings = None,
    stt_transport=None,
    llm_transport=None,
    tts_override=None,
) -> FastAPI:
    cfg = settings or Settings()
    store = Store(cfg.database_url)
    speech = SpeechProvider(cfg, transport=stt_transport, tts_override=tts_override)
    brain = VoiceAgentBrain(cfg, transport=llm_transport)
    service = VoiceService(cfg, store, speech, brain)
    livekit_manager = LiveKitCallManager(cfg, service)
    service.livekit = livekit_manager

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        try:
            yield
        finally:
            await livekit_manager.close_all()

    application = FastAPI(
        title="Mây Voice · Tổng đài AI đàm thoại 2 chiều (LiveKit WebRTC)",
        version="0.2.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    application.state.settings = cfg
    application.state.store = store
    application.state.speech = speech
    application.state.brain = brain
    application.state.service = service
    application.state.livekit = livekit_manager

    application.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.allowed_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(_request: Request, _exc: RequestValidationError):
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "invalid_input",
                    "message": "Dữ liệu không đúng định dạng hoặc vượt giới hạn.",
                }
            },
        )

    application.include_router(router)
    application.include_router(ws_router)
    return application


app = create_app()
