"""Tách đối tượng, thông tin đang chờ và chủ đề; không lưu nội dung bản ghi đơn."""

from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, Field

OrderCode = Annotated[str, Field(pattern=r"^MAY-[0-9]{4}$")]


class DialogueState(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    order_code: Optional[OrderCode] = None
    awaiting_order: bool = False
    order_choices: list[OrderCode] = Field(default_factory=list, max_length=4)
    policy_topic: Optional[str] = Field(default=None, max_length=40)
    order_reference_at: Optional[float] = Field(default=None, ge=0)
    requires_order_confirmation: bool = False
    awaiting_order_confirmation: bool = False
    # Chỉ đọc được dữ liệu cũ; không còn quyết định thời hạn theo số lượt xã giao.
    remaining_turns: Optional[int] = Field(default=None, ge=0, le=2, exclude=True)
