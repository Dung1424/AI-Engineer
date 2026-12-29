"""Cấu hình môi trường cho Mây Guard (AI Code Reviewer, Security Auditor & MCP Server)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent
RUNTIME_DIR = BACKEND_DIR / "runtime"

DEFAULT_CODE_MODEL = "@cf/qwen/qwen2.5-coder-32b-instruct"
DEFAULT_OVERVIEW_MODEL = "@cf/meta/llama-3.3-70b-instruct-fp8-fast"


def _load_dotenv_file(env_path: Path) -> None:
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv_file(BACKEND_DIR / ".env")
_load_dotenv_file(PROJECT_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    db_path: Path
    allowed_origins: list[str]
    cf_account_id: str
    cf_api_token: str
    cf_model: str = DEFAULT_CODE_MODEL
    cf_overview_model: str = DEFAULT_OVERVIEW_MODEL
    llm_timeout_s: float = 40.0

    @property
    def cf_code_model(self) -> str:
        return self.cf_model

    @property
    def has_cloudflare_ai(self) -> bool:
        return bool(self.cf_account_id and self.cf_api_token)


def load_settings() -> Settings:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    db_path = Path(
        os.environ.get("CODE_REVIEWER_DB_PATH", str(RUNTIME_DIR / "reviews.sqlite3"))
    )
    raw_origins = os.environ.get("CODE_REVIEWER_ALLOWED_ORIGINS", "")
    if raw_origins:
        try:
            origins = json.loads(raw_origins)
        except json.JSONDecodeError:
            origins = [o.strip() for o in raw_origins.split(",") if o.strip()]
    else:
        origins = [
            "http://127.0.0.1:5187",
            "http://localhost:5187",
            "http://127.0.0.1:8023",
            "http://localhost:8023",
        ]

    # Model Routing chuẩn: Qwen2.5-Coder 32B soi mã nguồn sâu + Llama 3.3 70B viết Tổng quan nhanh
    code_model = os.environ.get("CLOUDFLARE_CODE_MODEL", DEFAULT_CODE_MODEL).strip() or DEFAULT_CODE_MODEL
    overview_model = (
        os.environ.get("CLOUDFLARE_OVERVIEW_MODEL")
        or os.environ.get("CLOUDFLARE_MODEL")
        or DEFAULT_OVERVIEW_MODEL
    ).strip()

    return Settings(
        db_path=db_path,
        allowed_origins=origins,
        cf_account_id=os.environ.get("CLOUDFLARE_ACCOUNT_ID", "").strip(),
        cf_api_token=os.environ.get("CLOUDFLARE_API_TOKEN", "").strip(),
        cf_model=code_model,
        cf_overview_model=overview_model,
        llm_timeout_s=float(os.environ.get("CODE_REVIEWER_LLM_TIMEOUT_S", "40")),
    )
