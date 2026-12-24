"""Dịch vụ điều phối cuộc gọi, lượt thoại, trạng thái AI và xuất biên bản cuộc gọi."""

import time
from typing import Dict, List, Tuple

from voice_agent.domain.errors import AppError
from voice_agent.domain.schemas import ENGINE, TOOL_MODELS
from voice_agent.domain.speech import clean_for_speech, split_into_clauses


class VoiceService:
    def __init__(self, settings, store, speech, brain, livekit=None):
        self.settings = settings
        self.store = store
        self.speech = speech
        self.brain = brain
        self.livekit = livekit

    def provider_status(self) -> dict:
        cf_ready = self.settings.cloudflare_configured()
        lk_ready = bool(self.livekit and self.livekit.is_available())
        return {
            "engine": ENGINE,
            "tools_count": len(TOOL_MODELS),
            "cloudflare_available": cf_ready,
            "livekit_available": lk_ready,
            "livekit_url": self.settings.livekit_url,
            "vad_engine": "Silero VAD (Server-side WebRTC)" if lk_ready else "Browser RMS VAD",
            "asr_model": self.settings.cloudflare_asr_model,
            "llm_model": self.settings.cloudflare_llm_model,
            "tts_engine": "Google Neural TTS (vi) + Edge-TTS / macOS fallback",
            "default_voice": self.settings.default_tts_voice,
            "message": (
                f"LiveKit WebRTC + Silero VAD + Cloudflare Llama 3.3 70B sẵn sàng ({len(TOOL_MODELS)} công cụ)."
                if lk_ready and cf_ready
                else f"Cloudflare Whisper + Llama 3.3 70B + Google Neural TTS sẵn sàng ({len(TOOL_MODELS)} công cụ)."
                if cf_ready
                else "Chưa cấu hình Cloudflare AI; có thể chạy Luồng mẫu offline + TTS."
            ),
        }

    def workspace(self) -> dict:
        return self.store.workspace()

    def reset_workspace(self) -> dict:
        self.store.reset()
        return self.store.workspace()

    def start_call(self, caller_name: str, mode: str, voice: str) -> dict:
        if mode == "cloudflare" and not self.settings.cloudflare_configured():
            mode = "demo"
        call = self.store.create_call(caller_name=caller_name, mode=mode, voice=voice)
        greeting = (
            "Dạ tổng đài AI Mây Voice xin chào anh chị ạ. Em có thể hỗ trợ anh chị tra cứu đơn hàng, "
            "đặt lịch kỹ thuật viên hoặc tạo yêu cầu hoàn tiền, anh chị cứ nói yêu cầu nhé."
        )
        self.store.add_turn(
            call["id"],
            role="assistant",
            text_value=greeting,
            spoken_text=clean_for_speech(greeting),
        )
        return self.store.get_call(call["id"])

    def get_call(self, call_id: str) -> dict:
        return self.store.get_call(call_id)

    async def process_text_turn(
        self, call_id: str, user_text: str, stt_ms: int = 0
    ) -> Tuple[dict, dict, List[str], bool]:
        """Xử lý 1 lượt lời nói (đã có text), gọi Agent + Tool và trả về danh sách vế câu để phát TTS."""
        call_detail = self.store.get_call(call_id)
        if call_detail["status"] in ("ended", "transferred"):
            raise AppError(
                "call_closed",
                "Cuộc gọi này đã kết thúc hoặc đã chuyển máy sang nhân viên thật. Hãy bắt đầu cuộc gọi mới.",
                409,
            )

        user_turn = self.store.add_turn(call_id, role="user", text_value=user_text)

        t0 = time.monotonic()
        reply_text, tool_calls, security_flags, transferred = await self.brain.respond(
            call=call_detail,
            history=call_detail["turns"],
            user_text=user_text,
            store=self.store,
        )
        llm_ms = int(round((time.monotonic() - t0) * 1000))

        spoken = clean_for_speech(reply_text)
        clauses = split_into_clauses(reply_text)
        latency: Dict[str, int] = {
            "stt_ms": stt_ms,
            "llm_ms": llm_ms,
            "tts_first_ms": 0,
            "total_ms": stt_ms + llm_ms,
        }
        assistant_turn = self.store.add_turn(
            call_id,
            role="assistant",
            text_value=reply_text,
            spoken_text=spoken,
            tool_calls=tool_calls,
            security_flags=security_flags,
            latency=latency,
        )
        if transferred:
            fresh = self.store.get_call(call_id)
            summary = self.brain.build_post_call_summary(fresh)
            self.store.update_call_status(call_id, status="transferred", summary=summary)
        return user_turn, assistant_turn, clauses, transferred

    def update_turn_latency(self, call_id: str, turn_id: int, latency: Dict[str, int]):
        from sqlalchemy import select

        from voice_agent.repositories.models import CallTurn
        from voice_agent.repositories.store import encode, write_transaction

        with write_transaction(self.store.sessions) as session:
            row = session.scalars(
                select(CallTurn).where(CallTurn.id == turn_id, CallTurn.call_id == call_id)
            ).first()
            if row:
                row.latency_json = encode(latency)

    def end_call(self, call_id: str) -> dict:
        detail = self.store.get_call(call_id)
        summary = self.brain.build_post_call_summary(detail)
        target_status = "transferred" if detail["status"] == "transferred" else "ended"
        self.store.update_call_status(call_id, status=target_status, summary=summary)
        return self.store.get_call(call_id)

    def export_markdown(self, call_id: str) -> str:
        call = self.store.get_call(call_id)
        summary = call.get("summary") or self.brain.build_post_call_summary(call)
        lines = [
            f"# Biên bản cuộc gọi tổng đài AI — {call['id']}",
            "",
            f"- **Khách hàng:** {call['caller_name']}",
            f"- **Chế độ AI:** {call['mode']} · **Giọng đọc:** `{call['voice']}`",
            f"- **Trạng thái:** {call['status']} · **Số lần ngắt lời (Barge-in):** {call['barge_in_count']}",
            f"- **Bắt đầu:** {call['created_at']}"
            + (f" · **Kết thúc:** {call['ended_at']}" if call.get("ended_at") else ""),
            "",
            "## Tóm tắt hậu kiểm",
            summary,
            "",
            "## Diễn biến hội thoại",
        ]
        for turn in call["turns"]:
            who = "Khách hàng" if turn["role"] == "user" else "Tổng đài AI"
            suffix = " *(bị ngắt lời)*" if turn.get("interrupted") else ""
            lines.append(f"- **{who}{suffix}:** {turn['text']}")
            if turn.get("tool_calls"):
                for tc in turn["tool_calls"]:
                    status_lbl = "Thành công" if tc.get("ok") else "Bị chặn"
                    lines.append(f"  - Tool `{tc['name']}` ({status_lbl}): `{tc.get('arguments')}`")
            if turn.get("security_flags"):
                lines.append("  - Cảnh báo bảo mật: " + "; ".join(turn["security_flags"]))
            lat = turn.get("latency") or {}
            if lat.get("total_ms"):
                lines.append(
                    f"  - Độ trễ: STT {lat.get('stt_ms', 0)}ms · LLM+Tool {lat.get('llm_ms', 0)}ms · "
                    f"TTS câu đầu {lat.get('tts_first_ms', 0)}ms · Tổng {lat.get('total_ms', 0)}ms"
                )
        if call.get("appointments"):
            lines += ["", "## Lịch hẹn đã đặt"]
            for apt in call["appointments"]:
                lines.append(
                    f"- **{apt['id']}** · {apt['customer_name']} ({apt['phone']}) · {apt['slot']} · {apt['reason']}"
                )
        if call.get("refund_requests"):
            lines += ["", "## Phiếu yêu cầu hoàn tiền (Chờ quản lý duyệt)"]
            for ref in call["refund_requests"]:
                lines.append(
                    f"- **{ref['id']}** · Đơn {ref['order_id']} · **{ref['amount_vnd']:,}đ** · {ref['status']}"
                )
        return "\n".join(lines) + "\n"
