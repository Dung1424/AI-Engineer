from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

Kind = Literal["text", "image"]


class InputModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class TextInput(InputModel):
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(min_length=1, max_length=4000)


class RevisionInput(InputModel):
    revision: int = Field(ge=0)


class SearchInput(InputModel):
    mode: Literal["text", "description", "similar"] = "text"
    query: str = Field(default="", max_length=500)
    asset_id: Optional[str] = Field(default=None, max_length=32)
    top_k: int = Field(default=5, ge=1, le=10)
    min_score: float = Field(default=-1, ge=-1, le=1, allow_inf_nan=False)

    @field_validator("asset_id")
    @classmethod
    def valid_id(cls, value):
        if value is not None and (
            len(value) != 32 or any(c not in "0123456789abcdef" for c in value)
        ):
            raise ValueError("Mã tài nguyên không hợp lệ.")
        return value
