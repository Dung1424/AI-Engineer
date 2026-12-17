from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PersistedModel(BaseModel):
    """Bỏ qua khóa cũ (ví dụ classification từ bản trước) khi đọc snapshot SQLite lịch sử."""

    model_config = ConfigDict(extra="ignore")


class Quality(StrictModel):
    width: int = Field(gt=0, le=20000)
    height: int = Field(gt=0, le=20000)
    brightness: float = Field(ge=0, le=255)
    contrast: float = Field(ge=0)
    sharpness: float = Field(ge=0)
    dark_fraction: float = Field(ge=0, le=1)
    bright_fraction: float = Field(ge=0, le=1)


class Safety(StrictModel):
    status: Literal["not_configured", "ready", "unavailable", "error"]
    model: str
    fingerprint: Optional[str] = None
    revision: Optional[str] = None
    nsfw_score: Optional[float] = Field(default=None, ge=0, le=1)
    message: str


class QRCodeResult(StrictModel):
    found: bool = False
    payloads: list[str] = Field(default_factory=list, max_length=5)
    message: str = "Không phát hiện mã QR trên ảnh."


class PipelineStep(StrictModel):
    stage: str
    label: str
    status: Literal["passed", "flagged", "skipped", "fallback", "error"]
    duration_ms: int = Field(default=0, ge=0)
    detail: str = ""


class VisionAssessment(StrictModel):
    status: Literal["not_configured", "ready", "fallback", "skipped", "error"] = "not_configured"
    model: str = ""
    summary_vi: Optional[str] = None
    business_category: Optional[str] = None
    safety_risk: Optional[Literal["low", "medium", "high"]] = None
    flags: list[str] = Field(default_factory=list, max_length=12)
    reasoning_vi: Optional[str] = None
    error_code: Optional[str] = None
    skip_reason: Optional[str] = None
    latency_ms: Optional[int] = Field(default=None, ge=0)
    message: str = "Chưa cấu hình Cloudflare Vision; hệ thống chỉ kiểm chất lượng, QR và dHash."


class PerceptualMatch(StrictModel):
    matched_image_id: str
    matched_name: str
    matched_status: Literal["pending", "approved", "rejected"]
    hamming_distance: int = Field(ge=0, le=64)
    is_blocklist: bool = False


class Signal(StrictModel):
    code: str
    level: Literal["info", "warning", "attention"]
    label: str
    message: str


class Policy(PersistedModel):
    version: Literal["local-v1", "local-v2", "local-v3"] = "local-v3"
    min_short_side: int = Field(default=224, ge=64, le=2000)
    dark_brightness: float = Field(default=40.0, ge=5.0, le=120.0)
    bright_brightness: float = Field(default=225.0, ge=150.0, le=252.0)
    blur_threshold: float = Field(default=45.0, ge=5.0, le=500.0)
    nsfw_review_threshold: float = Field(default=0.6, ge=0.1, le=0.99)
    phash_max_distance: int = Field(default=8, ge=0, le=20)
    vision_mode: Literal["safety_gated", "strict_cost_gated", "always", "off"] = "safety_gated"
    auto_approve_low_risk: bool = False


class PolicyUpdateRequest(StrictModel):
    min_short_side: int = Field(default=224, ge=64, le=2000)
    dark_brightness: float = Field(default=40.0, ge=5.0, le=120.0)
    bright_brightness: float = Field(default=225.0, ge=150.0, le=252.0)
    blur_threshold: float = Field(default=45.0, ge=5.0, le=500.0)
    nsfw_review_threshold: float = Field(default=0.6, ge=0.1, le=0.99)
    phash_max_distance: int = Field(default=8, ge=0, le=20)
    vision_mode: Literal["safety_gated", "strict_cost_gated", "always", "off"] = "safety_gated"
    auto_approve_low_risk: bool = False


class Analysis(PersistedModel):
    quality: Quality
    safety: Safety
    qr: QRCodeResult = Field(default_factory=QRCodeResult)
    vision: VisionAssessment = Field(default_factory=VisionAssessment)
    perceptual_hash: str = ""
    perceptual_matches: list[PerceptualMatch] = Field(default_factory=list, max_length=10)
    pipeline_trace: list[PipelineStep] = Field(default_factory=list, max_length=12)
    signals: list[Signal]
    recommendation: Literal["review", "check_quality", "check_content"]
    routing_lane: Literal["red", "yellow", "green"] = "yellow"
    risk_score: int = Field(default=0, ge=0, le=100)
    priority: Literal["normal", "high", "critical"] = "normal"
    sensitive_blur: bool = False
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
    routing_lane: Literal["red", "yellow", "green"] = "yellow"
    risk_score: int = 0
    priority: Literal["normal", "high", "critical"] = "normal"
    sensitive_blur: bool = False
    processing_state: Literal["queued", "running", "done", "failed"] = "done"
    processing_stage: str = ""
    processing_error: str = ""
    perceptual_hash: str = ""
    qr_found: bool = False
    vision_status: str = "not_configured"
    signal_codes: list[str] = Field(default_factory=list)
    business_group: Optional[str] = None
    summary_vi: Optional[str] = None
    category: str
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[str] = None
    created_at: str
    updated_at: str


class ImageDetail(ImageSummary):
    analysis: Analysis
    reason: str
    history: list[dict]
