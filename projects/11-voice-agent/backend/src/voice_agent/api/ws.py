"""WebSocket full-duplex cho cuộc gọi thời gian thực: Streaming TTS từng vế câu + Hủy lượt tức thì (Barge-in)."""

import asyncio
import base64
import time
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from voice_agent.domain.errors import AppError

ws_router = APIRouter()


@ws_router.websocket("/ws/calls/{call_id}")
async def call_websocket(websocket: WebSocket, call_id: str):
    service = websocket.app.state.service
    try:
        call_detail = service.get_call(call_id)
    except AppError:
        await websocket.close(code=4404, reason="Call not found")
        return

    await websocket.accept()
    await websocket.send_json(
        {
            "type": "session_ready",
            "call": call_detail,
            "workspace": service.workspace(),
        }
    )

    active_task: Optional[asyncio.Task] = None
    cancel_event = asyncio.Event()

    async def cancel_active_turn(heard_text: Optional[str] = None, record_barge_in: bool = True):
        nonlocal active_task
        cancel_event.set()
        if active_task is not None and not active_task.done():
            active_task.cancel()
            try:
                await active_task
            except (asyncio.CancelledError, Exception):
                pass
        active_task = None
        if record_barge_in:
            service.store.mark_last_assistant_interrupted(call_id, heard_text)
            updated = service.get_call(call_id)
            await websocket.send_json(
                {
                    "type": "barge_in_ack",
                    "barge_in_count": updated["barge_in_count"],
                    "call": updated,
                }
            )

    async def handle_utterance(
        user_text: Optional[str],
        audio_b64: Optional[str],
        voice_override: Optional[str],
        local_cancel: asyncio.Event,
    ):
        try:
            call_now = service.get_call(call_id)
            voice = voice_override or call_now["voice"]
            turn_start = time.monotonic()
            stt_ms = 0

            if audio_b64:
                await websocket.send_json({"type": "state", "state": "transcribing"})
                raw_audio = base64.b64decode(audio_b64)
                t_stt = time.monotonic()
                user_text = await service.speech.transcribe(raw_audio, language="vi")
                stt_ms = int(round((time.monotonic() - t_stt) * 1000))
                if local_cancel.is_set():
                    return
                if not user_text:
                    await websocket.send_json(
                        {
                            "type": "notice",
                            "message": "Chưa nghe rõ tiếng nói; anh chị thử nói gần micro hơn hoặc bấm kịch bản mẫu.",
                        }
                    )
                    await websocket.send_json({"type": "state", "state": "idle"})
                    return

            cleaned_user = (user_text or "").strip()
            if not cleaned_user:
                await websocket.send_json({"type": "state", "state": "idle"})
                return

            await websocket.send_json(
                {
                    "type": "user_transcript",
                    "text": cleaned_user,
                    "stt_ms": stt_ms,
                }
            )
            await websocket.send_json({"type": "state", "state": "thinking"})

            user_turn, assistant_turn, clauses, transferred = await service.process_text_turn(
                call_id=call_id,
                user_text=cleaned_user,
                stt_ms=stt_ms,
            )
            if local_cancel.is_set():
                return

            await websocket.send_json(
                {
                    "type": "assistant_response",
                    "user_turn": user_turn,
                    "assistant_turn": assistant_turn,
                    "transferred": transferred,
                    "total_clauses": len(clauses),
                    "call": service.get_call(call_id),
                    "workspace": service.workspace(),
                }
            )
            await websocket.send_json({"type": "state", "state": "speaking"})

            # Stream từng vế câu sang TTS để giảm thời gian chờ âm thanh đầu tiên (TTFA)
            tts_first_ms = 0
            for idx, clause in enumerate(clauses):
                if local_cancel.is_set():
                    return
                t_clause = time.monotonic()
                audio_bytes, mime_type = await service.speech.synthesize_clause(clause, voice=voice)
                clause_ms = int(round((time.monotonic() - t_clause) * 1000))
                if idx == 0:
                    tts_first_ms = clause_ms
                if local_cancel.is_set():
                    return
                await websocket.send_json(
                    {
                        "type": "audio_chunk",
                        "turn_id": assistant_turn["id"],
                        "clause_index": idx,
                        "total_clauses": len(clauses),
                        "text": clause,
                        "audio_base64": (
                            base64.b64encode(audio_bytes).decode("ascii") if audio_bytes else ""
                        ),
                        "mime_type": mime_type,
                        "clause_ms": clause_ms,
                    }
                )

            if local_cancel.is_set():
                return

            total_ms = int(round((time.monotonic() - turn_start) * 1000))
            final_latency = {
                "stt_ms": stt_ms,
                "llm_ms": assistant_turn["latency"].get("llm_ms", 0),
                "tts_first_ms": tts_first_ms,
                "total_ms": total_ms,
            }
            service.update_turn_latency(call_id, assistant_turn["id"], final_latency)
            updated_call = service.get_call(call_id)
            await websocket.send_json(
                {
                    "type": "turn_complete",
                    "turn_id": assistant_turn["id"],
                    "latency": final_latency,
                    "transferred": transferred,
                    "call": updated_call,
                    "workspace": service.workspace(),
                }
            )
            await websocket.send_json(
                {"type": "state", "state": "transferred" if transferred else "idle"}
            )
        except asyncio.CancelledError:
            return
        except AppError as err:
            await websocket.send_json({"type": "error", "code": err.code, "message": err.message})
            await websocket.send_json({"type": "state", "state": "idle"})
        except Exception as err:
            await websocket.send_json(
                {
                    "type": "error",
                    "code": "turn_failed",
                    "message": f"Lỗi xử lý lượt thoại: {type(err).__name__}",
                }
            )
            await websocket.send_json({"type": "state", "state": "idle"})

    try:
        while True:
            payload = await websocket.receive_json()
            msg_type = payload.get("type")

            if msg_type == "barge_in":
                await cancel_active_turn(
                    heard_text=payload.get("heard_text"),
                    record_barge_in=True,
                )
                await websocket.send_json({"type": "state", "state": "listening"})

            elif msg_type in ("audio_utterance", "text_utterance"):
                # Nếu vẫn đang phát lượt cũ thì tự động ngắt sạch trước khi xử lý lượt mới
                if active_task is not None and not active_task.done():
                    await cancel_active_turn(
                        heard_text=payload.get("heard_text"),
                        record_barge_in=True,
                    )
                cancel_event = asyncio.Event()
                active_task = asyncio.create_task(
                    handle_utterance(
                        user_text=payload.get("text") if msg_type == "text_utterance" else None,
                        audio_b64=payload.get("audio_base64")
                        if msg_type == "audio_utterance"
                        else None,
                        voice_override=payload.get("voice"),
                        local_cancel=cancel_event,
                    )
                )

            elif msg_type == "end_call":
                await cancel_active_turn(record_barge_in=False)
                ended = service.end_call(call_id)
                await websocket.send_json(
                    {
                        "type": "call_ended",
                        "call": ended,
                        "workspace": service.workspace(),
                    }
                )
                await websocket.send_json({"type": "state", "state": ended["status"]})

            elif msg_type == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        await cancel_active_turn(record_barge_in=False)
