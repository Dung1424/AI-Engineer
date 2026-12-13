"""Điều phối model/tool; không chứa giao thức HTTP, SQL hoặc commit lượt chat."""

import json
import time

from support_chat.domain.entities import BotReply
from support_chat.domain.errors import ProviderError
from support_chat.providers.base import LLMClient


class ChatOrchestrator:
    def __init__(self, client: LLMClient, executor, workflow):
        self.client = client
        self.executor = executor
        self.workflow = workflow

    def reply(self, history, actor=None):
        messages = [{"role": "system", "content": self.workflow.system_prompt}] + [
            {"role": row["role"], "content": row["content"]} for row in history
        ]
        deadline = time.monotonic() + self.workflow.reply_timeout_seconds
        execution = self.executor.start_turn(history, actor)
        for round_number in range(1, self.workflow.max_model_rounds + 1):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise ProviderError(
                    "provider_timeout", "Đã hết thời gian xử lý. Bạn có thể thử lại."
                )
            message = self.client.complete(messages, remaining, tools=self.executor.definitions())
            if time.monotonic() >= deadline:
                raise ProviderError(
                    "provider_timeout", "Đã hết thời gian xử lý. Bạn có thể thử lại."
                )
            proposals = message.get("tool_calls", [])
            if not proposals:
                content = message["content"].strip()
                if not content or len(content) > 8000:
                    raise ProviderError(
                        "invalid_reply", "Model trả câu trả lời trống hoặc quá dài."
                    )
                return BotReply(content, execution.sources, execution.calls, round_number)
            if round_number == self.workflow.max_model_rounds:
                # Dành ngân sách chốt câu trả lời; không đọc thêm ở vòng cuối.
                break
            execution.ensure_capacity(len(proposals))
            messages.append(message)
            for proposal in proposals:
                name = proposal["function"]["name"]
                arguments = json.loads(proposal["function"]["arguments"])
                try:
                    result = execution.execute(name, arguments)
                    data = {"ok": True, "result": result.data}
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
