"""Hợp đồng intent sản phẩm tách khỏi fixture M0 để giữ nguyên bằng chứng benchmark."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

IntentKind = Literal[
    "policy",
    "order_status",
    "greeting",
    "smalltalk",
    "thanks",
    "goodbye",
    "acknowledgment",
    "clarification",
    "unsupported",
    "unsupported_action",
    "unsafe_request",
    "handoff",
    "processing_failure",
]


class SupportIntent(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: IntentKind
    topic: Optional[str] = Field(default=None, max_length=40)
    evidence: str = Field(min_length=1, max_length=2000)
    order_codes: list[str] = Field(default_factory=list, max_length=4)
    reset_order_context: bool = False
    reference_confirmed: bool = False

    @model_validator(mode="after")
    def check_topic(self):
        if (self.kind == "policy") != (self.topic is not None):
            raise ValueError("Chỉ intent chính sách được và phải có topic.")
        if not self.evidence.strip():
            raise ValueError("Căn cứ không được trống.")
        return self


class SupportIntentPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    requests: list[SupportIntent] = Field(min_length=1, max_length=4)
