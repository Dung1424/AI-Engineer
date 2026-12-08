"""Schema là hợp đồng; không tự là quyền thực thi."""

from typing import Dict, List, Literal
from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class EmptyArgs(StrictModel):
    pass


class AggregateArgs(StrictModel):
    group_by: Literal["region"] = "region"


class SalesRow(StrictModel):
    order_id: str
    order_date: str
    region: Literal["north", "south", "central"]
    quantity: int = Field(gt=0, le=10000)
    unit_price: str


class ValidatedData(StrictModel):
    rows: List[SalesRow]
    row_count: int


class GroupTotal(StrictModel):
    region: str
    quantity: int
    total: str


class AggregateResult(StrictModel):
    row_count: int
    quantity: int
    currency: Literal["USD"] = "USD"
    total: str
    groups: List[GroupTotal]


class DraftReport(StrictModel):
    markdown: str
    report_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class StartRequest(StrictModel):
    dataset_id: Literal["sample-sales", "invalid-sales"] = "sample-sales"
    request_key: str = Field(pattern=r"^[A-Za-z0-9_-]{3,80}$")


class VersionRequest(StrictModel):
    expected_version: int = Field(ge=0)


class ReviewRequest(VersionRequest):
    decision: Literal["approve", "reject"]
    report_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class ToolProposal(StrictModel):
    name: str = Field(min_length=1, max_length=80)
    arguments: Dict
