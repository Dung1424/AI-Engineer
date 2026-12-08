"""Ba công cụ có đầu vào/đầu ra xác định; phép tính bằng Decimal từ chuỗi."""

import csv
import hashlib
import io
import re
from datetime import date
from decimal import Decimal
import time
from dataclasses import dataclass
from pydantic import ValidationError
from report_flow.config import MAX_ROWS
from report_flow.errors import PermanentToolError, ToolTimeout
from report_flow.schemas import (
    EmptyArgs,
    AggregateArgs,
    SalesRow,
    ValidatedData,
    AggregateResult,
    DraftReport,
)


@dataclass
class ToolContext:
    csv_text: str
    validated: dict = None
    aggregate: dict = None
    deadline: float = float("inf")
    clock: object = time.monotonic

    def check_deadline(self):
        if self.clock() > self.deadline:
            raise ToolTimeout("Hết deadline hợp tác của tool.")


def validate_sales(context, args):
    context.check_deadline()
    reader = csv.DictReader(io.StringIO(context.csv_text))
    expected = ["order_id", "order_date", "region", "quantity", "unit_price"]
    if reader.fieldnames != expected:
        raise PermanentToolError("Tên/thứ tự cột CSV không đúng hợp đồng.")
    rows = []
    known = set()
    for raw in reader:
        context.check_deadline()
        if len(rows) >= MAX_ROWS:
            raise PermanentToolError("Vượt giới hạn số dòng.")
        if set(raw) != set(expected) or any(value is None for value in raw.values()):
            raise PermanentToolError("CSV sai số cột.")
        if (
            not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", raw["order_id"])
            or raw["order_id"] in known
        ):
            raise PermanentToolError("order_id rỗng,sai định dạng hoặc lặp.")
        try:
            parsed_date = date.fromisoformat(raw["order_date"])
            if parsed_date.isoformat() != raw["order_date"]:
                raise ValueError("Ngày không chuẩn ISO.")
            if not re.fullmatch(r"[0-9]{1,5}", raw["quantity"]):
                raise ValueError("Quantity phải nguyên.")
            if not re.fullmatch(r"[0-9]{1,8}\.[0-9]{2}", raw["unit_price"]):
                raise ValueError("Giá cần đúng hai chữ số thập phân.")
            row = SalesRow(
                order_id=raw["order_id"],
                order_date=raw["order_date"],
                region=raw["region"],
                quantity=int(raw["quantity"]),
                unit_price=raw["unit_price"],
            )
        except (ValueError, ValidationError) as exc:
            raise PermanentToolError(
                "Dòng CSV sai ngày,miền giá trị hoặc định dạng tiền."
            ) from exc
        known.add(row.order_id)
        rows.append(row)
    if not rows:
        raise PermanentToolError("CSV không có dữ liệu.")
    return ValidatedData(rows=rows, row_count=len(rows))


def aggregate_sales(context, args):
    context.check_deadline()
    if context.validated is None:
        raise PermanentToolError("Cần validate trước aggregate.")
    validated = ValidatedData.model_validate(context.validated)
    totals = {}
    for row in validated.rows:
        context.check_deadline()
        group = totals.setdefault(row.region, {"quantity": 0, "total": Decimal("0.00")})
        group["quantity"] += row.quantity
        group["total"] += Decimal(row.unit_price) * row.quantity
    groups = [
        {
            "region": key,
            "quantity": value["quantity"],
            "total": format(value["total"], ".2f"),
        }
        for key, value in sorted(totals.items())
    ]
    total = sum((Decimal(group["total"]) for group in groups), Decimal("0.00"))
    return AggregateResult(
        row_count=validated.row_count,
        quantity=sum(group["quantity"] for group in groups),
        total=format(total, ".2f"),
        groups=groups,
    )


def render_report(context, args):
    context.check_deadline()
    if context.aggregate is None:
        raise PermanentToolError("Cần aggregate trước render.")
    result = AggregateResult.model_validate(context.aggregate)
    lines = [
        "# Báo cáo doanh số giả lập",
        "",
        f"Số đơn: {result.row_count}. Số lượng: {result.quantity}.",
        f"Tổng: {result.total} {result.currency}.",
        "",
        "| Khu vực | Số lượng | Thành tiền USD |",
        "| --- | --- | ---: |",
    ]
    lines.extend(
        f"| {group.region} | {group.quantity} | {group.total} |"
        for group in result.groups
    )
    lines.extend(
        ["", "Các số được tính bằng code từ snapshot CSV; không do LLM tự cộng."]
    )
    markdown = chr(10).join(lines) + chr(10)
    return DraftReport(
        markdown=markdown,
        report_sha256=hashlib.sha256(markdown.encode("utf-8")).hexdigest(),
    )


@dataclass
class ToolDefinition:
    name: str
    description: str
    input_model: object
    output_model: object
    handler: object
    effect: str


REGISTRY = {
    "validate_sales": ToolDefinition(
        "validate_sales",
        "Kiểm tra snapshot CSV đã được server chọn.",
        EmptyArgs,
        ValidatedData,
        validate_sales,
        "read",
    ),
    "aggregate_sales": ToolDefinition(
        "aggregate_sales",
        "Tính tổng chính xác theo khu vực từ dữ liệu đã kiểm.",
        AggregateArgs,
        AggregateResult,
        aggregate_sales,
        "read",
    ),
    "render_report": ToolDefinition(
        "render_report",
        "Tạo bản nháp từ các số đã tính,không công bố.",
        EmptyArgs,
        DraftReport,
        render_report,
        "draft",
    ),
}


def tool_schemas(allowed):
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": REGISTRY[name].description,
                "parameters": REGISTRY[name].input_model.model_json_schema(),
            },
        }
        for name in sorted(allowed)
    ]
