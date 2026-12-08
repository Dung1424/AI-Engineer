"""Giao ước HTTP, không chứa logic fit hoặc đọc file CSV."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    message_length: Optional[int] = Field(default=None, ge=1, le=10000)
    previous_contacts: Optional[int] = Field(default=None, ge=0, le=20)
    channel: Optional[Literal["email", "chat", "phone"]] = None
    customer_tier: Optional[Literal["standard", "premium"]] = None

    @model_validator(mode="after")
    def require_some_information(self):
        if all(value is None for value in self.model_dump().values()):
            raise ValueError("Cần ít nhất một đặc trưng có giá trị; không dự báo từ yêu cầu rỗng.")
        return self


class PredictionResponse(BaseModel):
    needs_follow_up: int
    predicted_probability: float = Field(ge=0, le=1)
    threshold: float = Field(ge=0, le=1)
    model_version: str
