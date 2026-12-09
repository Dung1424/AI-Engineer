from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CALL_", env_file=BACKEND_ROOT / ".env", extra="ignore"
    )
    database_path: Path = BACKEND_ROOT / "runtime/calls.sqlite3"
    whisper_directory: Path = BACKEND_ROOT / "runtime/whisper"
    ffmpeg_path: str = "ffmpeg"
    ffprobe_path: str = "ffprobe"
    asr_timeout_seconds: int = Field(default=240, ge=30, le=600)
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:1.5b"
    ollama_timeout_seconds: int = Field(default=120, ge=10, le=300)
    allowed_origins: list[str] = [
        "http://127.0.0.1:5181",
        "http://localhost:5181",
        "http://127.0.0.1:8016",
        "http://localhost:8016",
    ]

    @field_validator("database_path", "whisper_directory")
    @classmethod
    def absolute_path(cls, value):
        return value if value.is_absolute() else (BACKEND_ROOT / value).resolve()

    @field_validator("ollama_url")
    @classmethod
    def loopback_only(cls, value):
        parsed = urlsplit(value)
        if (
            parsed.scheme != "http"
            or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path not in {"", "/"}
        ):
            raise ValueError("Ollama chỉ được dùng qua HTTP loopback trong repo local này.")
        return value.rstrip("/")
