from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="INTAKE_", env_file=BACKEND_ROOT / ".env", extra="ignore"
    )
    database_path: Path = BACKEND_ROOT / "runtime" / "intake.sqlite3"
    ocr_enabled: bool = False
    ocr_language: str = "vi"
    parse_timeout_seconds: int = Field(default=90, ge=5, le=180)
    max_documents: int = Field(default=40, ge=1, le=100)
    extraction_mode: Literal["hybrid", "rules"] = "hybrid"
    cloudflare_account_id: str = ""
    cloudflare_api_token: SecretStr = SecretStr("")
    cloudflare_model: str = "@cf/zai-org/glm-4.7-flash"
    cloudflare_max_tokens: int = Field(default=2048, ge=256, le=4096)
    cloudflare_use_environment_proxy: bool = True
    cloudflare_proxy_url: SecretStr = SecretStr("")
    reply_timeout_seconds: float = Field(default=45, ge=1, le=120)
    cookie_secure: bool = False
    session_hours: int = Field(default=24, ge=1, le=168)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    allowed_origins: list[str] = [
        "http://127.0.0.1:5177",
        "http://localhost:5177",
        "http://127.0.0.1:8012",
        "http://localhost:8012",
    ]
    allowed_hosts: list[str] = ["127.0.0.1", "localhost"]

    @field_validator("database_path")
    @classmethod
    def resolve_path(cls, value):
        return value if value.is_absolute() else (BACKEND_ROOT / value).resolve()
