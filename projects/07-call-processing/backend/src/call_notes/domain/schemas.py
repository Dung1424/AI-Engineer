"""Schema Pydantic cho bản ghi cuộc gọi, Dual ASR, Tóm tắt, Chấm điểm Nhân viên (QA) & Cảm xúc Khách hàng."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

SentimentLabel = Literal["positive", "neutral", "negative", "frustrated"]
RiskLevel = Literal["low", "medium", "high"]
SpeakerRole = Literal["agent", "customer", "unknown"]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class RevisionInput(InputModel):
    revision: int = Field(ge=0)


class JobInput(RevisionInput):
    request_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    kind: Literal["transcribe", "summarize"]
    provider: Literal["cloudflare_whisper", "cloudflare_llm"]
    language: Literal["auto", "vi", "en"] = "vi"
    # Chép lời xong thì tự chạy tiếp phân tích QA/cảm xúc bằng Cloudflare LLM.
    auto_summarize: bool = False


class SegmentEdit(InputModel):
    id: int = Field(ge=0)
    text: str = Field(min_length=1, max_length=1400)
    speaker: Optional[SpeakerRole] = None


class TranscriptEdit(RevisionInput):
    segments: list[SegmentEdit] = Field(min_length=1, max_length=160)


class Citation(InputModel):
    segment_id: int = Field(ge=0)
    quote: str = Field(min_length=4, max_length=500)


class Point(InputModel):
    text: str = Field(min_length=4, max_length=700)
    citations: list[Citation] = Field(min_length=1, max_length=3)


class Action(Point):
    assignee: Optional[str] = Field(default=None, min_length=1, max_length=80)
    due: Optional[str] = Field(default=None, min_length=1, max_length=100)


class QACriterion(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    key: str = Field(min_length=2, max_length=40)
    label: str = Field(min_length=2, max_length=120)
    score: int = Field(ge=0, le=25)
    max_score: int = Field(ge=5, le=25)
    reason: str = Field(min_length=2, max_length=400)
    citations: list[Citation] = Field(default_factory=list, max_length=2)


class AgentScorecard(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    total_score: int = Field(ge=0, le=100)
    grade: str = Field(min_length=2, max_length=40)
    criteria: list[QACriterion] = Field(min_length=1, max_length=5)
    strengths: list[str] = Field(default_factory=list, max_length=4)
    coaching_tips: list[str] = Field(default_factory=list, max_length=4)


class SentimentTrajectory(BaseModel):
    model_config = ConfigDict(extra="forbid")
    opening: SentimentLabel = "neutral"
    middle: SentimentLabel = "neutral"
    closing: SentimentLabel = "neutral"


class SentimentSignal(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    segment_id: int = Field(ge=0)
    quote: str = Field(min_length=4, max_length=500)
    polarity: SentimentLabel
    note: str = Field(min_length=2, max_length=240)


class CustomerSentiment(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    label: SentimentLabel
    score: int = Field(ge=0, le=100)
    escalation_risk: RiskLevel
    trajectory: SentimentTrajectory = Field(default_factory=SentimentTrajectory)
    summary: str = Field(default="", max_length=500)
    signals: list[SentimentSignal] = Field(default_factory=list, max_length=4)


class ReportContent(InputModel):
    summary: Optional[str] = Field(default=None, max_length=900)
    key_points: list[Point] = Field(max_length=4)
    decisions: list[Point] = Field(max_length=4)
    actions: list[Action] = Field(max_length=6)
    warnings: list[str] = Field(max_length=4)
    agent_scorecard: Optional[AgentScorecard] = None
    customer_sentiment: Optional[CustomerSentiment] = None
    speaker_labels: dict[str, SpeakerRole] = Field(default_factory=dict)


class ReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    revision: int = Field(ge=0)
    status: Literal["reviewed", "needs_changes"]
    note: str = Field(min_length=5, max_length=600)
    final_qa_score: Optional[int] = Field(default=None, ge=0, le=100)
