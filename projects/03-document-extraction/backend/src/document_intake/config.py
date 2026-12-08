from pathlib import Path

from pydantic import Field, field_validator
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
    allowed_origins: list[str] = [
        "http://127.0.0.1:5177",
        "http://localhost:5177",
        "http://127.0.0.1:8012",
        "http://localhost:8012",
    ]

    @field_validator("database_path")
    @classmethod
    def resolve_path(cls, value):
        return value if value.is_absolute() else (BACKEND_ROOT / value).resolve()
