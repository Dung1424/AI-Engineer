from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RECO_", env_file=BACKEND_ROOT / ".env", extra="ignore"
    )
    database_path: Path = BACKEND_ROOT / "runtime/recommendation.sqlite3"
    model_path: Path = BACKEND_ROOT / "runtime/model.json"
    data_directory: Path = BACKEND_ROOT / "data"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    allowed_origins: list[str] = [
        "http://127.0.0.1:5180",
        "http://localhost:5180",
        "http://127.0.0.1:8015",
        "http://localhost:8015",
    ]
    allowed_hosts: list[str] = ["127.0.0.1", "localhost"]

    @field_validator("database_path", "model_path", "data_directory")
    @classmethod
    def absolute_path(cls, value):
        return value if value.is_absolute() else (BACKEND_ROOT / value).resolve()
