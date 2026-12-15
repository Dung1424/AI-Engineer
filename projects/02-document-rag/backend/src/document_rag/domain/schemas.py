"""Request, model draft và dữ liệu chỉ mục trao đổi giữa các lớp."""

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictSchema(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class IndexRequest(StrictSchema):
    backend: Optional[Literal["cloudflare", "tfidf", "sentence_transformers"]] = None


class RetrievalRequest(StrictSchema):
    question: str = Field(min_length=3, max_length=2000)
    top_k: int = Field(default=3, ge=1, le=8)
    min_score: float = Field(default=0.18, ge=0, le=1, allow_inf_nan=False)
    document_ids: list[str] = Field(default_factory=list, max_length=40)

    @field_validator("question")
    @classmethod
    def trim_question(cls, value):
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Câu hỏi cần ít nhất ba ký tự.")
        return value

    @field_validator("document_ids")
    @classmethod
    def unique_ids(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("Danh sách tài liệu không được lặp.")
        return value


class AskRequest(RetrievalRequest):
    mode: Optional[Literal["cloudflare", "extractive", "ollama"]] = None
    request_id: str = Field(pattern=r"^[A-Za-z0-9_-]{8,80}$")


class GenerationDraft(StrictSchema):
    answer: str = Field(max_length=6000)
    citation_ids: list[str] = Field(max_length=8)
    abstained: bool
    claims: list[dict] = Field(default_factory=list)
    observation: dict = Field(default_factory=dict)


class ChunkData(StrictSchema):
    id: str
    document_id: str
    title: str
    page: int = Field(ge=1)
    ordinal: int = Field(ge=0)
    start: int = Field(ge=0)
    end: int = Field(gt=0)
    text: str = Field(min_length=1, max_length=1500)
    document_sha256: str
    section_path: str = ""


class EvidenceResponse(BaseModel):
    chunk_id: str
    document_id: str
    document_title: str
    document_sha256: str
    page: int
    start: int
    end: int
    quote: str
    score: float
    section_path: str = ""
    source_type: str = "ranked"


class TraceResponse(BaseModel):
    stage: str
    title: str
    duration_ms: float
    detail: str


class AnswerResponse(BaseModel):
    id: str
    question: str
    mode: Literal["cloudflare", "extractive", "ollama"]
    retrieval_backend: Literal["cloudflare", "tfidf", "sentence_transformers"]
    index_id: str
    corpus_revision: int
    answer: str
    abstained: bool
    claims: list[dict] = Field(default_factory=list)
    citations: list[EvidenceResponse]
    retrieved: list[EvidenceResponse]
    context_ids: list[str]
    parameters: AskRequest
    trace: list[TraceResponse]
    diagnostics: dict = Field(default_factory=dict)
    duration_ms: float
    created_at: str
    completed_at: str
    replayed: bool


class DocumentResponse(BaseModel):
    id: str
    title: str
    filename: str
    format: Literal["md", "txt", "pdf"]
    sha256: str
    character_count: int
    created_at: str
    page_count: int
    family_id: str
    version: int
    is_active: bool
    chunk_count: int


class DocumentDetailResponse(DocumentResponse):
    pages: list[str]
    chunks: list[ChunkData]


class UploadResponse(BaseModel):
    document: DocumentDetailResponse
    duplicate: bool
