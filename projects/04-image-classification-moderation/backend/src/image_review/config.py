from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="LENS_", env_file=BACKEND_ROOT / ".env", extra="ignore"
    )
    database_path: Path = BACKEND_ROOT / "runtime/lens.sqlite3"
    model_directory: Path = BACKEND_ROOT / "runtime/classifier"
    safety_directory: Path = BACKEND_ROOT / "runtime/safety-model"
    safety_enabled: bool = False
    analysis_timeout_seconds: int = Field(default=45, ge=5, le=120)
    max_images: int = Field(default=60, ge=1, le=100)
    allowed_origins: list[str] = [
        "http://127.0.0.1:5178",
        "http://localhost:5178",
        "http://127.0.0.1:8013",
        "http://localhost:8013",
    ]

    @field_validator("database_path", "model_directory", "safety_directory")
    @classmethod
    def absolute_path(cls, value):
        return value if value.is_absolute() else (BACKEND_ROOT / value).resolve()
