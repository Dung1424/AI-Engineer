"""Hợp đồng API và tool; dùng kiểu strict, cấm trường không thuộc giao ước."""

import uuid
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


class SupportRequest(StrictSchema):
    # Tương thích client trước M5; giao diện mới luôn gửi key tường minh.
    request_id: str = Field(
        default_factory=lambda: uuid.uuid4().hex, pattern=r"^[a-zA-Z0-9_-]{8,80}$"
    )
    expected_revision: Optional[int] = Field(default=None, ge=1)


class HandoffRequest(SupportRequest):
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
    topic: str = Field(default="all", pattern=r"^[a-z][a-z0-9_-]{0,39}$")


class OrderArguments(StrictSchema):
    order_code: str = Field(pattern=r"^MAY-[0-9]{4}$")


class ConversationResponse(BaseModel):
    id: str
    title: str
    provider: Literal["cloudflare", "ollama", "demo"]
    status: Literal["active", "waiting_staff", "staff_active", "resolved"]
    revision: int = 1
    created_at: str
    updated_at: str


class MessageResponse(BaseModel):
    id: str
    turn_id: Optional[str]
    request_id: str
    role: Literal["user", "assistant", "staff", "system"]
    sequence: int
    author_id: Optional[str] = None
    content: str
    rating: Optional[int]
    created_at: str
    turn_status: Literal["running", "completed", "failed", "cancelled"]
    error_code: Optional[str]
    error_message: Optional[str]
    sources: list[dict]
    tool_calls: int
    model_rounds: int
    action: Optional[dict] = None


class ConversationPage(BaseModel):
    items: list[ConversationResponse]
    total: int


class ConversationDetail(ConversationResponse):
    messages: list[MessageResponse]
    ticket: Optional[dict]
    cursor: int
    has_more: bool = False
    turn_updates: list[dict] = Field(default_factory=list)


class SendResponse(BaseModel):
    turn_id: Optional[str]
    request_id: str
    replayed: bool
    message: MessageResponse


class Credentials(StrictSchema):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=12, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        import re

        value = value.strip().casefold()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Email chưa đúng định dạng.")
        return value


class StructuredOrderAction(StrictSchema):
    order_code: str = Field(pattern=r"^MAY-[0-9]{4}$")
    request_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{8,80}$")
