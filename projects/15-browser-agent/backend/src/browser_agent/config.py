"""Cấu hình trung tâm cho Mây Pilot — Web Browser Automation Agent (Repo 15)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
RUNTIME_DIR = BACKEND_DIR / "runtime"
SCREENSHOTS_DIR = RUNTIME_DIR / "screenshots"
PROFILES_DIR = RUNTIME_DIR / "browser_profiles"

load_dotenv(BACKEND_DIR / ".env", override=False)


def _parse_origins() -> list[str]:
    raw = os.getenv("MAY_PILOT_ALLOWED_ORIGINS", "")
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return [str(item) for item in parsed]
        except json.JSONDecodeError:
            pass
    return [
        "http://127.0.0.1:5190",
        "http://localhost:5190",
        "http://127.0.0.1:8025",
        "http://localhost:8025",
    ]


def detect_installed_browsers() -> dict[str, str]:
    """Phát hiện các trình duyệt nhân Chromium đã cài sẵn trên máy (không cần tải thêm 180MB)."""

    candidates = {
        "chrome": [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/usr/bin/google-chrome",
            "/usr/bin/chromium",
        ],
        "coccoc": [
            "/Applications/CocCoc.app/Contents/MacOS/CocCoc",
        ],
        "edge": [
            "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        ],
        "brave": [
            "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        ],
    }
    found: dict[str, str] = {}
    for key, paths in candidates.items():
        for p in paths:
            if Path(p).exists():
                found[key] = p
                break
    return found


@dataclass(slots=True)
class Settings:
    """Thông số vận hành, đa nhà cung cấp LLM và đường dẫn trình duyệt cho Mây Pilot."""

    api_host: str = field(default_factory=lambda: os.getenv("MAY_PILOT_HOST", "127.0.0.1"))
    api_port: int = field(default_factory=lambda: int(os.getenv("MAY_PILOT_PORT", "8025")))

    # Đa provider LLM (Text + Multimodal Vision nhìn ảnh PNG Set-of-Mark [1..N])
    cf_account_id: str = field(default_factory=lambda: os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip())
    cf_api_token: str = field(default_factory=lambda: os.getenv("CLOUDFLARE_API_TOKEN", "").strip())
    cf_model: str = field(
        default_factory=lambda: os.getenv("CLOUDFLARE_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast").strip()
    )
    cf_vision_model: str = field(
        default_factory=lambda: os.getenv("CLOUDFLARE_VISION_MODEL", "@cf/meta/llama-4-scout-17b-16e-instruct").strip()
    )
    gemini_api_key: str = field(default_factory=lambda: os.getenv("GEMINI_API_KEY", "").strip())
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest").strip())
    groq_api_key: str = field(default_factory=lambda: os.getenv("GROQ_API_KEY", "").strip())
    groq_model: str = field(default_factory=lambda: os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip())
    groq_vision_model: str = field(
        default_factory=lambda: os.getenv("GROQ_VISION_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct").strip()
    )
    ollama_base_url: str = field(default_factory=lambda: os.getenv("OLLAMA_BASE_URL", "").strip())
    ollama_model: str = field(default_factory=lambda: os.getenv("OLLAMA_MODEL", "qwen2.5:7b").strip())
    ollama_vision_model: str = field(
        default_factory=lambda: os.getenv("OLLAMA_VISION_MODEL", "qwen2.5vl:7b").strip()
    )

    db_path: Path = field(
        default_factory=lambda: Path(os.getenv("MAY_PILOT_DB_PATH", str(RUNTIME_DIR / "may_pilot.sqlite3")))
    )
    screenshots_dir: Path = field(default_factory=lambda: SCREENSHOTS_DIR)
    profiles_dir: Path = field(default_factory=lambda: PROFILES_DIR)
    allowed_origins: list[str] = field(default_factory=_parse_origins)
    llm_timeout_seconds: float = 12.0
    navigation_timeout_ms: int = 12_000
    max_steps_limit: int = 16

    @property
    def sandbox_base_url(self) -> str:
        return f"http://{self.api_host}:{self.api_port}/sandbox"

    @property
    def cloudflare_ready(self) -> bool:
        return bool(self.cf_account_id and self.cf_api_token)

    @property
    def available_providers(self) -> list[str]:
        providers: list[str] = []
        if self.gemini_api_key:
            providers.append("gemini")
        if self.groq_api_key:
            providers.append("groq")
        if self.ollama_base_url:
            providers.append("ollama")
        if self.cloudflare_ready:
            providers.append("cloudflare")
        providers.append("heuristic")
        return providers

    @property
    def vision_models(self) -> dict[str, str]:
        models: dict[str, str] = {}
        if self.gemini_api_key:
            models["gemini"] = self.gemini_model
        if self.groq_api_key:
            models["groq"] = self.groq_vision_model
        if self.ollama_base_url:
            models["ollama"] = self.ollama_vision_model
        if self.cloudflare_ready:
            models["cloudflare"] = self.cf_vision_model
        return models


def get_settings() -> Settings:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    PROFILES_DIR.mkdir(parents=True, exist_ok=True)
    return Settings()
