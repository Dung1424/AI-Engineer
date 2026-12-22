from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

FEATURES = [
    "hour",
    "day_of_week",
    "active_users",
    "requests_per_minute",
    "error_rate",
    "latency_ms",
    "previous_tickets",
]
ANOMALY_FEATURES = ["active_users", "requests_per_minute", "error_rate", "latency_ms"]
TARGET = "next_hour_tickets"
FEATURE_INFO = [
    {"name": "hour", "label": "Giờ quan sát", "min": 0, "max": 23, "step": 1, "unit": "giờ"},
    {
        "name": "day_of_week",
        "label": "Ngày trong tuần",
        "min": 0,
        "max": 6,
        "step": 1,
        "unit": "0 = thứ Hai, 6 = Chủ nhật",
    },
    {
        "name": "active_users",
        "label": "Người dùng hoạt động",
        "min": 0,
        "max": 100000,
        "step": 1,
        "unit": "người",
    },
    {
        "name": "requests_per_minute",
        "label": "Lưu lượng yêu cầu",
        "min": 0,
        "max": 1000000,
        "step": 0.1,
        "unit": "request/phút",
    },
    {
        "name": "error_rate",
        "label": "Tỷ lệ lỗi",
        "min": 0,
        "max": 1,
        "step": 0.001,
        "unit": "0–1; 0,02 = 2%",
    },
    {
        "name": "latency_ms",
        "label": "Độ trễ trung bình",
        "min": 1,
        "max": 30000,
        "step": 0.1,
        "unit": "ms",
    },
    {
        "name": "previous_tickets",
        "label": "Yêu cầu hỗ trợ giờ vừa qua",
        "min": 0,
        "max": 10000,
        "step": 1,
        "unit": "yêu cầu",
    },
]


class InputModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, allow_inf_nan=False, str_strip_whitespace=True
    )


class Features(InputModel):
    hour: int = Field(ge=0, le=23)
    day_of_week: int = Field(ge=0, le=6)
    active_users: int = Field(ge=0, le=100000)
    requests_per_minute: float = Field(ge=0, le=1000000)
    error_rate: float = Field(ge=0, le=1)
    latency_ms: float = Field(ge=1, le=30000)
    previous_tickets: int = Field(ge=0, le=10000)


class TrainInput(InputModel):
    request_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    tail_percent: Literal[1, 2, 3, 5, 8, 10, 15] = 5


class PredictInput(InputModel):
    request_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    features: Features


class ReviewInput(InputModel):
    revision: int = Field(ge=0)
    status: Literal["confirmed", "false_alarm", "needs_context"]
    note: str = Field(min_length=5, max_length=600)


class BriefInput(InputModel):
    mode: Literal["auto", "cloudflare", "deterministic"] = "auto"
