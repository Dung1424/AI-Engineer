"""Các giá trị trao đổi giữa service, provider và repository."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Reservation:
    turn_id: str
    attempt_token: str
    history: list
    provider: str
    completed_reply: object = None
    bot_epoch: int = 0


@dataclass(frozen=True)
class ToolResult:
    name: str
    data: dict
    source: dict


@dataclass(frozen=True)
class BotReply:
    content: str
    sources: list = field(default_factory=list)
    tool_calls: int = 0
    model_rounds: int = 0
    reply_plan: dict = field(default_factory=dict)
    trace: dict = field(default_factory=dict)
