"""Chuẩn hóa ngày/tiền bằng quy tắc xác định và kiểm tra chéo dữ liệu."""

import re
from datetime import datetime
from decimal import Decimal

from document_intake.domain.schemas import Check
from document_intake.domain.templates import DATE_KEYS, MONEY_KEYS


def normalize_money(value):
    cleaned = re.sub(r"\s*(VND|VNĐ|đ|₫)\s*$", "", value, flags=re.I).strip()
    if not re.fullmatch(r"\d{1,15}|\d{1,3}(?:\.\d{3}){1,4}|\d{1,3}(?:,\d{3}){1,4}", cleaned):
        raise ValueError("Tiền VND cần số nguyên hoặc nhóm nghìn nhất quán.")
    return str(int(cleaned.replace(".", "").replace(",", "")))


def normalize_date(value):
    for pattern in ["%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"]:
        try:
            return datetime.strptime(value, pattern).date().isoformat()
        except ValueError:
            pass
    raise ValueError("Ngày không hợp lệ.")


def validate_fields(kind, fields):
    checks = []

    def add(code, message, keys, severity="error"):
        checks.append(Check(code=code, severity=severity, message=message, field_keys=keys))

    for field in fields:
        field.normalized = None
        if len({item.quote for item in field.evidence}) > 1:
            add(
                "conflicting_sources",
                f"{field.label} có nhiều giá trị trong nguồn; cần đối chiếu.",
                [field.key],
                "warning",
            )
        if any(item.ocr_score is not None and item.ocr_score < 0.85 for item in field.evidence):
            add(
                "low_ocr_score",
                f"OCR ở nguồn của {field.label.lower()} có điểm thấp.",
                [field.key],
                "warning",
            )
        value = (field.value or "").strip()
        if not value:
            if field.required:
                add("missing_value", f"Chưa có {field.label.lower()}.", [field.key])
            continue
        try:
            if field.key in MONEY_KEYS:
                field.normalized = normalize_money(value)
            elif field.key in DATE_KEYS:
                field.normalized = normalize_date(value)
            elif field.key == "currency":
                if value.upper() not in {"VND", "VNĐ", "Đ", "₫"}:
                    raise ValueError("Bản này chỉ hỗ trợ VND.")
                field.normalized = "VND"
            else:
                field.normalized = value
        except ValueError:
            add(
                "invalid_format",
                f"{field.label}: cần kiểm tra định dạng hoặc giá trị.",
                [field.key],
            )
        if value != field.suggested_value:
            add(
                "manual_value",
                f"{field.label} là giá trị người dùng nhập/chỉnh, cần tự đối chiếu.",
                [field.key],
                "info",
            )
    values = {field.key: field.normalized for field in fields}
    if kind == "invoice" and all(
        values.get(key) is not None for key in ["subtotal", "tax_amount", "total"]
    ):
        if Decimal(values["subtotal"]) + Decimal(values["tax_amount"]) != Decimal(values["total"]):
            add(
                "total_mismatch",
                "Tiền trước thuế + tiền thuế không bằng tổng thanh toán.",
                ["subtotal", "tax_amount", "total"],
            )
        if Decimal(values["total"]) <= 0:
            add("invalid_total", "Tổng thanh toán phải lớn hơn 0.", ["total"])
    if kind == "contract":
        if (
            values.get("start_date")
            and values.get("end_date")
            and values["start_date"] > values["end_date"]
        ):
            add("date_order", "Ngày kết thúc đang trước ngày hiệu lực.", ["start_date", "end_date"])
        if values.get("contract_value") and Decimal(values["contract_value"]) <= 0:
            add("invalid_total", "Giá trị hợp đồng phải lớn hơn 0.", ["contract_value"])
    remaining = sum(not field.reviewed for field in fields)
    if remaining:
        add("unreviewed", f"Còn {remaining} trường chưa được đánh dấu đã đối chiếu.", [], "warning")
    return checks
