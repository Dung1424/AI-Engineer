"""Đọc cấu hình một lần; request không được chọn URL hoặc tên model tùy ý."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SUPPORT_", env_file=BACKEND_ROOT / ".env", extra="ignore"
    )
    database_path: Path = BACKEND_ROOT / "runtime" / "support.sqlite3"
    default_provider: Literal["cloudflare", "ollama", "demo"] = "cloudflare"
    cloudflare_account_id: str = Field(default="", pattern=r"^([a-fA-F0-9]{32})?$")
    cloudflare_api_token: SecretStr = Field(default_factory=lambda: SecretStr(""))
    cloudflare_model: str = Field(default="@cf/zai-org/glm-4.7-flash", min_length=1, max_length=160)
    cloudflare_max_tokens: int = Field(default=2048, ge=128, le=4096)
    cloudflare_use_environment_proxy: bool = True
    cloudflare_proxy_url: SecretStr = Field(default_factory=lambda: SecretStr(""))
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = ""
    reply_timeout_seconds: float = Field(default=45, ge=1, le=120)
    max_model_rounds: int = Field(default=4, ge=1, le=8)
    max_tool_calls: int = Field(default=6, ge=1, le=10)
    max_concurrent_model_calls: int = Field(default=2, ge=1, le=8)
    order_context_ttl_seconds: int = Field(default=1800, ge=60, le=86400)
    max_catalogue_chars: int = Field(default=12000, ge=1000, le=40000)
    turn_lease_seconds: int = Field(default=150, ge=130, le=600)
    session_seconds: int = Field(default=28800, ge=60, le=604800)
    preauth_seconds: int = Field(default=600, ge=60, le=1800)
    cookie_secure: bool = False
    sqlite_busy_timeout_ms: int = Field(default=5000, ge=0, le=30000)
    auth_login_limit: int = Field(default=20, ge=1, le=100)
    auth_register_limit: int = Field(default=5, ge=1, le=30)
    auth_bootstrap_limit: int = Field(default=60, ge=1, le=300)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    allowed_origins: list[str] = [
        "http://127.0.0.1:5174",
        "http://localhost:5174",
        "http://127.0.0.1:8010",
        "http://localhost:8010",
    ]

    @field_validator("database_path")
    @classmethod
    def resolve_database_path(cls, value):
        return value if value.is_absolute() else (BACKEND_ROOT / value).resolve()
