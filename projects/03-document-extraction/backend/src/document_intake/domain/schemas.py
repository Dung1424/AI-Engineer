from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

DocumentKind = Literal["invoice", "contract"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TextLine(StrictModel):
    text: str
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    score: Optional[float] = Field(default=None, ge=0, le=1)
    box: Optional[list[float]] = None


class Page(StrictModel):
    number: int = Field(ge=1)
    text: str = Field(max_length=50000)
    method: Literal["text", "pypdf", "paddleocr"]
    lines: list[TextLine] = Field(default_factory=list)


class Evidence(StrictModel):
    page: int
    start: int
    end: int
    quote: str
    ocr_score: Optional[float] = None


class DocumentField(StrictModel):
    key: str
    label: str
    required: bool
    suggested_value: Optional[str] = None
    value: Optional[str] = None
    normalized: Optional[str] = None
    reviewed: bool = False
    evidence: list[Evidence] = Field(default_factory=list)


class Check(StrictModel):
    code: str
    severity: Literal["error", "warning", "info"]
    message: str
    field_keys: list[str] = Field(default_factory=list)


class FieldEdit(StrictModel):
    key: str = Field(min_length=1, max_length=64)
    value: Optional[str] = Field(default=None, max_length=2000)
    reviewed: bool


class ReviewRequest(StrictModel):
    revision: int = Field(ge=1)
    fields: list[FieldEdit] = Field(min_length=1, max_length=16)


class RevisionRequest(StrictModel):
    revision: int = Field(ge=1)


class DocumentSummary(StrictModel):
    id: str
    name: str
    kind: DocumentKind
    status: Literal["needs_review", "approved"]
    revision: int
    created_at: str
    updated_at: str
    field_count: int
    reviewed_count: int
    error_count: int
    engine: str


class DocumentDetail(DocumentSummary):
    pages: list[Page]
    fields: list[DocumentField]
    checks: list[Check]
    events: list[dict]
