from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

Kind = Literal["text", "image"]
SearchMode = Literal["all", "text", "description", "similar"]
SearchStrategy = Literal["hybrid", "dense", "lexical"]
FeedbackVerdict = Literal["positive", "negative"]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class TextInput(InputModel):
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(min_length=1, max_length=4000)
    tags: list[str] = Field(default_factory=list, max_length=10)


class RevisionInput(InputModel):
    revision: int = Field(ge=0)


class SearchInput(InputModel):
    mode: SearchMode = "all"
    strategy: SearchStrategy = "hybrid"
    query: str = Field(default="", max_length=500)
    asset_id: Optional[str] = Field(default=None, max_length=32)
    tags: list[str] = Field(default_factory=list, max_length=10)
    category: Optional[str] = Field(default=None, max_length=48)
    color: Optional[str] = Field(default=None, max_length=24)
    top_k: int = Field(default=6, ge=1, le=20)
    min_score: Optional[float] = Field(default=None, ge=-1, le=1, allow_inf_nan=False)

    @field_validator("asset_id")
    @classmethod
    def valid_id(cls, value):
        if value is not None and (
            len(value) != 32 or any(c not in "0123456789abcdef" for c in value)
        ):
            raise ValueError("Mã tài nguyên không hợp lệ.")
        return value


class FeedbackInput(InputModel):
    query_signature: str = Field(min_length=3, max_length=128)
    asset_id: str = Field(min_length=32, max_length=32)
    verdict: FeedbackVerdict

    @field_validator("asset_id")
    @classmethod
    def valid_feedback_id(cls, value):
        if any(c not in "0123456789abcdef" for c in value):
            raise ValueError("Mã tài nguyên không hợp lệ.")
        return value


class ImageUrlSearchInput(InputModel):
    url: str = Field(min_length=8, max_length=1000)
    refine_text: str = Field(default="", max_length=300)
    text_weight: float = Field(default=0.35, ge=0.0, le=0.75)
    top_k: int = Field(default=6, ge=1, le=20)
    min_score: Optional[float] = Field(default=None, ge=-1, le=1, allow_inf_nan=False)
    tags: list[str] = Field(default_factory=list, max_length=10)
    category: Optional[str] = Field(default=None, max_length=48)
    color: Optional[str] = Field(default=None, max_length=24)
    use_rerank: bool = False
