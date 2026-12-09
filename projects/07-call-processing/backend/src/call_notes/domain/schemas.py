from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)


class RevisionInput(InputModel):
    revision: int = Field(ge=0)


class JobInput(RevisionInput):
    request_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    kind: Literal["transcribe", "summarize"]
    provider: Literal["whisper", "extractive", "ollama"]
    language: Literal["auto", "vi", "en"] = "vi"


class SegmentEdit(InputModel):
    id: int = Field(ge=0)
    text: str = Field(min_length=1, max_length=1400)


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


class ReportContent(InputModel):
    key_points: list[Point] = Field(max_length=4)
    decisions: list[Point] = Field(max_length=4)
    actions: list[Action] = Field(max_length=6)
    warnings: list[str] = Field(max_length=4)


class ReviewInput(RevisionInput):
    status: Literal["reviewed", "needs_changes"]
    note: str = Field(min_length=5, max_length=600)
