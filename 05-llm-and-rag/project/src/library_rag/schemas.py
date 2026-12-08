"""Giao ước request, chunk, draft và câu trả lời công khai."""
from typing import List
from pydantic import BaseModel, ConfigDict, Field, field_validator

class Chunk(BaseModel):
    model_config=ConfigDict(extra='forbid')
    chunk_id: str
    document_id: str
    text: str=Field(min_length=1,max_length=2000)
    start: int=Field(ge=0)
    end: int=Field(gt=0)

class SearchHit(BaseModel):
    chunk: Chunk
    score: float

class AskRequest(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    question: str=Field(min_length=3,max_length=1000)
    top_k: int=Field(default=3,ge=1,le=5)
    @field_validator('question')
    @classmethod
    def trim_question(cls,value):
        value=value.strip()
        if len(value)<3: raise ValueError('Câu hỏi phải có ít nhất ba ký tự sau khi bỏ khoảng trắng.')
        return value

class GenerationDraft(BaseModel):
    model_config=ConfigDict(extra='forbid',strict=True)
    answer: str=Field(max_length=4000)
    citation_ids: List[str]=Field(max_length=5)
    abstained: bool

class Citation(BaseModel):
    chunk_id: str
    document_id: str
    quote: str

class AskResponse(BaseModel):
    answer: str
    abstained: bool
    citations: List[Citation]
    mode: str
    retrieval_backend: str
    index_fingerprint: str
    retrieved_ids: List[str]
    latency_ms: float
