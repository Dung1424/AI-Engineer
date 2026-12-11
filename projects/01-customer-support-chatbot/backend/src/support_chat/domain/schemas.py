"""Hợp đồng API và tool; dùng kiểu strict, cấm trường không thuộc giao ước."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictSchema(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class CreateConversation(StrictSchema):
    provider: Optional[Literal["cloudflare", "ollama", "demo"]] = None


class RenameConversation(StrictSchema):
    title: str = Field(min_length=1, max_length=100)

    @field_validator("title")
    @classmethod
    def trim_title(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Tiêu đề không được để trống.")
        return value


class SendMessage(StrictSchema):
    content: str = Field(min_length=1, max_length=2000)
    request_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{8,80}$")

    @field_validator("content")
    @classmethod
    def trim_content(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Tin nhắn không được để trống.")
        return value


class HandoffRequest(StrictSchema):
    reason: str = Field(min_length=3, max_length=500)

    @field_validator("reason")
    @classmethod
    def trim_reason(cls, value):
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Cần mô tả lý do ít nhất ba ký tự.")
        return value


class FeedbackRequest(StrictSchema):
    rating: Optional[Literal[-1, 1]] = None

    @field_validator("rating", mode="before")
    @classmethod
    def reject_boolean(cls, value):
        if isinstance(value, bool):
            raise ValueError("Đánh giá phải là -1, 1 hoặc null.")
        return value


class PolicyArguments(StrictSchema):
    topic: Literal["all", "shipping", "returns", "payment", "contact"] = "all"


class OrderArguments(StrictSchema):
    order_code: str = Field(pattern=r"^MAY-[0-9]{4}$")
    email: str = Field(min_length=3, max_length=120)


class ConversationResponse(BaseModel):
    id: str
    title: str
    provider: Literal["cloudflare", "ollama", "demo"]
    status: Literal["active", "handoff"]
    created_at: str
    updated_at: str


class MessageResponse(BaseModel):
    id: str
    turn_id: str
    request_id: str
    role: Literal["user", "assistant"]
    content: str
    rating: Optional[int]
    created_at: str
    turn_status: Literal["running", "completed", "failed"]
    error_code: Optional[str]
    error_message: Optional[str]
    sources: list[dict]
    tool_calls: int
    model_rounds: int


class ConversationPage(BaseModel):
    items: list[ConversationResponse]
    total: int


class ConversationDetail(ConversationResponse):
    messages: list[MessageResponse]
    ticket: Optional[dict]


class SendResponse(BaseModel):
    turn_id: str
    request_id: str
    replayed: bool
    message: MessageResponse
