"""Kế hoạch trả lời do backend tạo; không nhận câu trả lời tự do từ model."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from support_chat.domain.dialogue_state import DialogueState, OrderCode


class ReplyBlock(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    intent_index: int = Field(ge=0, le=3)
    kind: Literal[
        "policy",
        "order_status",
        "greeting",
        "social",
        "clarification",
        "unavailable",
        "handoff_suggestion",
    ]
    status: Literal["answered", "needs_input", "unavailable"]
    source_id: Optional[str] = Field(default=None, max_length=160)
    section_ids: list[str] = Field(default_factory=list, max_length=128)
    fields: list[str] = Field(default_factory=list, max_length=8)
    template_code: Optional[str] = Field(default=None, max_length=40)
    reference_codes: list[OrderCode] = Field(default_factory=list, max_length=4)


class ReplyPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    blocks: list[ReplyBlock] = Field(min_length=1, max_length=4)
    dialogue_state: Optional[DialogueState] = None
