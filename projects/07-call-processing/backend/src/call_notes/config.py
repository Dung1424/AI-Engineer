from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CALL_", env_file=BACKEND_ROOT / ".env", extra="ignore"
    )
    database_path: Path = BACKEND_ROOT / "runtime/calls.sqlite3"
    ffmpeg_path: str = "ffmpeg"
    ffprobe_path: str = "ffprobe"
    cloudflare_account_id: str = ""
    cloudflare_api_token: SecretStr = SecretStr("")
    cloudflare_asr_model: str = "@cf/openai/whisper-large-v3-turbo"
    cloudflare_llm_model: str = "@cf/meta/llama-3.1-8b-instruct-fast"
    cloudflare_timeout_seconds: float = Field(default=60.0, ge=5.0, le=180.0)
    cloudflare_use_environment_proxy: bool = True
    cloudflare_proxy_url: SecretStr = SecretStr("")
    # Upload xong tự chép lời + phân tích QA bằng Cloudflare (không cần chọn engine).
    auto_process_uploads: bool = True
    cookie_secure: bool = False
    session_hours: int = Field(default=24, ge=1, le=168)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    allowed_origins: list[str] = [
        "http://127.0.0.1:5181",
        "http://localhost:5181",
        "http://127.0.0.1:8016",
        "http://localhost:8016",
    ]
    allowed_hosts: list[str] = ["127.0.0.1", "localhost"]

    @field_validator("database_path")
    @classmethod
    def absolute_path(cls, value):
        return value if value.is_absolute() else (BACKEND_ROOT / value).resolve()
