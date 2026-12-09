from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Quality(StrictModel):
    width: int = Field(gt=0, le=20000)
    height: int = Field(gt=0, le=20000)
    brightness: float = Field(ge=0, le=255)
    contrast: float = Field(ge=0)
    sharpness: float = Field(ge=0)
    dark_fraction: float = Field(ge=0, le=1)
    bright_fraction: float = Field(ge=0, le=1)


class Prediction(StrictModel):
    class_id: int = Field(ge=0, le=999)
    label: str
    display_label: str
    score: float = Field(ge=0, le=1)


class Classification(StrictModel):
    status: Literal["ready", "unavailable", "error"]
    model: str
    fingerprint: Optional[str] = None
    predictions: list[Prediction] = Field(default_factory=list, max_length=5)
    message: str


class Safety(StrictModel):
    status: Literal["not_configured", "ready", "unavailable", "error"]
    model: str
    fingerprint: Optional[str] = None
    revision: Optional[str] = None
    nsfw_score: Optional[float] = Field(default=None, ge=0, le=1)
    message: str


class Signal(StrictModel):
    code: str
    level: Literal["info", "warning", "attention"]
    label: str
    message: str


class Policy(StrictModel):
    version: Literal["local-v1"] = "local-v1"
    min_short_side: int = 224
    dark_brightness: float = 40
    bright_brightness: float = 225
    blur_threshold: float = 45
    uncertain_top1: float = 0.35
    nsfw_review_threshold: float = 0.6


class Analysis(StrictModel):
    quality: Quality
    classification: Classification
    safety: Safety
    signals: list[Signal]
    recommendation: Literal["review", "check_quality", "check_content"]
    policy: Policy
    duration_ms: int = Field(ge=0)


class ReviewRequest(StrictModel):
    revision: int = Field(ge=1)
    decision: Literal["approved", "rejected", "pending"]
    reason: str = Field(min_length=5, max_length=1000)
    category: str = Field(default="", max_length=100)
    inspected: bool


class RevisionRequest(StrictModel):
    revision: int = Field(ge=1)


class ImageSummary(StrictModel):
    id: str
    name: str
    width: int
    height: int
    status: Literal["pending", "approved", "rejected"]
    revision: int
    recommendation: str
    top_label: Optional[str] = None
    category: str
    created_at: str
    updated_at: str


class ImageDetail(ImageSummary):
    analysis: Analysis
    reason: str
    history: list[dict]
