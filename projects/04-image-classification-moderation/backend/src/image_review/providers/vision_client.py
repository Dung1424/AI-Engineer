"""Client Cloudflare Vision Hybrid tùy chọn cho kiểm duyệt ngữ nghĩa ảnh, hỗ trợ fallback an toàn."""

import base64
import io
import os
import ssl
import time
from threading import BoundedSemaphore
from typing import Literal
from urllib.parse import urlsplit

import httpx
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from image_review.domain.schemas import VisionAssessment


def resolve_http_proxy(settings):
    value = settings.cloudflare_proxy_url.get_secret_value().strip()
    if not value and settings.cloudflare_use_environment_proxy:
        value = next(
            (
                os.environ[key].strip()
                for key in ("https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY")
                if os.environ.get(key, "").strip()
            ),
            "",
        )
    if not value:
        return None
    url = urlsplit(value)
    if url.scheme not in {"http", "https"} or not url.hostname or url.query or url.fragment:
        return None
    if url.path not in {"", "/"}:
        return None
    _ = url.port
    return value


def resolve_tls_verify(settings):
    if not settings.cloudflare_use_environment_proxy:
        return True
    for key in ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE"):
        path = os.environ.get(key, "").strip()
        if path and os.path.isfile(path):
            return ssl.create_default_context(cafile=path)
    return True


class _VisionDraft(BaseModel):
    model_config = ConfigDict(extra="ignore")
    summary_vi: str = Field(min_length=2, max_length=400)
    business_category: str = Field(min_length=2, max_length=80)
    safety_risk: Literal["low", "medium", "high"]
    flags: list[str] = Field(default_factory=list, max_length=10)
    reasoning_vi: str = Field(min_length=2, max_length=500)


