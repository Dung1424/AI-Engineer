"""Điều phối tool chỉ đọc cho Workers AI; không commit hội thoại hoặc giữ khóa DB."""

import json
import time

from support_chat.domain.entities import BotReply
from support_chat.domain.errors import ProviderError
from support_chat.providers.cloudflare_client import CloudflareClient
from support_chat.providers.prompts import SYSTEM_PROMPT
from support_chat.services.store_tools import verify_user_identifiers


class CloudflareProvider:
    def __init__(self, settings, tools, transport=None):
        self.settings = settings
        self.tools = tools
        self.client = CloudflareClient(settings, transport)

    def close(self):
        self.client.close()

    def status(self):
        return self.client.status()

    def reply(self, history):
        messages = [{"role": "system", "content": SYSTEM_PROMPT}, *history]
        deadline = time.monotonic() + self.settings.reply_timeout_seconds
        sources = []
        calls = 0
        order_calls = 0
        for round_number in range(1, self.settings.max_model_rounds + 1):
            message = self.client.complete(
                messages, deadline - time.monotonic(), tools=self.tools.definitions()
            )
            proposals = message.get("tool_calls", [])
            if not proposals:
                content = message["content"].strip()
                if not content or len(content) > 8000:
                    raise ProviderError(
                        "invalid_reply", "Model trả câu trả lời trống hoặc quá dài."
                    )
                return BotReply(content, sources, calls, round_number)
            if round_number == self.settings.max_model_rounds:
                # Không đọc thêm dữ liệu khi đã hết ngân sách gọi model để chốt câu trả lời.
                break
            if len(proposals) > self.settings.max_tool_calls - calls:
                raise ProviderError("tool_budget_exceeded", "Model yêu cầu quá nhiều công cụ.")
            messages.append(message)
            for proposal in proposals:
                calls += 1
                name = proposal["function"]["name"]
                arguments = json.loads(proposal["function"]["arguments"])
                try:
                    if name == "lookup_order":
                        order_calls += 1
                        if order_calls > 1:
                            raise ValueError("Chỉ tra một bộ mã/email mỗi lượt.")
                        verify_user_identifiers(arguments, history)
                    result = self.tools.execute(name, arguments)
                    data = {"ok": True, "result": result.data}
                    if result.source not in sources:
                        sources.append(result.source)
                except (ValueError, KeyError, TypeError, AttributeError):
                    data = {
                        "ok": False,
                        "message": "Tool hoặc đầu vào không được phép. Hỏi lại thông tin khi cần.",
                    }
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": proposal["id"],
                        "content": json.dumps(data, ensure_ascii=False),
                    }
                )
        raise ProviderError(
            "model_budget_exceeded", "Đã hết giới hạn xử lý. Hãy thử hỏi cụ thể hơn."
        )
