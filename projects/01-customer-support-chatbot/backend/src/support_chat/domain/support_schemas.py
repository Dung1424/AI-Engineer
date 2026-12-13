"""Lệnh hỗ trợ phải mang revision đã đọc và khóa retry của client."""

from typing import Literal

from pydantic import Field

from support_chat.domain.schemas import SendMessage, StrictSchema


class TicketAction(StrictSchema):
    request_id: str = Field(pattern=r"^[a-zA-Z0-9_-]{8,80}$")
    expected_revision: int = Field(ge=1)


class StaffMessage(SendMessage):
    expected_revision: int = Field(ge=1)


class ResolveTicket(TicketAction):
    mode: Literal["resolved", "bot"]
