"""REST API cho Mây Voice: workspace, cuộc gọi, lượt thoại text, TTS preview và xuất biên bản."""

from fastapi import APIRouter, Query, Request
from fastapi.responses import PlainTextResponse, Response

from voice_agent.domain.schemas import StartCallInput, TextTurnInput
from voice_agent.domain.speech import clean_for_speech

router = APIRouter(prefix="/api")


@router.get("/health/ready")
def health_ready(request: Request):
    request.app.state.store.check_ready()
    return {"status": "ready", "database": "connected", "scope": "local_workspace"}


@router.get("/provider")
def provider_info(request: Request):
    return request.app.state.service.provider_status()


@router.get("/workspace")
def get_workspace(request: Request):
    return request.app.state.service.workspace()


@router.post("/workspace/reset")
def reset_workspace(request: Request):
    return request.app.state.service.reset_workspace()


@router.post("/calls", status_code=201)
def start_call(payload: StartCallInput, request: Request):
    call = request.app.state.service.start_call(
        caller_name=payload.caller_name,
        mode=payload.mode,
        voice=payload.voice,
    )
    return {"call": call, "workspace": request.app.state.service.workspace()}


@router.get("/calls/{call_id}")
def get_call(call_id: str, request: Request):
    return request.app.state.service.get_call(call_id)


@router.post("/calls/{call_id}/text-turn")
async def post_text_turn(call_id: str, payload: TextTurnInput, request: Request):
    service = request.app.state.service
    user_turn, assistant_turn, clauses, transferred = await service.process_text_turn(
        call_id=call_id,
        user_text=payload.text,
        stt_ms=0,
    )
    return {
        "user_turn": user_turn,
        "assistant_turn": assistant_turn,
        "clauses": clauses,
        "transferred": transferred,
        "call": service.get_call(call_id),
        "workspace": service.workspace(),
    }


@router.post("/calls/{call_id}/livekit-token")
async def create_livekit_token(call_id: str, request: Request):
    service = request.app.state.service
    livekit_mgr = request.app.state.livekit
    call = service.get_call(call_id)
    await livekit_mgr.ensure_agent_joined(call_id)
    creds = livekit_mgr.create_caller_token(call_id, call["caller_name"])
    return {**creds, "call": call}


@router.post("/calls/{call_id}/end")
async def end_call(call_id: str, request: Request):
    service = request.app.state.service
    if getattr(request.app.state, "livekit", None):
        await request.app.state.livekit.close_session(call_id)
    ended = service.end_call(call_id)
    return {"call": ended, "workspace": service.workspace()}


@router.get("/calls/{call_id}/export")
def export_call(
    call_id: str,
    request: Request,
    export_format: str = Query(default="markdown", alias="format"),
):
    service = request.app.state.service
    if export_format == "json":
        return service.get_call(call_id)
    md = service.export_markdown(call_id)
    return PlainTextResponse(
        content=md,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{call_id}.md"'},
    )


@router.post("/tts/preview")
async def tts_preview(payload: TextTurnInput, request: Request, voice: str = "vi-VN-HoaiMyNeural"):
    audio_bytes, mime_type = await request.app.state.speech.synthesize_clause(
        clean_for_speech(payload.text), voice=voice
    )
    return Response(content=audio_bytes, media_type=mime_type)
