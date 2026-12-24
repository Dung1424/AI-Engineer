"""Cấu hình trung tâm cho Mây Vision (Repo 12)."""

import json
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
RUNTIME_ROOT = BACKEND_ROOT / "runtime"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="VISION_",
        env_file=str(BACKEND_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = f"sqlite:///{RUNTIME_ROOT / 'video_analytics.sqlite3'}"
    runtime_dir: str = str(RUNTIME_ROOT)
    allowed_origins: str = '["http://127.0.0.1:5186","http://localhost:5186","http://127.0.0.1:8022","http://localhost:8022"]'
    yolo_model: str = "yolo11s.pt"
    default_target_fps: float = 10.0
    default_confidence: float = 0.28
    max_upload_bytes: int = 80 * 1024 * 1024  # 80 MB

    cloudflare_account_id: str = ""
    cloudflare_api_token: str = ""
    cloudflare_llm_model: str = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"
    provider_timeout_seconds: float = 25.0

    def origins_list(self) -> List[str]:
        try:
            parsed = json.loads(self.allowed_origins)
            if isinstance(parsed, list):
                return [str(item) for item in parsed]
        except Exception:
            pass
        return ["http://127.0.0.1:5186", "http://localhost:5186"]

    def runtime_path(self) -> Path:
        p = Path(self.runtime_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    def cloudflare_configured(self) -> bool:
        return bool(self.cloudflare_account_id.strip() and self.cloudflare_api_token.strip())
