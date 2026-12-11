"""Hợp đồng fixture cho benchmark, chưa phải schema API sản phẩm."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class PolicyInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    topic: Literal["returns", "shipping"]


class OrderInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    order_code: str = Field(pattern=r"^MAY-[0-9]{4}$")


class ReplyBlock(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["policy", "order_status", "clarification", "unavailable", "greeting"]
    source_id: Optional[str] = None
    section_id: Optional[str] = None
    template_code: Optional[Literal["ask_order_code", "outside_scope", "not_found", "greeting"]] = (
        None
    )


class ReplyPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    blocks: list[ReplyBlock] = Field(min_length=1, max_length=4)


class PlannedToolCall(BaseModel):
    """Đề xuất của model; tên và arguments còn phải qua allowlist/schema khi thực thi."""

    model_config = ConfigDict(extra="forbid", strict=True)
    name: str = Field(min_length=1, max_length=128)
    arguments: dict


class ToolPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    calls: list[PlannedToolCall] = Field(max_length=6)
