"""Giao tiếp Ollama; chuyển message chuẩn sang giao thức native, không chạy tool."""

import json

import httpx

from support_chat.domain.errors import ProviderError


class OllamaClient:
    def __init__(self, settings, transport=None):
        self.settings = settings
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

    @staticmethod
    def _messages(messages):
        native = []
        tool_names = {}
        for message in messages:
            row = {"role": message["role"], "content": message["content"]}
            if message.get("tool_calls"):
                row["tool_calls"] = []
                for call in message["tool_calls"]:
                    function = call["function"]
                    tool_names[call["id"]] = function["name"]
                    row["tool_calls"].append(
                        {
                            "function": {
                                "name": function["name"],
                                "arguments": json.loads(function["arguments"]),
                            }
                        }
                    )
            if message["role"] == "tool":
                row["tool_name"] = tool_names[message["tool_call_id"]]
            native.append(row)
        return native

    def complete(
        self,
        messages,
        remaining,
        tools=None,
        response_format=None,
        observation=None,
        temperature=0.1,
    ):
        observation = observation if observation is not None else {}
        observation.update(request_sent=False, usage=None)
        if not self.settings.ollama_model:
            raise ProviderError(
                "model_not_configured", "Chưa đặt SUPPORT_OLLAMA_MODEL trong backend/.env."
            )
        if remaining <= 0:
            raise ProviderError("provider_timeout", "Đã hết thời gian xử lý. Bạn có thể thử lại.")
        if response_format is not None:
            raise ProviderError(
                "provider_error", "Client Ollama tham chiếu chưa hỗ trợ schema của workflow này."
            )
        try:
            payload = {
                "model": self.settings.ollama_model,
                "messages": self._messages(messages),
                "stream": False,
                "options": {"temperature": temperature, "num_predict": 512},
            }
            if tools:
                payload["tools"] = tools
            observation["request_sent"] = True
            response = self.client.post(
                "/api/chat",
                timeout=max(0.1, remaining),
                json=payload,
            )
            observation["http_status"] = response.status_code
            response.raise_for_status()
            data = response.json()
            message = data["message"]
            calls = message.get("tool_calls", [])
            if (
                data.get("done") is not True
                or data.get("done_reason") == "length"
                or message.get("role") != "assistant"
                or not isinstance(message.get("content", ""), str)
                or not isinstance(calls, list)
                or len(calls) > self.settings.max_tool_calls
            ):
                raise ValueError("Envelope không hợp lệ.")
            normalized = []
            for index, call in enumerate(calls):
                function = call["function"]
                arguments = function.get("arguments", {})
                if not isinstance(function["name"], str) or not isinstance(arguments, dict):
                    raise ValueError("Tool call sai hợp đồng.")
                normalized.append(
                    {
                        "id": f"ollama_{index}",
                        "type": "function",
                        "function": {
                            "name": function["name"],
                            "arguments": json.dumps(arguments, ensure_ascii=False),
                        },
                    }
                )
            result = {"role": "assistant", "content": message.get("content", "")}
            if normalized:
                result["tool_calls"] = normalized
            return result
        except httpx.TimeoutException as exc:
            observation["failure_type"] = type(exc).__name__
            raise ProviderError(
                "provider_timeout", "Model phản hồi quá lâu. Bạn có thể thử lại."
            ) from exc
        except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as exc:
            observation["failure_type"] = type(exc).__name__
            raise ProviderError(
                "provider_error",
                "Model chưa sẵn sàng hoặc trả kết quả không hợp lệ. Kiểm tra cấu hình rồi thử lại.",
            ) from exc
