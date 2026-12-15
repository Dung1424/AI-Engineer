"""Chuẩn hóa ngày/tiền/MST bằng quy tắc xác định (Decimal) và kiểm tra chéo hóa đơn/hợp đồng."""

import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from document_intake.domain.schemas import Check
from document_intake.domain.templates import DATE_KEYS, MONEY_KEYS, SUPPORTED_CURRENCIES

VIETNAMESE_DATE_PATTERN = re.compile(
    r"^(?:ngày\s+)?(\d{1,2})\s+tháng\s+(\d{1,2})\s+năm\s+(\d{4})$", re.IGNORECASE
)
TAX_ID_PATTERN = re.compile(r"^\d{10}(?:-\d{3})?$")


def normalize_currency(value: str) -> str:
    cleaned = (value or "").strip().upper()
    if cleaned in SUPPORTED_CURRENCIES:
        return SUPPORTED_CURRENCIES[cleaned]
    raise ValueError("Hỗ trợ các đơn vị tiền tệ VND, USD hoặc EUR.")


def normalize_money(value: str, currency: str = "VND") -> str:
    """Chuẩn hóa tiền tệ bằng Decimal; VND là số nguyên, USD/EUR tối đa 2 chữ số thập phân."""
    cleaned = re.sub(r"\s*(VND|VNĐ|USD|EUR|đ|₫|\$|€)\s*$", "", value.strip(), flags=re.I)
    cleaned = re.sub(r"^(\$|€)\s*", "", cleaned).strip()
    if currency == "VND":
        if not re.fullmatch(r"\d{1,15}|\d{1,3}(?:[.\s]\d{3}){1,4}|\d{1,3}(?:,\d{3}){1,4}", cleaned):
            raise ValueError("Tiền VND cần số nguyên hoặc nhóm nghìn nhất quán.")
        return str(int(re.sub(r"[.,\s]", "", cleaned)))
    # Ngoại tệ (USD/EUR): chấp nhận số nguyên hoặc 1-2 chữ số thập phân rõ ràng.
    if re.fullmatch(r"\d{1,12}(?:\.\d{1,2})?", cleaned):
        amount = Decimal(cleaned)
    elif re.fullmatch(r"\d{1,3}(?:,\d{3})+(?:\.\d{1,2})?", cleaned):
        amount = Decimal(cleaned.replace(",", ""))
    else:
        raise ValueError("Tiền ngoại tệ cần định dạng số rõ ràng (ví dụ 1,250.50).")
    if amount < 0:
        raise ValueError("Số tiền không được âm.")
    return f"{amount.quantize(Decimal('0.01'))}"


def normalize_quantity(value: str) -> Decimal:
    cleaned = value.strip().replace(",", ".")
    if not re.fullmatch(r"\d{1,9}(?:\.\d{1,3})?", cleaned):
        raise ValueError("Số lượng không hợp lệ.")
    try:
        qty = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError("Số lượng không hợp lệ.") from exc
    if qty <= 0:
        raise ValueError("Số lượng phải lớn hơn 0.")
    return qty


def normalize_tax_id(value: str) -> str:
    cleaned = re.sub(r"\s+", "", value.strip())
    if not TAX_ID_PATTERN.fullmatch(cleaned):
        raise ValueError("Mã số thuế Việt Nam gồm 10 chữ số hoặc dạng 10-3 chữ số.")
    return cleaned


