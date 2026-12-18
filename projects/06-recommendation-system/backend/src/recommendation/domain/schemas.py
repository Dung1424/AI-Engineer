"""Schema Pydantic nghiêm ngặt cho phản hồi người dùng, gợi ý, Policy động và Catalog CRUD."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

Mode = Literal["popular", "content", "collaborative", "hybrid"]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class FeedbackInput(InputModel):
    request_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    revision: int = Field(ge=0)
    action: Literal["view", "like", "hide", "preset", "reset", "onboarding"]
    item_id: Optional[str] = Field(default=None, min_length=1, max_length=60)
    value: Optional[bool] = None
    preset_id: Optional[Literal["foundation", "backend", "vision"]] = None
    categories: Optional[list[str]] = Field(default=None, max_length=6)

    @model_validator(mode="after")
    def check_action(self):
        if self.action in {"view", "like", "hide"}:
            if not self.item_id or self.preset_id is not None or self.categories is not None:
                raise ValueError("Thao tác cần đúng một tài nguyên.")
            if self.action == "view" and self.value is not None:
                raise ValueError("Lượt xem không nhận value.")
            if self.action in {"like", "hide"} and self.value is None:
                raise ValueError("Cần gửi trạng thái bật hoặc tắt.")
        elif self.action == "preset":
            if (
                self.preset_id is None
                or self.item_id is not None
                or self.value is not None
                or self.categories is not None
            ):
                raise ValueError("Chọn một kịch bản mẫu.")
        elif self.action == "onboarding":
            if self.categories is None or self.item_id is not None or self.preset_id is not None:
                raise ValueError("Cần danh sách chủ đề quan tâm.")
        elif (
            self.item_id is not None
            or self.value is not None
            or self.preset_id is not None
            or self.categories is not None
        ):
            raise ValueError("Đặt lại không nhận tài nguyên hoặc kịch bản.")
        return self


class RecommendationInput(InputModel):
    revision: int = Field(ge=0)
    mode: Mode = "hybrid"
    category: Optional[str] = Field(default=None, min_length=1, max_length=30)
    exclude_seen: bool = True
    top_k: int = Field(default=6, ge=1, le=12)
    diversity_lambda: Optional[float] = Field(default=None, ge=0.4, le=1.0)


class PolicyUpdateInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    content_weight: float = Field(ge=0.0, le=1.0)
    collaborative_weight: float = Field(ge=0.0, le=1.0)
    popular_weight: float = Field(ge=0.0, le=1.0)
    diversity_lambda: float = Field(ge=0.4, le=1.0)
    negative_penalty: float = Field(ge=0.0, le=0.8)
    cold_item_boost: float = Field(ge=0.0, le=0.3)
    recency_half_life_days: float = Field(ge=1.0, le=90.0)

    @model_validator(mode="after")
    def check_weights_positive(self):
        if self.content_weight + self.collaborative_weight + self.popular_weight <= 0:
            raise ValueError("Tổng trọng số các kênh phải lớn hơn 0.")
        return self


class CatalogItemCreateInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{2,58}$")
    title: str = Field(min_length=3, max_length=140)
    description: str = Field(min_length=10, max_length=400)
    body: str = Field(min_length=20, max_length=4000)
    category: str = Field(min_length=2, max_length=30)
    category_label: str = Field(min_length=2, max_length=60)
    tags: list[str] = Field(min_length=1, max_length=8)
    minutes: int = Field(default=6, ge=1, le=120)
    level: str = Field(default="Trung cấp", min_length=2, max_length=40)


class RetrainInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    include_live_interactions: bool = True
