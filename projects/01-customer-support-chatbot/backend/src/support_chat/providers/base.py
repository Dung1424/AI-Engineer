"""Service phụ thuộc hợp đồng nhỏ, có thể thay provider mà không đổi API/DB."""

from typing import Optional, Protocol

from support_chat.domain.entities import BotReply


class ChatProvider(Protocol):
    def reply(self, history: list, actor=None) -> BotReply: ...


class LLMClient(Protocol):
    """Giao thức message chuẩn; client không có quyền đọc dữ liệu cửa hàng."""

    def complete(
        self,
        messages: list,
        remaining: float,
        tools: Optional[list] = None,
        response_format: Optional[dict] = None,
        observation: Optional[dict] = None,
        temperature: float = 0.1,
    ) -> dict: ...

    def status(self) -> dict: ...

    def close(self) -> None: ...
