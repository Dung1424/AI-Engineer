"""HTTP client gọi Cloudflare Workers AI cho trích xuất có cấu trúc; hỗ trợ proxy và CA bundle."""

import os
import ssl
import time
from threading import BoundedSemaphore
from urllib.parse import urlsplit

import httpx

from document_intake.domain.errors import AppError


def resolve_http_proxy(settings):
    """Ưu tiên proxy khai báo riêng, rồi HTTPS/HTTP môi trường; không tự nạp ALL_PROXY/SOCKS."""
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
    try:
        url = urlsplit(value)
        if url.scheme not in {"http", "https"} or not url.hostname or url.query or url.fragment:
            raise ValueError("Proxy không hợp lệ.")
        if url.path not in {"", "/"}:
            raise ValueError("Proxy không nhận đường dẫn.")
        _ = url.port
    except ValueError as exc:
        raise AppError(
            "provider_proxy_error",
            "Cấu hình proxy AI không hợp lệ. Chỉ hỗ trợ URL proxy HTTP hoặc HTTPS.",
            503,
        ) from exc
    return value


def resolve_tls_verify(settings):
    """Nạp CA bundle môi trường khi đi qua proxy môi trường; luôn giữ xác minh TLS."""
    if not settings.cloudflare_use_environment_proxy:
        return True
    for key in ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE"):
        path = os.environ.get(key, "").strip()
        if path and os.path.isfile(path):
            return ssl.create_default_context(cafile=path)
    return True


class CloudflareClient:
    @staticmethod
    def request_profile(model: str) -> dict:
        if model == "@cf/zai-org/glm-4.7-flash":
            return {
                "schema_style": "openai",
                "thinking_enabled": False,
                "token_limit_field": "max_completion_tokens",
            }
        if model == "@cf/qwen/qwen3.8-27b":
            return {
                "schema_style": "openai",
                "thinking_enabled": None,
                "token_limit_field": "max_completion_tokens",
                "reasoning_effort": "low",
            }
        return {
            "schema_style": "workers-ai",
            "thinking_enabled": None,
            "token_limit_field": "max_tokens",
        }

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
            timeout=settings.reply_timeout_seconds,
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
            self.settings.cloudflare_account_id.strip()
            and self.settings.cloudflare_api_token.get_secret_value().strip()
        )

    def status(self) -> dict:
        if not self.is_configured():
            return {
                "state": "not_configured",
                "message": "Chưa cấu hình Cloudflare Workers AI; hệ thống đang dùng bộ quy tắc local.",
            }
        return {
            "state": "configured",
            "model": self.settings.cloudflare_model,
            "message": "Đã cấu hình Cloudflare Workers AI cho trích xuất kết hợp.",
        }

    def complete(self, messages, response_format=None, temperature=0.0, observation=None):
        observation = observation if observation is not None else {}
        if not self.is_configured():
            raise AppError(
                "model_not_configured",
                "Chưa cấu hình Cloudflare Workers AI trong backend/.env.",
                503,
            )
        if not self.capacity.acquire(blocking=False):
            raise AppError("provider_busy", "AI đang xử lý tài liệu khác. Hãy thử lại sau.", 503)
        started = time.perf_counter()
        payload = {
            "model": self.settings.cloudflare_model,
            "messages": messages,
            "stream": False,
            "temperature": temperature,
        }
        profile = self.request_profile(self.settings.cloudflare_model)
        payload[profile["token_limit_field"]] = self.settings.cloudflare_max_tokens
        if profile["thinking_enabled"] is False:
            payload["chat_template_kwargs"] = {"enable_thinking": False}
        if profile.get("reasoning_effort"):
            payload["reasoning_effort"] = profile["reasoning_effort"]
        if response_format:
            if profile["schema_style"] == "openai" and response_format.get("type") == "json_schema":
                schema = response_format["json_schema"]
                payload["response_format"] = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": schema.get("title", "document_extraction"),
                        "schema": schema,
                        "strict": False,
                    },
                }
            else:
                payload["response_format"] = response_format
        try:
            response = self.client.post(
                "chat/completions",
                json=payload,
                timeout=self.settings.reply_timeout_seconds,
            )
            observation["http_status"] = response.status_code
            if response.status_code in (401, 403):
                raise AppError(
                    "provider_auth_error",
                    "Cloudflare từ chối truy cập. Kiểm tra Account ID và API Token.",
                    503,
                )
            if response.status_code == 429:
                body = response.text
                if "4006" in body or "daily free allocation" in body.lower():
                    raise AppError(
                        "provider_quota_exhausted",
                        "Đã hết hạn mức miễn phí 10.000 Neurons/ngày của Cloudflare Workers AI.",
                        503,
                    )
                raise AppError(
                    "provider_rate_limited",
                    "Cloudflare đang giới hạn tốc độ gọi model. Hãy chờ rồi thử lại.",
                    503,
                )
            response.raise_for_status()
            data = response.json()
            choice = data["choices"][0]
            if choice.get("finish_reason") != "stop":
                raise ValueError("Model chưa hoàn tất đầu ra JSON.")
            content = choice["message"].get("content")
            if not isinstance(content, str) or len(content) > 32000:
                raise ValueError("Nội dung trả về không hợp lệ.")
            if isinstance(data.get("usage"), dict):
                observation["usage"] = {
                    key: data["usage"][key]
                    for key in ("prompt_tokens", "completion_tokens", "total_tokens")
                    if type(data["usage"].get(key)) is int
                }
            return content
        except AppError:
            raise
        except httpx.TimeoutException as exc:
            raise AppError("provider_timeout", "Cloudflare phản hồi quá lâu.", 503) from exc
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
            raise AppError(
                "provider_error",
                "Không nhận được kết quả hợp lệ từ Cloudflare Workers AI.",
                503,
            ) from exc
        finally:
            observation["llm_ms"] = round((time.perf_counter() - started) * 1000, 2)
            self.capacity.release()