def _resize_for_vision(canonical_jpeg: bytes, max_side: int = 768) -> str:
    with Image.open(io.BytesIO(canonical_jpeg)) as img:
        copy = img.convert("RGB")
        copy.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        copy.save(buf, format="JPEG", quality=82, optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _extract_json_object(raw: str) -> str:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("\n", 1)[-1]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end > start:
        return cleaned[start : end + 1]
    return cleaned


class CloudflareVisionClient:
    def __init__(self, settings, transport=None):
        self.settings = settings
        self.capacity = BoundedSemaphore(2)
        self.client = httpx.Client(
            base_url=(
                "https://api.cloudflare.com/client/v4/accounts/"
                f"{settings.cloudflare_account_id}/ai/v1/"
            ),
            headers={
                "Authorization": f"Bearer {settings.cloudflare_api_token.get_secret_value()}",
            },
            timeout=settings.vision_timeout_seconds,
            transport=transport,
            proxy=resolve_http_proxy(settings) if transport is None else None,
            verify=resolve_tls_verify(settings) if transport is None else True,
            trust_env=False,
            follow_redirects=False,
            limits=httpx.Limits(max_connections=4, max_keepalive_connections=2),
        )

    def close(self):
        self.client.close()

    def is_configured(self) -> bool:
        return bool(
            self.settings.vision_enabled
            and self.settings.cloudflare_account_id.strip()
            and self.settings.cloudflare_api_token.get_secret_value().strip()
        )

    def status(self) -> dict:
        if not self.settings.vision_enabled:
            return {
                "state": "disabled",
                "message": "Cloudflare Vision Hybrid đang tắt trong cấu hình.",
            }
        if not self.is_configured():
            return {
                "state": "not_configured",
                "message": "Chưa cấu hình Cloudflare Vision; hệ thống dùng MobileNetV3 + dHash + Policy local.",
            }
        return {
            "state": "configured",
            "model": self.settings.cloudflare_vision_model,
            "message": "Đã cấu hình Cloudflare Vision Hybrid để bổ sung mô tả và cờ an toàn ngữ nghĩa.",
        }

    def assess(self, canonical_jpeg: bytes) -> VisionAssessment:
        model = self.settings.cloudflare_vision_model
        if not self.is_configured():
            return VisionAssessment(
                status="not_configured",
                model=model,
                message="Chưa cấu hình Cloudflare Vision; dùng kết quả phân loại và chất lượng local.",
            )
        if not self.capacity.acquire(blocking=False):
            return VisionAssessment(
                status="fallback",
                model=model,
                error_code="provider_busy",
                message="Vision AI đang bận; tự động lùi về kết quả phân tích local.",
            )
        started = time.perf_counter()
        try:
            encoded = _resize_for_vision(canonical_jpeg)
            system_prompt = (
                "Bạn là trợ lý kiểm duyệt nội dung hình ảnh cho kiểm duyệt viên Việt Nam. "
                "Trả về DUY NHẤT một đối tượng JSON hợp lệ (không thêm markdown) gồm các khóa: "
                "summary_vi (mô tả ngắn gọn nội dung ảnh bằng tiếng Việt), "
                "business_category (1 trong: Thiên nhiên & Thực vật, Kiến trúc & Công trình, "
                "Đồ ăn & Thức uống, Động vật, Công nghệ & Thiết bị, Phương tiện, Đồ dùng & Thời trang, Khác), "
                "safety_risk ('low', 'medium' hoặc 'high'), "
                "flags (mảng chuỗi rỗng hoặc gồm các cờ trong: nsfw, violence, spam_qr, text_overlay, blurry, watermark), "
                "reasoning_vi (lý do đánh giá ngắn gọn cho kiểm duyệt viên)."
            )
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Phân tích và gắn cờ kiểm duyệt bức ảnh này."},
                            {
                                "type": "image_url",
                                "image_url": {"url": f"data:image/jpeg;base64,{encoded}"},
                            },
                        ],
                    },
                ],
                "temperature": 0.0,
                "max_tokens": 512,
            }
            response = self.client.post(
                "chat/completions",
                json=payload,
                timeout=self.settings.vision_timeout_seconds,
            )
            elapsed = round((time.perf_counter() - started) * 1000)
            if response.status_code in (401, 403):
                body = response.text
                if "5016" in body or "model agreement" in body.lower():
                    return VisionAssessment(
                        status="fallback",
                        model=model,
                        error_code="provider_model_agreement",
                        latency_ms=elapsed,
                        message=(
                            "Model Cloudflare này yêu cầu xác nhận điều khoản giấy phép; "
                            "hãy dùng @cf/meta/llama-4-scout-17b-16e-instruct hoặc xác nhận trước."
                        ),
                    )
                return VisionAssessment(
                    status="fallback",
                    model=model,
                    error_code="provider_auth_error",
                    latency_ms=elapsed,
                    message="Cloudflare từ chối token; đã fallback an toàn về phân tích local.",
                )
            if response.status_code == 429:
                body = response.text
                code = (
                    "provider_quota_exhausted"
                    if ("4006" in body or "daily free allocation" in body.lower())
                    else "provider_rate_limited"
                )
                return VisionAssessment(
                    status="fallback",
                    model=model,
                    error_code=code,
                    latency_ms=elapsed,
                    message="Cloudflare hết hạn mức hoặc giới hạn tốc độ; đã fallback an toàn về local.",
                )
            response.raise_for_status()
            data = response.json()
            raw_content = data["choices"][0]["message"].get("content", "")
            draft = _VisionDraft.model_validate_json(_extract_json_object(raw_content))
            cleaned_flags = [
                flag.strip().lower()
                for flag in draft.flags
                if isinstance(flag, str) and flag.strip()
            ][:10]
            return VisionAssessment(
                status="ready",
                model=model,
                summary_vi=draft.summary_vi.strip(),
                business_category=draft.business_category.strip(),
                safety_risk=draft.safety_risk,
                flags=cleaned_flags,
                reasoning_vi=draft.reasoning_vi.strip(),
                latency_ms=elapsed,
                message="Phân tích ngữ nghĩa từ Cloudflare Vision Hybrid (chỉ mang tính hỗ trợ người duyệt).",
            )
        except httpx.TimeoutException:
            return VisionAssessment(
                status="fallback",
                model=model,
                error_code="provider_timeout",
                latency_ms=round((time.perf_counter() - started) * 1000),
                message="Cloudflare Vision phản hồi quá lâu; đã fallback về phân tích local.",
            )
        except (httpx.HTTPError, ValidationError, ValueError, KeyError, IndexError, TypeError):
            return VisionAssessment(
                status="fallback",
                model=model,
                error_code="provider_error",
                latency_ms=round((time.perf_counter() - started) * 1000),
                message="Không nhận được JSON hợp lệ từ Cloudflare Vision; đã fallback về local.",
            )
        finally:
            self.capacity.release()
