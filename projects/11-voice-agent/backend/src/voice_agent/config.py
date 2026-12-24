"""Cấu hình ứng dụng Mây Voice (đọc từ biến môi trường VOICE_* và backend/.env)."""

from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="VOICE_",
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = f"sqlite:///{BACKEND_ROOT / 'runtime' / 'voice.sqlite3'}"
    allowed_origins: List[str] = [
        "http://127.0.0.1:5185",
        "http://localhost:5185",
        "http://127.0.0.1:8020",
        "http://localhost:8020",
    ]
    cloudflare_account_id: str = ""
    cloudflare_api_token: str = ""
    cloudflare_asr_model: str = "@cf/openai/whisper-large-v3-turbo"
    cloudflare_llm_model: str = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
    default_tts_voice: str = "vi-VN-HoaiMyNeural"
    livekit_url: str = "ws://127.0.0.1:7880"
    livekit_api_key: str = "devkey"
    livekit_api_secret: str = "secret"
    provider_timeout_seconds: float = 25.0
    max_audio_bytes: int = 8 * 1024 * 1024

    def cloudflare_configured(self) -> bool:
        return bool(self.cloudflare_account_id.strip() and self.cloudflare_api_token.strip())
