"""Adapter Ollama có tool allowlist, giới hạn vòng lặp và lỗi rõ ràng."""

import json
import time

import httpx

from support_chat.domain.entities import BotReply
from support_chat.domain.errors import ProviderError
from support_chat.providers.prompts import SYSTEM_PROMPT
from support_chat.services.store_tools import verify_user_identifiers


class OllamaProvider:
    def __init__(self, settings, tools, transport=None):
        self.settings = settings
        self.tools = tools
        self.client = httpx.Client(
            base_url=settings.ollama_base_url,
            trust_env=False,
            follow_redirects=False,
            transport=transport,
            timeout=settings.reply_timeout_seconds,
            limits=httpx.Limits(max_connections=8, max_keepalive_connections=4),
        )

    def close(self):
        self.client.close()

    def status(self):
        if not self.settings.ollama_model:
            return {"state": "not_configured", "message": "Chưa chọn model trong backend/.env."}
        try:
            response = self.client.get("/api/tags", timeout=1.5)
            response.raise_for_status()
            models = response.json().get("models", [])
            names = {row.get("name") for row in models if isinstance(row, dict)}
            if self.settings.ollama_model not in names:
                return {
                    "state": "model_missing",
                    "message": "Model đã cấu hình chưa có trong Ollama.",
                }
            return {
                "state": "available",
                "message": "Ollama phản hồi và đã có model. Chưa đánh giá chất lượng câu trả lời.",
            }
        except (httpx.HTTPError, ValueError, AttributeError, TypeError):
            return {"state": "unavailable", "message": "Chưa kết nối được Ollama trên máy."}

    def _next(self, messages, remaining):
        try:
            response = self.client.post(
                "/api/chat",
                timeout=max(0.1, remaining),
                json={
                    "model": self.settings.ollama_model,
                    "messages": messages,
                    "tools": self.tools.definitions(),
                    "stream": False,
                    "options": {"temperature": 0.1, "num_predict": 512},
                },
            )
            response.raise_for_status()
            payload = response.json()
            message = payload["message"]
            if (
                payload.get("done") is not True
                or payload.get("done_reason") == "length"
                or message.get("role") != "assistant"
                or not isinstance(message.get("content", ""), str)
                or not isinstance(message.get("tool_calls", []), list)
            ):
                raise ValueError("Envelope không hợp lệ.")
            return message
        except httpx.TimeoutException as exc:
            raise ProviderError(
                "provider_timeout",
                "Model phản hồi quá lâu. Tin nhắn đã được giữ lại; bạn có thể thử lại.",
            ) from exc
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise ProviderError(
                "provider_error",
                "Model chưa sẵn sàng hoặc trả kết quả không hợp lệ. Kiểm tra cấu hình rồi thử lại.",
            ) from exc

    def reply(self, history):
        if not self.settings.ollama_model:
            raise ProviderError(
                "model_not_configured",
                "Chưa đặt SUPPORT_OLLAMA_MODEL trong backend/.env. Bạn có thể tạo cuộc trò chuyện “Thử luồng mẫu” để kiểm tra ứng dụng.",
            )
        messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history]
        deadline = time.monotonic() + self.settings.reply_timeout_seconds
        sources = []
        calls = 0
        order_calls = 0
        for round_number in range(1, self.settings.max_model_rounds + 1):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ProviderError(
                    "provider_timeout", "Đã hết thời gian xử lý. Bạn có thể thử lại."
                )
            message = self._next(messages, remaining)
            proposals = message.get("tool_calls", [])
            if not proposals:
                content = message.get("content", "").strip()
                if not content or len(content) > 8000:
                    raise ProviderError(
                        "invalid_reply", "Model trả câu trả lời trống hoặc vượt giới hạn."
                    )
                return BotReply(content, sources, calls, round_number)
            if len(proposals) > self.settings.max_tool_calls - calls:
                raise ProviderError(
                    "tool_budget_exceeded",
                    "Model yêu cầu quá nhiều công cụ. Hãy thử hỏi ngắn gọn hơn.",
                )
            messages.append(
                {
                    "role": "assistant",
                    "content": message.get("content", ""),
                    "tool_calls": proposals,
                }
            )
            for proposal in proposals:
                calls += 1
                name = "invalid_tool"
                try:
                    name = proposal["function"]["name"]
                    arguments = proposal["function"].get("arguments", {})
                    if name == "lookup_order":
                        # Một lần tra mỗi lượt tránh model dò nhiều địa chỉ/email.
                        order_calls += 1
                        if order_calls > 1:
                            raise ValueError("Chỉ được tra một bộ mã/email mỗi lượt.")
                        self._verify_user_identifiers(arguments, history)
                    result = self.tools.execute(name, arguments)
                    data = {"ok": True, "result": result.data}
                    if result.source not in sources:
                        sources.append(result.source)
                except (ValueError, KeyError, TypeError, AttributeError):
                    data = {
                        "ok": False,
                        "message": "Tool hoặc đầu vào không được cho phép. Hỏi lại thông tin khi cần.",
                    }
                messages.append(
                    {
                        "role": "tool",
                        "tool_name": name if isinstance(name, str) else "invalid_tool",
                        "content": json.dumps(data, ensure_ascii=False),
                    }
                )
        raise ProviderError(
            "model_budget_exceeded", "Đã hết giới hạn xử lý của lượt này. Hãy thử hỏi cụ thể hơn."
        )

    def _verify_user_identifiers(self, arguments, history):
        verify_user_identifiers(arguments, history)
