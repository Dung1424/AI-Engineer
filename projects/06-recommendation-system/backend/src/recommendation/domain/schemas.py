from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

Mode = Literal["popular", "content", "collaborative", "hybrid"]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class FeedbackInput(InputModel):
    request_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    revision: int = Field(ge=0)
    action: Literal["view", "like", "hide", "preset", "reset"]
    item_id: Optional[str] = Field(default=None, min_length=1, max_length=60)
    value: Optional[bool] = None
    preset_id: Optional[Literal["foundation", "backend", "vision"]] = None

    @model_validator(mode="after")
    def check_action(self):
        if self.action in {"view", "like", "hide"}:
            if not self.item_id or self.preset_id is not None:
                raise ValueError("Thao tác cần đúng một tài nguyên.")
            if self.action == "view" and self.value is not None:
                raise ValueError("Lượt xem không nhận value.")
            if self.action in {"like", "hide"} and self.value is None:
                raise ValueError("Cần gửi trạng thái bật hoặc tắt.")
        elif self.action == "preset":
            if self.preset_id is None or self.item_id is not None or self.value is not None:
                raise ValueError("Chọn một kịch bản mẫu.")
        elif self.item_id is not None or self.value is not None or self.preset_id is not None:
            raise ValueError("Đặt lại không nhận tài nguyên hoặc kịch bản.")
        return self


class RecommendationInput(InputModel):
    revision: int = Field(ge=0)
    mode: Mode = "hybrid"
    category: Optional[str] = Field(default=None, min_length=1, max_length=30)
    exclude_seen: bool = True
    top_k: int = Field(default=6, ge=1, le=12)
