from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SEARCH_", env_file=BACKEND_ROOT / ".env", extra="ignore"
    )
    database_path: Path = BACKEND_ROOT / "runtime/search.sqlite3"
    model_directory: Path = BACKEND_ROOT / "runtime/models"
    worker_timeout_seconds: int = Field(default=120, ge=10, le=300)
    allowed_origins: list[str] = [
        "http://127.0.0.1:5179",
        "http://localhost:5179",
        "http://127.0.0.1:8014",
        "http://localhost:8014",
    ]

    @field_validator("database_path", "model_directory")
    @classmethod
    def absolute_path(cls, value):
        return value if value.is_absolute() else (BACKEND_ROOT / value).resolve()
