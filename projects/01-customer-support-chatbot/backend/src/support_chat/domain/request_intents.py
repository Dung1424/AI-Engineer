"""Model chỉ nhận diện ý định và đoạn câu hỏi làm căn cứ, không đề xuất dữ liệu nghiệp vụ."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class RequestIntent(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    kind: Literal["order_status", "policy", "unsupported", "greeting"]
    topic: Optional[Literal["returns", "shipping"]] = None
    evidence: str = Field(min_length=1, max_length=240)

    @model_validator(mode="after")
    def validate_topic(self):
        if (self.kind == "policy") != (self.topic is not None):
            raise ValueError("Chỉ ý định hỏi chính sách được và phải có topic.")
        if not self.evidence.strip():
            raise ValueError("Căn cứ phải là một đoạn có nghĩa trong câu hỏi.")
        return self


class IntentPlan(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    requests: list[RequestIntent] = Field(min_length=1, max_length=4)
