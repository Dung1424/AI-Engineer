from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="AGENT_", env_file=BACKEND_ROOT / ".env", extra="ignore"
    )
    database_path: Path = BACKEND_ROOT / "runtime/tasks.sqlite3"
    checkpoint_path: Path = BACKEND_ROOT / "runtime/checkpoints.sqlite3"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = ""
    provider_timeout_seconds: float = Field(default=45, ge=1, le=90)
    allowed_origins: list[str] = [
        f"http://{host}:{port}" for host in ("127.0.0.1", "localhost") for port in (8019, 5184)
    ]

    @field_validator("database_path", "checkpoint_path")
    @classmethod
    def absolute_path(cls, value):
        return value if value.is_absolute() else (BACKEND_ROOT / value).resolve()

    @field_validator("ollama_base_url")
    @classmethod
    def local_provider(cls, value):
        url = urlsplit(value)
        if (
            url.scheme != "http"
            or url.hostname not in {"localhost", "127.0.0.1"}
            or url.username
            or url.password
            or url.path not in {"", "/"}
            or url.query
            or url.fragment
        ):
            raise ValueError(
                "Ollama phải là HTTP loopback, không kèm thông tin đăng nhập hoặc path."
            )
        return value.rstrip("/")
