"""Giới hạn và cấu hình do server chọn; không nhận model URL từ request."""

from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RAG_", env_file=BACKEND_ROOT / ".env", extra="ignore"
    )
    cloudflare_account_id: str = ""
    cloudflare_api_token: SecretStr = SecretStr("")
    cloudflare_proxy_url: SecretStr = SecretStr("")
    cloudflare_use_environment_proxy: bool = True
    cloudflare_model: str = "@cf/qwen/qwen3.8-27b"
    cloudflare_embedding_model: str = "@cf/baai/bge-m3"
    cloudflare_reranker_model: str = "@cf/baai/bge-reranker-base"
    reranker_enabled: bool = False
    reranker_timeout_seconds: float = Field(default=10, ge=1, le=30)
    cloudflare_max_tokens: int = Field(default=1800, ge=256, le=4096)
    max_tool_calls: int = 0
    default_retrieval: Literal["cloudflare", "tfidf", "sentence_transformers"] = "cloudflare"
    default_generation: Literal["cloudflare", "extractive", "ollama"] = "cloudflare"
    allow_offline_modes: bool = False
    cookie_secure: bool = False
    session_hours: int = Field(default=24, ge=1, le=168)
    database_path: Path = BACKEND_ROOT / "runtime" / "rag.sqlite3"
    model_directory: Path = BACKEND_ROOT / "runtime" / "embedding-model"
    embedding_model: str = "intfloat/multilingual-e5-small"
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = ""
    reply_timeout_seconds: float = Field(default=45, ge=1, le=120)
    lease_seconds: int = Field(default=150, ge=130, le=600)
    chunk_size: int = Field(default=800, ge=200, le=1500)
    chunk_overlap: int = Field(default=120, ge=0, le=500)
    context_chars: int = Field(default=5000, ge=1000, le=10000)
    max_documents: int = Field(default=40, ge=1, le=100)
    max_chunks: int = Field(default=1000, ge=20, le=2000)
    max_workspace_chars: int = Field(default=400000, ge=1000, le=1000000)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    allowed_origins: list[str] = [
        "http://127.0.0.1:5175",
        "http://localhost:5175",
        "http://127.0.0.1:8011",
        "http://localhost:8011",
    ]
    allowed_hosts: list[str] = ["127.0.0.1", "localhost"]

    @field_validator("database_path", "model_directory")
    @classmethod
    def resolve_path(cls, value):
        return value if value.is_absolute() else (BACKEND_ROOT / value).resolve()

    @model_validator(mode="after")
    def valid_overlap(self):
        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("Overlap phải nhỏ hơn kích thước chunk.")
        return self
