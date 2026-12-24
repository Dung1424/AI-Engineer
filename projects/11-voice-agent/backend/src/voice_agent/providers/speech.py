"""Dịch vụ âm thanh: Cloudflare Whisper v3 Turbo (STT) và Streaming TTS theo từng vế câu (Edge-TTS + macOS Linh fallback)."""

import asyncio
import base64
import re
import shutil
import tempfile
import urllib.parse
from pathlib import Path
from typing import Optional, Tuple

import edge_tts
import httpx

from voice_agent.domain.errors import AppError
from voice_agent.domain.policy import normalize_spoken_transcript

WHISPER_HALLUCINATIONS = [
    r"hãy subscribe",
    r"đăng ký kênh",
    r"cảm ơn các bạn đã theo dõi",
    r"thank you for watching",
    r"subtitle by",
]


def _is_silence_hallucination(text: str) -> bool:
    cleaned = text.strip().casefold()
    if len(cleaned) < 2:
        return True
    return any(re.search(pat, cleaned) for pat in WHISPER_HALLUCINATIONS)


class SpeechProvider:
    """Xử lý STT (Cloudflare Whisper) và TTS streaming theo từng câu (Edge-TTS + macOS Linh nội bộ)."""

    def __init__(self, settings, transport=None, tts_override=None):
        self.settings = settings
        self.transport = transport
        self.tts_override = tts_override
        self._edge_tts_disabled = False

    async def transcribe(self, audio_bytes: bytes, language: str = "vi") -> str:
        """Chuyển đoạn âm thanh khách vừa nói thành văn bản tiếng Việt."""
        if not audio_bytes or len(audio_bytes) < 200:
            return ""
        if len(audio_bytes) > self.settings.max_audio_bytes:
            raise AppError("audio_too_large", "Đoạn ghi âm vượt quá giới hạn 8MB.", 413)
        if not self.settings.cloudflare_configured():
            raise AppError(
                "stt_not_configured",
                "Chưa cấu hình Cloudflare Workers AI (VOICE_CLOUDFLARE_*). Bạn vẫn có thể thử bằng ô nhập thoại hoặc nút kịch bản mẫu.",
                503,
            )
        url = (
            f"https://api.cloudflare.com/client/v4/accounts/{self.settings.cloudflare_account_id.strip()}"
            f"/ai/run/{self.settings.cloudflare_asr_model}"
        )
        payload = {
            "audio": base64.b64encode(audio_bytes).decode("ascii"),
            "task": "transcribe",
            "language": language,
            "initial_prompt": "Tổng đài Mây Voice hỗ trợ đơn hàng ORD-901, ORD-902, ORD-903, ORD-904, hoàn tiền, đặt lịch kỹ thuật, bảo hành.",
        }
        headers = {
            "Authorization": f"Bearer {self.settings.cloudflare_api_token.strip()}",
            "Content-Type": "application/json",
        }
        try:
            async with httpx.AsyncClient(
                timeout=self.settings.provider_timeout_seconds,
                transport=self.transport,
                follow_redirects=False,
            ) as client:
                response = await client.post(url, headers=headers, json=payload)
        except httpx.HTTPError:
            raise AppError(
                "stt_unavailable",
                "Không kết nối được Cloudflare Whisper STT; hãy thử lại hoặc gõ câu thoại nhanh.",
                503,
            ) from None

        if response.status_code != 200:
            raise AppError(
                "stt_unavailable",
                f"Cloudflare Whisper STT trả mã lỗi {response.status_code}.",
                503,
            )

        body = response.json()
        result = body.get("result") if isinstance(body, dict) and "result" in body else body
        if not isinstance(result, dict):
            return ""
        text = str(result.get("text", "")).strip()
        if not text and isinstance(result.get("segments"), list):
            text = " ".join(str(seg.get("text", "")).strip() for seg in result["segments"]).strip()
        if _is_silence_hallucination(text):
            return ""
        return normalize_spoken_transcript(text)

    async def _synthesize_edge_tts(self, text: str, voice: str) -> bytes:
        communicate = edge_tts.Communicate(text, voice)
        chunks = []
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio" and chunk.get("data"):
                chunks.append(chunk["data"])
        return b"".join(chunks)

    async def _synthesize_google_tts(self, text: str) -> bytes:
        """Google Vietnamese Neural TTS (~400ms/câu, giọng tự nhiên mượt hơn nhiều so với macOS say)."""
        # Chia đoạn nhỏ <= 180 ký tự theo đúng giới hạn mỗi request
        parts = []
        remaining = text.strip()
        while remaining:
            if len(remaining) <= 180:
                parts.append(remaining)
                break
            cut = remaining.rfind(" ", 0, 180)
            if cut < 40:
                cut = 180
            parts.append(remaining[:cut].strip())
            remaining = remaining[cut:].strip()

        audio_parts = []
        headers = {"User-Agent": "Mozilla/5.0"}
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
            for part in parts:
                url = "https://translate.google.com/translate_tts?" + urllib.parse.urlencode(
                    {"ie": "UTF-8", "tl": "vi", "client": "tw-ob", "q": part}
                )
                resp = await client.get(url, headers=headers)
                if resp.status_code != 200 or len(resp.content) < 200:
                    return b""
                audio_parts.append(resp.content)
        return b"".join(audio_parts)

    async def _synthesize_macos_say(self, text: str, voice: str) -> bytes:
        """Fallback TTS offline trên macOS bằng giọng tiếng Việt Linh (WAV 16kHz)."""
        if not shutil.which("say"):
            return b""
        rate = "182" if "NamMinh" in voice else "198"
        with tempfile.TemporaryDirectory() as tmpdir:
            wav_path = Path(tmpdir) / "clause.wav"
            proc = await asyncio.create_subprocess_exec(
                "say",
                "-v",
                "Linh",
                "-r",
                rate,
                "--file-format=WAVE",
                "--data-format=LEI16@16000",
                "-o",
                str(wav_path),
                text,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await proc.wait()
            if proc.returncode == 0 and wav_path.is_file():
                return wav_path.read_bytes()
        return b""

    async def synthesize_clause(self, text: str, voice: Optional[str] = None) -> Tuple[bytes, str]:
        """Tổng hợp 1 vế câu ngắn sang audio mượt tự nhiên: Google Vietnamese TTS (~400ms) → Edge-TTS (giọng Nam) → macOS offline."""
        cleaned = text.strip()
        if not cleaned:
            return b"", "audio/mpeg"
        chosen_voice = voice or self.settings.default_tts_voice
        if self.tts_override is not None:
            data = await self.tts_override(cleaned, chosen_voice)
            return data, "audio/mpeg"

        # Nếu chọn giọng Nam Minh, thử Edge-TTS nhanh trước (khi Microsoft không chặn IP)
        if "NamMinh" in chosen_voice and not self._edge_tts_disabled:
            try:
                data = await asyncio.wait_for(
                    self._synthesize_edge_tts(cleaned, chosen_voice),
                    timeout=2.0,
                )
                if data:
                    return data, "audio/mpeg"
            except Exception:
                self._edge_tts_disabled = True

        # Ưu tiên Google Vietnamese Neural TTS (~400ms, mượt tự nhiên, ổn định cao)
        try:
            gdata = await self._synthesize_google_tts(cleaned)
            if gdata:
                return gdata, "audio/mpeg"
        except Exception:
            pass

        # Cuối cùng mới dùng macOS Linh offline khi máy mất mạng
        wav_data = await self._synthesize_macos_say(cleaned, chosen_voice)
        if wav_data:
            return wav_data, "audio/wav"
        return b"", "audio/mpeg"
