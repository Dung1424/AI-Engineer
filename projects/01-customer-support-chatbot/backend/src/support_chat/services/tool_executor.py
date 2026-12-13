"""Ranh giới thực thi công cụ dùng chung; bộ đếm chỉ tồn tại trong từng lượt."""

from support_chat.domain.errors import ProviderError
from support_chat.services.store_tools import verify_user_identifiers


class ToolExecutor:
    def __init__(self, tools, max_tool_calls):
        self.tools = tools
        self.max_tool_calls = max_tool_calls

    def definitions(self):
        return self.tools.definitions()

    def start_turn(self, history, actor=None):
        return ToolExecution(self.tools, self.max_tool_calls, history, actor)


class ToolExecution:
    """Kiểm mọi đề xuất, kể cả đề xuất bị từ chối, trước khi đọc nguồn."""

    def __init__(self, tools, max_tool_calls, history, actor=None):
        self.tools = tools
        self.max_tool_calls = max_tool_calls
        self.history = history
        self.actor = actor
        self.calls = 0
        self.order_calls = 0
        self.sources = []

    def ensure_capacity(self, proposed_calls):
        if proposed_calls > self.max_tool_calls - self.calls:
            raise ProviderError("tool_budget_exceeded", "Model yêu cầu quá nhiều công cụ.")

    def execute(self, name, arguments):
        self.ensure_capacity(1)
        self.calls += 1
        if name == "lookup_order":
            self.order_calls += 1
            if self.order_calls > 1:
                raise ValueError("Chỉ tra một bộ mã/email mỗi lượt.")
            verify_user_identifiers(arguments, self.history)
        # StoreTools giữ allowlist và schema, không được gọi repository từ model client.
        result = self.tools.execute(name, arguments, actor=self.actor)
        if result.source not in self.sources:
            self.sources.append(result.source)
        return result
