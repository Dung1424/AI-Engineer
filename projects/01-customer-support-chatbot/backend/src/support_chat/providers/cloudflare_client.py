"""Giao tiếp Workers AI qua Chat Completions, không chứa nghiệp vụ cửa hàng."""

import json
import os
from urllib.parse import urlsplit

import httpx

from support_chat.domain.errors import ProviderError


def resolve_http_proxy(settings):
    """Ưu tiên proxy khai báo riêng, rồi HTTPS/HTTP; không tự nạp ALL_PROXY/SOCKS."""
    value = settings.cloudflare_proxy_url.get_secret_value().strip()
    if not value and settings.cloudflare_use_environment_proxy:
        value = next(
            (
                os.environ[key].strip()
                for key in ["https_proxy", "HTTPS_PROXY", "http_proxy", "HTTP_PROXY"]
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
        # Không nối URL vì có thể chứa tên đăng nhập/mật khẩu proxy.
        raise ProviderError(
            "provider_proxy_error",
            "Cấu hình proxy AI không hợp lệ. Chỉ hỗ trợ URL proxy HTTP hoặc HTTPS.",
        ) from exc
    return value


class CloudflareClient:
    @staticmethod
    def request_profile(model):
        """Ghi rõ hợp đồng request theo model, không tự chuyển model khi gặp lỗi."""
        if model == "@cf/zai-org/glm-4.7-flash":
            return {
                "schema_style": "openai",
                "thinking_enabled": False,
                "token_limit_field": "max_completion_tokens",
            }
        return {
            "schema_style": "workers-ai",
            "thinking_enabled": None,
            "token_limit_field": "max_tokens",
        }

    def __init__(self, settings, transport=None):
        self.settings = settings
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
            # Transport do kiểm thử cấp tự quản lý kết nối; không để proxy vượt MockTransport.
            proxy=resolve_http_proxy(settings) if transport is None else None,
            trust_env=False,
            follow_redirects=False,
            limits=httpx.Limits(max_connections=4, max_keepalive_connections=2),
        )

    def close(self):
        self.client.close()

    def status(self):
        # Không gọi inference tốn quota mỗi lần mở trang hoặc kiểm health.
        if not self.settings.cloudflare_account_id or not self.settings.cloudflare_api_token:
            return {
                "state": "not_configured",
                "message": "Chưa đặt Account ID và API token Cloudflare trong backend/.env.",
            }
        return {
            "state": "configured",
            "message": "Đã cấu hình Cloudflare. Chỉ xác minh quyền và model khi gửi tin hoặc chạy kiểm kết nối.",
        }

    def complete(
        self,
        messages,
        remaining,
        tools=None,
        response_format=None,
        observation=None,
        temperature=0.1,
    ):
        # Mỗi request nhận bộ đo riêng; không giữ usage trong trạng thái dùng chung giữa các luồng.
        observation = observation if observation is not None else {}
        observation.update(request_sent=False, usage=None)
        if self.status()["state"] == "not_configured":
            raise ProviderError(
                "model_not_configured", "Chưa cấu hình Cloudflare Workers AI trong backend/.env."
            )
        if remaining <= 0:
            raise ProviderError("provider_timeout", "Đã hết thời gian xử lý. Bạn có thể thử lại.")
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
        if self.settings.cloudflare_model.startswith("@cf/openai/gpt-oss-"):
            payload["reasoning_effort"] = "low"
        if tools:
            payload["tools"] = tools
        if response_format:
            if profile["schema_style"] == "openai" and response_format.get("type") == "json_schema":
                schema = response_format["json_schema"]
                payload["response_format"] = {
                    "type": "json_schema",
                    "json_schema": {
                        "name": schema.get("title", "structured_response"),
                        "schema": schema,
                        "strict": False,
                    },
                }
            else:
                payload["response_format"] = response_format
        try:
            observation["request_sent"] = True
            response = self.client.post(
                "chat/completions", json=payload, timeout=max(0.1, remaining)
            )
            observation["http_status"] = response.status_code
            if response.status_code in {401, 403}:
                raise ProviderError(
                    "provider_auth_error",
                    "Cloudflare từ chối truy cập. Kiểm tra token, Account ID, quyền Workers AI và quyền dùng model.",
                )
            if response.status_code == 429:
                raise ProviderError(
                    "provider_rate_limited",
                    "Cloudflare đang giới hạn lượt gọi hoặc đã hết quota. Chờ rồi thử lại và kiểm tra Workers AI Usage.",
                )
            response.raise_for_status()
            data = response.json()
            if isinstance(data, dict):
                observation["usage"] = self._usage(data.get("usage"))
                if isinstance(data.get("model"), str):
                    observation["response_model"] = data["model"][:160]
            choice = data["choices"][0]
            observation["finish_reason"] = choice.get("finish_reason")
            message = choice["message"]
            if (
                choice.get("finish_reason") not in {"stop", "tool_calls"}
                or message.get("role") != "assistant"
                or not isinstance(message.get("content"), (str, type(None)))
            ):
                raise ValueError("Envelope không hợp lệ hoặc đầu ra chưa hoàn tất.")
            calls = message.get("tool_calls")
            if calls is None:
                calls = []
            if not isinstance(calls, list) or len(calls) > self.settings.max_tool_calls:
                raise ValueError("Danh sách tool không hợp lệ.")
            if choice["finish_reason"] == "tool_calls" and not calls:
                raise ValueError("Thiếu tool calls.")
            identifiers = set()
            normalized = []
            for call in calls:
                call_id = call["id"]
                function = call["function"]
                if (
                    call.get("type") != "function"
                    or not isinstance(call_id, str)
                    or not 1 <= len(call_id) <= 128
                    or call_id in identifiers
                    or not isinstance(function["name"], str)
                    or not isinstance(function["arguments"], str)
                    or len(function["arguments"]) > 16000
                ):
                    raise ValueError("Tool call sai hợp đồng.")
                identifiers.add(call_id)
                arguments = json.loads(function["arguments"])
                if not isinstance(arguments, dict):
                    raise ValueError("Arguments phải là object JSON.")
                normalized.append(
                    {
                        "id": call_id,
                        "type": "function",
                        "function": {
                            "name": function["name"],
                            "arguments": function["arguments"],
                        },
                    }
                )
            # Không chuyển reasoning hoặc các trường lạ vào lịch sử/câu trả lời.
            result = {"role": "assistant", "content": message.get("content") or ""}
            if normalized:
                result["tool_calls"] = normalized
            return result
        except httpx.TimeoutException as exc:
            observation["failure_type"] = type(exc).__name__
            raise ProviderError(
                "provider_timeout", "Cloudflare phản hồi quá lâu. Bạn có thể thử lại."
            ) from exc
        except (
            httpx.HTTPError,
            ValueError,
            KeyError,
            IndexError,
            TypeError,
            AttributeError,
        ) as exc:
            observation["failure_type"] = type(exc).__name__
            raise ProviderError(
                "provider_error",
                "Chưa gọi được Cloudflare hoặc model trả kết quả không hợp lệ. Kiểm tra kết nối và cấu hình.",
            ) from exc

    @staticmethod
    def _usage(value):
        """Chỉ giữ số token nhà cung cấp trả; thiếu số đo thì không tự điền bằng 0."""
        if not isinstance(value, dict):
            return None
        usage = {
            key: value[key]
            for key in ("prompt_tokens", "completion_tokens", "total_tokens")
            if type(value.get(key)) is int and value[key] >= 0
        }
        for group, key in (
            ("prompt_tokens_details", "cached_tokens"),
            ("completion_tokens_details", "reasoning_tokens"),
        ):
            details = value.get(group)
            if isinstance(details, dict) and type(details.get(key)) is int and details[key] >= 0:
                usage[key] = details[key]
        return usage or None
