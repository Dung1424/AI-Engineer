"""Giao tiếp Workers AI qua Chat Completions, không chứa nghiệp vụ cửa hàng."""

import json
import os
import ssl
import time
from threading import BoundedSemaphore
from urllib.parse import urlsplit

import httpx
import numpy as np

from document_rag.domain.errors import ProviderError


def resolve_tls_verify(settings):
    """Nạp CA bundle từ môi trường khi đi qua proxy môi trường; luôn giữ xác minh TLS."""
    if not settings.cloudflare_use_environment_proxy:
        return True
    for key in ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE"):
        path = os.environ.get(key, "").strip()
        if path and os.path.isfile(path):
            return ssl.create_default_context(cafile=path)
    return True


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
            # Transport do kiểm thử cấp tự quản lý kết nối; không để proxy vượt MockTransport.
            proxy=resolve_http_proxy(settings) if transport is None else None,
            verify=resolve_tls_verify(settings) if transport is None else True,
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
        if profile.get("reasoning_effort"):
            payload["reasoning_effort"] = profile["reasoning_effort"]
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
        http_started = time.perf_counter()
        try:
            observation["request_sent"] = True
            with self.client.stream(
                "POST", "chat/completions", json=payload, timeout=max(0.1, remaining)
            ) as response:
                observation["headers_ms"] = round((time.perf_counter() - http_started) * 1000, 2)
                read_started = time.perf_counter()
                response.read()
                observation["body_read_ms"] = round((time.perf_counter() - read_started) * 1000, 2)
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
        finally:
            observation["http_total_ms"] = round((time.perf_counter() - http_started) * 1000, 2)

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

    def embeddings(self, texts):
        if self.status()["state"] != "configured":
            raise ProviderError(
                "model_not_configured", "Chưa cấu hình Cloudflare Workers AI trong backend/.env."
            )
        if not self.capacity.acquire(blocking=False):
            raise ProviderError("provider_busy", "AI đang xử lý các yêu cầu khác. Hãy thử lại sau.")
        vectors = []
        deadline = time.monotonic() + 120
        try:
            for offset in range(0, len(texts), 16):
                batch = texts[offset : offset + 16]
                remaining = min(self.settings.reply_timeout_seconds, deadline - time.monotonic())
                if remaining <= 0:
                    raise ProviderError(
                        "provider_timeout",
                        "Lập chỉ mục vượt thời gian cho phép; chưa thay chỉ mục đang dùng.",
                    )
                response = self.client.post(
                    "embeddings",
                    json={
                        "model": self.settings.cloudflare_embedding_model,
                        "input": batch,
                    },
                    timeout=remaining,
                )
                if response.status_code in (401, 403):
                    raise ProviderError(
                        "provider_auth_error",
                        "Cloudflare từ chối quyền embedding. Kiểm tra token và Account ID.",
                    )
                if response.status_code == 429:
                    raise ProviderError(
                        "provider_rate_limited",
                        "Cloudflare đang giới hạn lượt gọi embedding. Hãy chờ rồi thử lại.",
                    )
                response.raise_for_status()
                data = response.json()["data"]
                if not isinstance(data, list) or len(data) != len(batch):
                    raise ValueError("Thiếu embedding.")
                ordered = sorted(data, key=lambda item: item["index"])
                if [item["index"] for item in ordered] != list(range(len(batch))):
                    raise ValueError("Index embedding sai hoặc trùng.")
                matrix = np.asarray([item["embedding"] for item in ordered], dtype="<f4")
                if (
                    matrix.ndim != 2
                    or not 1 <= matrix.shape[1] <= 4096
                    or not np.isfinite(matrix).all()
                    or np.any(np.linalg.norm(matrix, axis=1) == 0)
                ):
                    raise ValueError("Vector embedding không hợp lệ.")
                vectors.extend(matrix.tolist())
            result = np.asarray(vectors, dtype="<f4")
            if result.ndim != 2 or result.shape[0] != len(texts):
                raise ValueError("Kích thước vector không nhất quán.")
            return result
        except httpx.TimeoutException as exc:
            raise ProviderError(
                "provider_timeout", "Cloudflare embedding phản hồi quá lâu. Hãy thử lại."
            ) from exc
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise ProviderError(
                "embedding_error",
                "Không lấy được vector hợp lệ từ Cloudflare. Hãy thử lại; chỉ mục hiện có chưa bị thay đổi.",
            ) from exc
        finally:
            self.capacity.release()

    def rerank(self, query, passages, top_k=None, observation=None):
        """Gọi Cloudflare Workers AI reranker để xếp hạng lại các ứng viên hybrid."""
        observation = observation if observation is not None else {}
        if self.status()["state"] != "configured":
            raise ProviderError(
                "model_not_configured", "Chưa cấu hình Cloudflare Workers AI trong backend/.env."
            )
        if not passages:
            return []
        if not self.capacity.acquire(blocking=False):
            raise ProviderError("provider_busy", "AI đang xử lý các yêu cầu khác. Hãy thử lại sau.")
        model = self.settings.cloudflare_reranker_model
        observation["reranker_model"] = model
        url = (
            "https://api.cloudflare.com/client/v4/accounts/"
            f"{self.settings.cloudflare_account_id}/ai/run/{model}"
        )
        payload = {"query": query, "contexts": [{"text": text} for text in passages]}
        if top_k is not None:
            payload["top_k"] = top_k
        try:
            response = self.client.post(
                url,
                json=payload,
                timeout=self.settings.reranker_timeout_seconds,
            )
            observation["reranker_http_status"] = response.status_code
            if response.status_code in (401, 403):
                raise ProviderError(
                    "provider_auth_error",
                    "Cloudflare từ chối quyền reranker. Kiểm tra token và Account ID.",
                )
            if response.status_code == 429:
                raise ProviderError(
                    "provider_rate_limited",
                    "Cloudflare đang giới hạn lượt gọi reranker. Hãy chờ rồi thử lại.",
                )
            response.raise_for_status()
            body = response.json()
            result = body.get("result") if isinstance(body, dict) else None
            if not isinstance(result, dict):
                raise ValueError("Thiếu trường result trong phản hồi reranker.")
            entries = result.get("response")
            index_key = "id"
            if entries is None:
                entries = result.get("data")
                index_key = "index"
            if not isinstance(entries, list) or not entries:
                raise ValueError("Danh sách kết quả reranker không hợp lệ.")
            seen = set()
            scored = []
            for entry in entries:
                if not isinstance(entry, dict):
                    raise ValueError("Phần tử reranker không hợp lệ.")
                idx = entry.get(index_key)
                score = entry.get("score")
                if (
                    type(idx) is not int
                    or not 0 <= idx < len(passages)
                    or idx in seen
                    or not isinstance(score, (int, float))
                    or isinstance(score, bool)
                    or not np.isfinite(score)
                ):
                    raise ValueError("Chỉ số hoặc điểm reranker không hợp lệ.")
                seen.add(idx)
                scored.append((idx, float(score)))
            scored.sort(key=lambda item: (-item[1], item[0]))
            return scored
        except httpx.TimeoutException as exc:
            raise ProviderError(
                "provider_timeout", "Cloudflare reranker phản hồi quá lâu."
            ) from exc
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise ProviderError(
                "reranker_error",
                "Không lấy được điểm xếp hạng hợp lệ từ Cloudflare reranker.",
            ) from exc
        finally:
            self.capacity.release()
