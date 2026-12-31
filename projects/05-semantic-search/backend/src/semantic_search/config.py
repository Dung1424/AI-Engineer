from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="SEARCH_", env_file=BACKEND_ROOT / ".env", extra="ignore"
    )
    database_path: Path = BACKEND_ROOT / "runtime/search.sqlite3"
    model_directory: Path = BACKEND_ROOT / "runtime/models"
    worker_timeout_seconds: int = Field(default=120, ge=10, le=300)
    persistent_worker_enabled: bool = True
    auto_index_on_write: bool = True
    multi_region_indexing: bool = True
    translator_enabled: bool = True
    vision_enabled: bool = True
    max_texts: int = Field(default=40, ge=10, le=500)
    max_images: int = Field(default=200, ge=24, le=1000)
    # Ngưỡng liên quan mặc định theo từng không gian (đã đo trên MiniLM 384d & OpenCLIP 512d).
    text_min_score: float = Field(default=0.32, ge=-1.0, le=1.0)
    image_desc_min_score: float = Field(default=0.255, ge=-1.0, le=1.0)
    image_visual_min_score: float = Field(default=0.66, ge=-1.0, le=1.0)
    lexical_min_bm25: float = Field(default=1.2, ge=0.0, le=20.0)
    gemini_api_key: SecretStr = SecretStr("")
    gemini_vision_model: str = "gemini-flash-lite-latest"
    cloudflare_account_id: str = ""
    cloudflare_api_token: SecretStr = SecretStr("")
    cloudflare_translation_model: str = "@cf/meta/llama-3.1-8b-instruct-fast"
    cloudflare_vision_model: str = "@cf/meta/llama-4-scout-17b-16e-instruct"
    cloudflare_use_environment_proxy: bool = True
    cloudflare_proxy_url: SecretStr = SecretStr("")
    translator_timeout_seconds: float = Field(default=15.0, ge=2.0, le=60.0)
    vision_timeout_seconds: float = Field(default=20.0, ge=3.0, le=60.0)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    allowed_origins: list[str] = [
        "http://127.0.0.1:5179",
        "http://localhost:5179",
        "http://127.0.0.1:8014",
        "http://localhost:8014",
    ]
    allowed_hosts: list[str] = ["127.0.0.1", "localhost"]

    @field_validator("database_path", "model_directory")
    @classmethod
    def absolute_path(cls, value):
        return value if value.is_absolute() else (BACKEND_ROOT / value).resolve()
