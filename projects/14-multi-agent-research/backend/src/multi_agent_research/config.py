"""Cấu hình trung tâm cho Mini Anthropic Multi-Agent Research (Repo 14)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
RUNTIME_DIR = BACKEND_DIR / "runtime"

# Tải biến môi trường từ backend/.env nếu có (không bao giờ in khóa ra log)
load_dotenv(BACKEND_DIR / ".env", override=False)


def _parse_origins() -> list[str]:
    raw = os.getenv("MAY_CREW_ALLOWED_ORIGINS", "")
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return [str(item) for item in parsed]
        except json.JSONDecodeError:
            pass
    return [
        "http://127.0.0.1:5189",
        "http://localhost:5189",
        "http://127.0.0.1:8024",
        "http://localhost:8024",
    ]


@dataclass(slots=True)
class Settings:
    """Cấu hình Model Routing 2 tầng (Lead 70B + Worker 8B) và giới hạn an toàn."""

    cf_account_id: str = field(default_factory=lambda: os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip())
    cf_api_token: str = field(default_factory=lambda: os.getenv("CLOUDFLARE_API_TOKEN", "").strip())
    cf_lead_model: str = field(
        default_factory=lambda: os.getenv(
            "MAY_CREW_LEAD_MODEL",
            os.getenv("MAY_CREW_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast"),
        ).strip()
    )
    cf_worker_model: str = field(
        default_factory=lambda: os.getenv(
            "MAY_CREW_WORKER_MODEL",
            "@cf/meta/llama-3.1-8b-instruct-fast",
        ).strip()
    )
    db_path: Path = field(
        default_factory=lambda: Path(
            os.getenv("MAY_CREW_DB_PATH", str(RUNTIME_DIR / "may_crew.sqlite3"))
        )
    )
    allowed_origins: list[str] = field(default_factory=_parse_origins)
    tool_timeout_seconds: float = 8.0
    llm_timeout_seconds: float = 25.0
    max_agent_iterations: int = 2
    max_subagents: int = 5
    max_followup_rounds: int = 1
    max_revisions: int = 1
    grounding_approve_threshold: int = 80

    @property
    def cloudflare_ai_ready(self) -> bool:
        return bool(self.cf_account_id and self.cf_api_token)

    @property
    def cloudflare_openai_base_url(self) -> str:
        return f"https://api.cloudflare.com/client/v4/accounts/{self.cf_account_id}/ai/v1"


def get_settings() -> Settings:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    return Settings()
