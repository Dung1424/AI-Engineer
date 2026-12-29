"""Model Routing 2 tầng (Lead 70B + Worker 8B) trên Cloudflare Workers AI kèm Circuit Breaker 429."""

from __future__ import annotations

import os
import time

from crewai import LLM

from multi_agent_research.config import Settings

# Circuit breaker ngắn hạn khi Cloudflare Workers AI chạm hạn mức 10.000 neurons/ngày (HTTP 429)
_QUOTA_BLOCKED_UNTIL: float = 0.0
_QUOTA_BLOCKED_REASON: str = ""


def is_llm_quota_exhausted() -> tuple[bool, str]:
    """Kiểm tra trạng thái circuit breaker của Cloudflare Workers AI."""

    if time.monotonic() < _QUOTA_BLOCKED_UNTIL:
        return True, _QUOTA_BLOCKED_REASON
    return False, ""


def trip_llm_quota_breaker(reason: str, cooldown_seconds: float = 120.0) -> None:
    """Kích hoạt circuit breaker để các Subagent còn lại không chờ retry vô ích."""

    global _QUOTA_BLOCKED_UNTIL, _QUOTA_BLOCKED_REASON
    _QUOTA_BLOCKED_UNTIL = time.monotonic() + cooldown_seconds
    _QUOTA_BLOCKED_REASON = reason


def reset_llm_quota_breaker() -> None:
    """Xóa trạng thái circuit breaker (dùng cho kiểm thử)."""

    global _QUOTA_BLOCKED_UNTIL, _QUOTA_BLOCKED_REASON
    _QUOTA_BLOCKED_UNTIL = 0.0
    _QUOTA_BLOCKED_REASON = ""


def classify_llm_fatal_error(exc: Exception) -> str | None:
    """Phân loại lỗi hết quota (429) hoặc sai token (401/403) để ngắt nhanh."""

    msg = str(exc).lower()
    if "429" in msg or "neurons" in msg or "rate limit" in msg or "quota" in msg or "4006" in msg:
        return "Cloudflare Workers AI đã hết 10.000 neurons miễn phí hôm nay (HTTP 429)"
    if "401" in msg or "403" in msg or "unauthorized" in msg or "authentication" in msg:
        return "Token Cloudflare Workers AI không hợp lệ hoặc bị từ chối (HTTP 401/403)"
    return None


def _build_cf_llm(
    settings: Settings,
    *,
    model_name: str,
    temperature: float,
    max_tokens: int,
) -> LLM:
    os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"
    os.environ["CREWAI_TRACING_ENABLED"] = "false"
    os.environ["OTEL_SDK_DISABLED"] = "true"
    os.environ["OPENAI_MAX_RETRIES"] = "0"

    model_id = model_name if model_name.startswith("openai/") else f"openai/{model_name}"
    llm = LLM(
        model=model_id,
        base_url=settings.cloudflare_openai_base_url,
        api_key=settings.cf_api_token,
        temperature=temperature,
        max_tokens=max_tokens,
        context_window_size=24000,
        timeout=min(settings.llm_timeout_seconds, 22.0),
        max_retries=0,
    )
    client = getattr(llm, "client", None)
    if client is not None and hasattr(client, "max_retries"):
        try:
            client.max_retries = 0
        except Exception:
            pass
    return llm


def build_lead_llm(settings: Settings, temperature: float = 0.25) -> LLM:
    """Model tầng Lead (70B): lập kế hoạch Effort Scaling, kiểm tra lỗ hổng và tổng hợp báo cáo."""

    return _build_cf_llm(
        settings,
        model_name=settings.cf_lead_model,
        temperature=temperature,
        max_tokens=2048,
    )


def build_worker_llm(settings: Settings, temperature: float = 0.15) -> LLM:
    """Model tầng Worker (8B): chạy song song cho các Subagent đọc & nén ngữ cảnh web (tiết kiệm 5–8x quota)."""

    return _build_cf_llm(
        settings,
        model_name=settings.cf_worker_model,
        temperature=temperature,
        max_tokens=1024,
    )