def normalize_date(value: str) -> str:
    cleaned = value.strip()
    vn = VIETNAMESE_DATE_PATTERN.match(cleaned)
    if vn:
        day, month, year = int(vn.group(1)), int(vn.group(2)), int(vn.group(3))
        return date(year, month, day).isoformat()
    for pattern in ("%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(cleaned, pattern).date().isoformat()
        except ValueError:
            pass
    raise ValueError("Ngày không hợp lệ.")


def validate_fields(kind, fields, line_items=None, duplicate_invoices=None):
    checks = []
    line_items = line_items or []
    duplicate_invoices = duplicate_invoices or []

    def add(code, message, keys, severity="error"):
        checks.append(Check(code=code, severity=severity, message=message, field_keys=keys))

    # Xác định đơn vị tiền tệ trước để chuẩn hóa tiền chính xác theo loại tiền.
    detected_currency = "VND"
    for field in fields:
        if field.key == "currency" and (field.value or "").strip():
            try:
                detected_currency = normalize_currency(field.value)
            except ValueError:
                detected_currency = "VND"
            break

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
                field.normalized = normalize_money(value, detected_currency)
            elif field.key in DATE_KEYS:
                field.normalized = normalize_date(value)
            elif field.key == "currency":
                field.normalized = normalize_currency(value)
            elif field.key == "tax_id":
                field.normalized = normalize_tax_id(value)
            else:
                field.normalized = value
        except ValueError:
            code = "invalid_tax_id" if field.key == "tax_id" else "invalid_format"
            add(
                code,
                f"{field.label}: cần kiểm tra định dạng hoặc giá trị.",
                [field.key],
            )
        if field.suggested_value is not None and value != field.suggested_value:
            add(
                "manual_value",
                f"{field.label} là giá trị người dùng nhập/chỉnh, cần tự đối chiếu.",
                [field.key],
                "info",
            )
        elif field.suggested_value is None and value:
            add(
                "manual_value",
                f"{field.label} là giá trị người dùng nhập/chỉnh, cần tự đối chiếu.",
                [field.key],
                "info",
            )

    values = {field.key: field.normalized for field in fields}
    tolerance = Decimal("0") if detected_currency == "VND" else Decimal("0.01")

    if kind == "invoice" and all(
        values.get(key) is not None for key in ["subtotal", "tax_amount", "total"]
    ):
        subtotal = Decimal(values["subtotal"])
        tax_amount = Decimal(values["tax_amount"])
        total = Decimal(values["total"])
        if abs((subtotal + tax_amount) - total) > tolerance:
            add(
                "total_mismatch",
                "Tiền trước thuế + tiền thuế không bằng tổng thanh toán.",
                ["subtotal", "tax_amount", "total"],
            )
        if total <= 0:
            add("invalid_total", "Tổng thanh toán phải lớn hơn 0.", ["total"])
        if subtotal > 0 and tax_amount >= 0:
            rate = (tax_amount * Decimal("100")) / subtotal
            if min(abs(rate - Decimal(str(std))) for std in (0, 5, 8, 10)) > Decimal("0.5"):
                add(
                    "unusual_vat_rate",
                    f"Thuế suất suy ra ({rate:.1f}%) khác mức VAT phổ biến tại Việt Nam (0%, 5%, 8%, 10%).",
                    ["subtotal", "tax_amount"],
                    "warning",
                )

    if kind == "invoice" and line_items:
        item_sum = Decimal("0")
        all_amounts_valid = True
        for index, item in enumerate(line_items, 1):
            item.normalized_amount = None
            if not (item.amount or "").strip():
                all_amounts_valid = False
                add(
                    "line_item_invalid",
                    f"Dòng hàng #{index} ({item.description}) thiếu thành tiền.",
                    ["subtotal"],
                )
                continue
            try:
                norm_amount = Decimal(normalize_money(item.amount, detected_currency))
                item.normalized_amount = str(norm_amount)
                item_sum += norm_amount
            except ValueError:
                all_amounts_valid = False
                add(
                    "line_item_invalid",
                    f"Dòng hàng #{index} ({item.description}) có thành tiền không hợp lệ.",
                    ["subtotal"],
                )
                continue
            if (item.quantity or "").strip() and (item.unit_price or "").strip():
                try:
                    qty = normalize_quantity(item.quantity)
                    unit_price = Decimal(normalize_money(item.unit_price, detected_currency))
                    line_tol = Decimal("1") if detected_currency == "VND" else Decimal("0.01")
                    if abs(qty * unit_price - norm_amount) > line_tol:
                        add(
                            "line_item_mismatch",
                            f"Dòng hàng #{index} ({item.description}): số lượng × đơn giá không khớp thành tiền.",
                            ["subtotal"],
                        )
                except ValueError:
                    add(
                        "line_item_invalid",
                        f"Dòng hàng #{index} ({item.description}) có số lượng hoặc đơn giá không hợp lệ.",
                        ["subtotal"],
                    )
        if all_amounts_valid and values.get("subtotal") is not None:
            sub_tol = Decimal("1") if detected_currency == "VND" else Decimal("0.01")
            if abs(item_sum - Decimal(values["subtotal"])) > sub_tol:
                add(
                    "line_items_subtotal_mismatch",
                    "Tổng thành tiền các dòng hàng không khớp tiền trước thuế.",
                    ["subtotal"],
                )

    if kind == "invoice" and duplicate_invoices:
        names = ", ".join(item["name"] for item in duplicate_invoices[:3])
        add(
            "duplicate_invoice",
            f"Cảnh báo trùng hóa đơn theo số hóa đơn/MST với tài liệu đã có: {names}.",
            ["invoice_number", "tax_id"],
            "warning",
        )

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
