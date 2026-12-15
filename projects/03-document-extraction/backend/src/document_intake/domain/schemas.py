from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

DocumentKind = Literal["invoice", "contract"]
UploadKind = Literal["auto", "invoice", "contract"]
DocumentStatus = Literal["needs_review", "approved", "rejected"]
FieldSource = Literal["rules", "llm", "hybrid_agreed", "manual", "none"]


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
    method: Literal["text", "pypdf", "paddleocr", "docx"]
    lines: list[TextLine] = Field(default_factory=list)
    width: Optional[int] = Field(default=None, ge=1)
    height: Optional[int] = Field(default=None, ge=1)


class Evidence(StrictModel):
    page: int
    start: int
    end: int
    quote: str
    ocr_score: Optional[float] = None
    box: Optional[list[float]] = None


class DocumentField(StrictModel):
    key: str
    label: str
    required: bool
    suggested_value: Optional[str] = None
    value: Optional[str] = None
    normalized: Optional[str] = None
    reviewed: bool = False
    source: FieldSource = "none"
    evidence: list[Evidence] = Field(default_factory=list)


class LineItem(StrictModel):
    description: str
    quantity: Optional[str] = None
    unit_price: Optional[str] = None
    amount: Optional[str] = None
    tax_rate: Optional[str] = None
    normalized_amount: Optional[str] = None
    evidence: list[Evidence] = Field(default_factory=list)


class LineItemEdit(StrictModel):
    description: str = Field(min_length=1, max_length=300)
    quantity: Optional[str] = Field(default=None, max_length=40)
    unit_price: Optional[str] = Field(default=None, max_length=60)
    amount: Optional[str] = Field(default=None, max_length=60)
    tax_rate: Optional[str] = Field(default=None, max_length=20)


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
    line_items: Optional[list[LineItemEdit]] = Field(default=None, max_length=100)


class RevisionRequest(StrictModel):
    revision: int = Field(ge=1)


class RejectRequest(StrictModel):
    revision: int = Field(ge=1)
    reason: str = Field(min_length=3, max_length=500)


class DocumentSummary(StrictModel):
    id: str
    name: str
    kind: DocumentKind
    status: DocumentStatus
    revision: int
    created_at: str
    updated_at: str
    field_count: int
    reviewed_count: int
    error_count: int
    line_item_count: int = 0
    engine: str
    classified_kind: Optional[DocumentKind] = None
    classification_confidence: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None
    rejection_reason: Optional[str] = None


class DocumentDetail(DocumentSummary):
    pages: list[Page]
    fields: list[DocumentField]
    line_items: list[LineItem] = Field(default_factory=list)
    checks: list[Check]
    events: list[dict]
    extraction_meta: dict = Field(default_factory=dict)
