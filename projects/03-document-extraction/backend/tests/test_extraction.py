import io

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from document_intake.domain.errors import AppError
from document_intake.domain.schemas import Page
from document_intake.domain.validation import normalize_date, normalize_money, validate_fields
from document_intake.providers.paddle import result_lines
from document_intake.services.extraction import extract_fields
from document_intake.services.parsing import ParsingService


@pytest.mark.parametrize(
    "value,expected",
    [("1.250.000", "1250000"), ("1,250,000 VND", "1250000"), ("0", "0"), ("950000", "950000")],
)
def test_money_is_exact_integer_vnd(value, expected):
    assert normalize_money(value) == expected


@pytest.mark.parametrize("value", ["1.234,56", "12,34", "-1", "NaN", "1e6"])
def test_ambiguous_or_negative_money_rejected(value):
    with pytest.raises(ValueError):
        normalize_money(value)


def test_real_dates_not_just_regex():
    assert normalize_date("29/02/2024") == "2024-02-29"
    with pytest.raises(ValueError):
        normalize_date("31/02/2026")


def test_conflicting_labels_and_missing_values_not_guessed():
    fields = extract_fields(
        "invoice", [Page(number=1, text="Số hóa đơn: A\nSố hóa đơn: B\nBên bán:\n", method="text")]
    )
    number = next(field for field in fields if field.key == "invoice_number")
    assert number.value is None
    assert [e.quote for e in number.evidence] == ["A", "B"]
    assert next(field for field in fields if field.key == "supplier").value is None
    checks = validate_fields("invoice", fields)
    assert any(check.code == "missing_value" for check in checks)


def test_ocr_scores_and_offsets_preserved_without_fabricated_confidence():
    lines = result_lines(
        {"rec_texts": ["Số hóa đơn: A"], "rec_scores": [0.7], "rec_boxes": [[0, 0, 100, 20]]}
    )
    page = Page(number=1, text=lines[0]["text"], method="paddleocr", lines=lines)
    fields = extract_fields("invoice", [page])
    assert fields[0].evidence[0].ocr_score == 0.7
    assert any(check.code == "low_ocr_score" for check in validate_fields("invoice", fields))


def pdf_bytes(blank=False, count=1):
    writer = PdfWriter()
    for _ in range(count):
        page = writer.add_blank_page(width=400, height=500)
        if not blank:
            font = DictionaryObject(
                {
                    NameObject("/Type"): NameObject("/Font"),
                    NameObject("/Subtype"): NameObject("/Type1"),
                    NameObject("/BaseFont"): NameObject("/Helvetica"),
                }
            )
            page[NameObject("/Resources")] = DictionaryObject(
                {
                    NameObject("/Font"): DictionaryObject(
                        {NameObject("/F1"): writer._add_object(font)}
                    )
                }
            )
            stream = DecodedStreamObject()
            stream.set_data(b"BT /F1 12 Tf 20 450 Td (Invoice number: PDF-123) Tj ET")
            page[NameObject("/Contents")] = writer._add_object(stream)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


def test_real_pdf_parser_and_no_partial_mixed_page_success(settings):
    parser = ParsingService(settings)
    pages = parser.parse("test.pdf", pdf_bytes())
    assert "PDF-123" in pages[0].text
    assert pages[0].method == "pypdf"
    with pytest.raises(AppError, match="cần bật OCR"):
        parser.parse("scan.pdf", pdf_bytes(blank=True))
    with pytest.raises(AppError, match="10 trang"):
        parser.parse("long.pdf", pdf_bytes(count=11))


@pytest.mark.parametrize(
    "name,data,code",
    [
        ("x.exe", b"abc", "unsupported_file"),
        ("x.pdf", b"text", "invalid_pdf"),
        ("x.txt", b"\xff", "invalid_encoding"),
        ("x.txt", b"   ", "no_text"),
        ("x.jpg", b"not an image", "invalid_image"),
    ],
)
def test_file_input_failures(settings, name, data, code):
    with pytest.raises(AppError) as raised:
        ParsingService(settings).parse(name, data)
    assert raised.value.code == code


def test_real_image_needs_ocr_not_mock_success(settings):
    from PIL import Image

    output = io.BytesIO()
    Image.new("RGB", (100, 100), "white").save(output, format="PNG")
    with pytest.raises(AppError) as raised:
        ParsingService(settings).parse("scan.png", output.getvalue())
    assert raised.value.code == "ocr_required"


def test_ocr_layout_reconstructs_table_rows_and_split_label_value():
    from document_intake.services.extraction import extract_line_items_rules

    lines = result_lines(
        {
            "rec_texts": [
                "Ngày lập: 15/12/2026",
                "Đơn vị tiền tệ: VND",
                "STT",
                "Tên hàng hóa",
                "SL",
                "Đơn giá",
                "Thành tiền",
                "VAT",
                "1",
                "In catalogue",
                "500",
                "3.000",
                "1.500.000",
                "8%",
                "Tổng thanh toán:",
                "1.620.000 VND",
            ],
            "rec_scores": [0.99] * 16,
            "rec_boxes": [
                [420, 150, 640, 180],
                [900, 150, 1090, 178],
                [80, 610, 130, 640],
                [160, 610, 390, 640],
                [630, 610, 670, 640],
                [750, 610, 840, 640],
                [930, 610, 1040, 640],
                [1090, 610, 1145, 640],
                [82, 670, 100, 696],
                [160, 670, 400, 696],
                [630, 670, 680, 696],
                [750, 670, 815, 696],
                [930, 670, 1030, 696],
                [1090, 670, 1135, 696],
                [90, 900, 260, 926],
                [275, 900, 420, 926],
            ],
        }
    )
    texts = [line["text"] for line in lines]
    # Header có 2 trường key:value độc lập vẫn giữ riêng 2 dòng.
    assert "Ngày lập: 15/12/2026" in texts
    assert "Đơn vị tiền tệ: VND" in texts
    # 6 ô cùng hàng ngang được gom thành dòng bảng có dấu '|'.
    assert "STT | Tên hàng hóa | SL | Đơn giá | Thành tiền | VAT" in texts
    assert "1 | In catalogue | 500 | 3.000 | 1.500.000 | 8%" in texts
    # Nhãn kết thúc bằng ':' và giá trị kế bên được gộp thành 1 dòng.
    assert "Tổng thanh toán: 1.620.000 VND" in texts

    page = Page(number=1, text="\n".join(texts), method="paddleocr", lines=lines)
    items = extract_line_items_rules([page])
    assert len(items) == 1
    assert items[0].description == "In catalogue"
    assert items[0].quantity == "500"
    assert items[0].unit_price == "3.000"
    assert items[0].amount == "1.500.000"
    assert items[0].tax_rate == "8%"
    assert items[0].evidence[0].box == [82.0, 670.0, 1135.0, 696.0]
