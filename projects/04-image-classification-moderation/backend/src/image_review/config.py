from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="LENS_", env_file=BACKEND_ROOT / ".env", extra="ignore"
    )
    database_path: Path = BACKEND_ROOT / "runtime/lens.sqlite3"
    safety_directory: Path = BACKEND_ROOT / "runtime/safety-model"
    safety_enabled: bool = False
    vision_enabled: bool = True
    cloudflare_account_id: str = ""
    cloudflare_api_token: SecretStr = SecretStr("")
    cloudflare_vision_model: str = "@cf/meta/llama-4-scout-17b-16e-instruct"
    cloudflare_use_environment_proxy: bool = True
    cloudflare_proxy_url: SecretStr = SecretStr("")
    vision_timeout_seconds: float = Field(default=35.0, ge=2.0, le=120.0)
    analysis_timeout_seconds: int = Field(default=45, ge=5, le=120)
    async_worker_enabled: bool = True
    job_lease_seconds: int = Field(default=90, ge=15, le=600)
    job_max_attempts: int = Field(default=2, ge=1, le=5)
    max_images: int = Field(default=60, ge=1, le=200)
    cookie_secure: bool = False
    session_hours: int = Field(default=24, ge=1, le=168)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    allowed_origins: list[str] = [
        "http://127.0.0.1:5178",
        "http://localhost:5178",
        "http://127.0.0.1:8013",
        "http://localhost:8013",
    ]
    allowed_hosts: list[str] = ["127.0.0.1", "localhost"]

    @field_validator("database_path", "safety_directory")
    @classmethod
    def absolute_path(cls, value):
        return value if value.is_absolute() else (BACKEND_ROOT / value).resolve()
