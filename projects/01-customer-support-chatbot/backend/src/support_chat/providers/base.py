"""Service phụ thuộc hợp đồng nhỏ, có thể thay provider mà không đổi API/DB."""

from typing import Protocol

from support_chat.domain.entities import BotReply


class ChatProvider(Protocol):
    def reply(self, history: list) -> BotReply: ...
