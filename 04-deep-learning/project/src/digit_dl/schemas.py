"""Phản hồi công khai dùng nhãn chuỗi và phân bố điểm mười lớp."""
from typing import Dict
from pydantic import BaseModel, Field

class PredictionResponse(BaseModel):
    label: str
    predicted_probability: float = Field(ge=0, le=1)
    probabilities: Dict[str, float]
    model_version: str
