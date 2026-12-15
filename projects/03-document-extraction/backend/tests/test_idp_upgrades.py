"""Kiểm thử toàn diện M1–M3: Auth/RBAC, Hybrid LLM, DOCX, line items, luật VN và export."""

import io
import zipfile

import httpx
import pytest
from conftest import login_client, review_payload, sample
from fastapi.testclient import TestClient
from pydantic import SecretStr

from document_intake.cli import migration_head
from document_intake.domain.schemas import LineItem, Page
from document_intake.domain.validation import (
    normalize_date,
    normalize_money,
    normalize_tax_id,
    validate_fields,
)
from document_intake.providers.cloudflare_client import CloudflareClient
from document_intake.providers.cloudflare_extractor import (
    CloudflareExtractor,
    ExtractedFieldDraft,
    ExtractedLineItemDraft,
    ExtractionDraft,
)
from document_intake.services.extraction import extract_document, extract_fields
from document_intake.services.parsing import ParsingService


def make_docx_bytes(paragraphs, table_rows=None):
    ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
    parts = [f'<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="{ns}"><w:body>']
    for text in paragraphs:
        parts.append(f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>")
    if table_rows:
        parts.append("<w:tbl>")
        for row in table_rows:
            parts.append("<w:tr>")
            for cell in row:
                parts.append(f"<w:tc><w:p><w:r><w:t>{cell}</w:t></w:r></w:p></w:tc>")
            parts.append("</w:tr>")
        parts.append("</w:tbl>")
    parts.append("</w:body></w:document>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("word/document.xml", "".join(parts).encode("utf-8"))
    return buf.getvalue()


def test_unauthenticated_and_csrf_blocked(app):
    with TestClient(app, base_url="http://localhost") as anon:
        assert anon.get("/api/v1/workspace").status_code == 401
        assert (
            anon.post(
                "/api/v1/samples/invoice",
                json={},
                headers={"Origin": "http://localhost:5177"},
            ).status_code
            == 403
        )


def test_rbac_clerk_cannot_approve_or_reject_but_reviewer_can(client, app):
    # Admin tạo tài khoản clerk trong cùng kho.
    created = client.post(
        "/api/v1/admin/users",
        json={
            "email": "clerk@example.test",
            "name": "Nhân viên nhập liệu",
            "password": "Password123!",
            "role": "clerk",
        },
    )
    assert created.status_code == 201, created.text
    assert len(client.get("/api/v1/admin/users").json()["items"]) == 2

    with TestClient(app, base_url="http://localhost") as clerk:
        login_client(clerk, "clerk@example.test")
        # Clerk không được tạo thêm thành viên.
        assert (
            clerk.post(
                "/api/v1/admin/users",
                json={
                    "email": "x@example.test",
                    "name": "X",
                    "password": "Password123!",
                    "role": "clerk",
                },
            ).status_code
            == 403
        )
        doc = sample(clerk, "invoice")
        path = f"/api/v1/documents/{doc['id']}"
        saved = clerk.put(path + "/review", json=review_payload(doc))
        assert saved.status_code == 200
        # Clerk bị chặn duyệt và từ chối.
        assert clerk.post(path + "/approve", json={"revision": 2}).status_code == 403
        assert (
            clerk.post(path + "/reject", json={"revision": 2, "reason": "Thiếu chữ ký"}).status_code
            == 403
        )

        # Admin/reviewer trong cùng kho có thể từ chối kèm lý do, sau đó duyệt khi đã sửa.
        rejected = client.post(
            path + "/reject", json={"revision": 2, "reason": "Cần kiểm lại mã số thuế"}
        )
        assert rejected.status_code == 200
        assert rejected.json()["status"] == "rejected"
        assert rejected.json()["rejection_reason"] == "Cần kiểm lại mã số thuế"
        assert rejected.json()["events"][0]["actor_email"] == "reviewer@example.test"

        # Clerk sửa lại → quay về needs_review → Admin phê duyệt.
        resaved = clerk.put(path + "/review", json=review_payload(rejected.json())).json()
        assert resaved["status"] == "needs_review"
        approved = client.post(path + "/approve", json={"revision": resaved["revision"]}).json()
        assert approved["status"] == "approved"
        assert approved["approved_by"] == "reviewer@example.test"
        # Clerk không được xóa tài liệu đã phê duyệt.
        assert clerk.delete(f"{path}?revision={approved['revision']}").status_code == 403


def test_docx_parser_extracts_paragraphs_and_tables(settings):
    docx_bytes = make_docx_bytes(
        [
            "HỢP ĐỒNG DỊCH VỤ",
            "Số hợp đồng: HD-2026-88",
            "Ngày ký: Ngày 15 tháng 03 năm 2026",
            "Bên A: Công ty Mây",
            "Bên B: Công ty Gió",
            "Đơn vị tiền tệ: VND",
            "Giá trị hợp đồng: 120.000.000",
            "Ngày hiệu lực: 15.03.2026",
            "Ngày kết thúc: 15.03.2027",
        ],
        table_rows=[["Điều khoản", "Chi tiết"], ["Chấm dứt", "Báo trước 30 ngày"]],
    )
    pages = ParsingService(settings).parse("hop-dong.docx", docx_bytes)
    assert len(pages) == 1 and pages[0].method == "docx"
    assert "HD-2026-88" in pages[0].text and "Báo trước 30 ngày" in pages[0].text
    kind, classified, conf, fields, _, _, _ = extract_document("auto", pages, mode="rules")
    assert kind == "contract" and classified == "contract" and conf == "high"
    validate_fields(kind, fields)
    values = {f.key: f.normalized for f in fields}
    assert values["contract_number"] == "HD-2026-88"
    assert values["signed_date"] == "2026-03-15"
    assert values["start_date"] == "2026-03-15"
    assert values["end_date"] == "2027-03-15"


def test_vn_validation_dates_tax_id_multicurrency_and_line_items():
    assert normalize_date("Ngày 15 tháng 03 năm 2026") == "2026-03-15"
    assert normalize_date("15.03.2026") == "2026-03-15"
    assert normalize_tax_id("0101234567-001") == "0101234567-001"
    with pytest.raises(ValueError):
        normalize_tax_id("12345")
    assert normalize_money("1,250.50 USD", "USD") == "1250.50"
    assert normalize_money("$99.5", "USD") == "99.50"

    text = (
        "Số hóa đơn: INV-USD-01\n"
        "Ngày lập: 10/03/2026\n"
        "Bên bán: Cloud Corp\n"
        "Bên mua: May Studio\n"
        "Mã số thuế bên bán: 010123456\n"
        "Đơn vị tiền tệ: USD\n"
        "Tiền trước thuế: 100.00\n"
        "Tiền thuế: 10.00\n"
        "Tổng thanh toán: 110.00\n"
        "| STT | Tên hàng | SL | Đơn giá | Thành tiền |\n"
        "| --- | --- | --- | --- | --- |\n"
        "| 1 | Gói phần mềm | 2 | 40.00 | 80.00 |\n"
        "| 2 | Hỗ trợ kỹ thuật | 1 | 15.00 | 20.00 |\n"
    )
    page = Page(number=1, text=text, method="text")
    fields = extract_fields("invoice", [page])
    items = [
        LineItem(description="Gói phần mềm", quantity="2", unit_price="40.00", amount="80.00"),
        LineItem(description="Hỗ trợ kỹ thuật", quantity="1", unit_price="15.00", amount="20.00"),
    ]
    checks = validate_fields("invoice", fields, items)
    codes = {check.code for check in checks}
    assert "invalid_tax_id" in codes
    assert "line_item_mismatch" in codes


def test_hybrid_llm_extraction_grounds_by_line_id_rejects_ungrounded_and_flags_conflict():
    page = Page(
        number=1,
        text=(
            "HÓA ĐƠN GIÁ TRỊ GIA TĂNG\n"
            "Số hóa đơn: HD-999\n"
            "Ngày 20 tháng 03 năm 2026 tại TP. HCM\n"
            "Công ty TNHH Bình Minh cung cấp dịch vụ cho Công ty An Khang.\n"
            "Tổng thanh toán: 5.500.000\n"
        ),
        method="text",
    )

    class StubExtractor:
        def is_ready(self):
            return True

        def extract(self, requested_kind, numbered_lines, observation=None):
            return ExtractionDraft(
                document_kind="invoice",
                confidence="high",
                fields=[
                    ExtractedFieldDraft(
                        key="invoice_number", value="HD-999", evidence_line_ids=["L2"]
                    ),
                    ExtractedFieldDraft(
                        key="issue_date",
                        value="Ngày 20 tháng 03 năm 2026",
                        evidence_line_ids=["L3"],
                    ),
                    ExtractedFieldDraft(
                        key="supplier", value="Công ty TNHH Bình Minh", evidence_line_ids=["L4"]
                    ),
                    # Không có evidence_line_ids hợp lệ -> phải bị loại, không tự điền.
                    ExtractedFieldDraft(
                        key="buyer", value="Công ty Bịa", evidence_line_ids=["L999"]
                    ),
                    # Xung đột với regex (5.500.000 vs 6.000.000) -> để trống để người duyệt chọn.
                    ExtractedFieldDraft(key="total", value="6.000.000", evidence_line_ids=["L5"]),
                ],
                line_items=[
                    ExtractedLineItemDraft(
                        description="Dịch vụ tư vấn",
                        quantity="1",
                        unit_price="5.000.000",
                        amount="5.000.000",
                        evidence_line_ids=["L4"],
                    )
                ],
            )

    kind, classified, conf, fields, items, engine, meta = extract_document(
        "auto", [page], llm_extractor=StubExtractor(), mode="hybrid"
    )
    assert kind == "invoice" and classified == "invoice" and engine == "hybrid-llm-v1"
    by_key = {f.key: f for f in fields}
    assert by_key["invoice_number"].source == "hybrid_agreed"
    assert (
        by_key["supplier"].source == "llm" and by_key["supplier"].value == "Công ty TNHH Bình Minh"
    )
    assert by_key["buyer"].value is None and meta["ungrounded_llm_fields"] == 1
    assert by_key["total"].value is None and len(by_key["total"].evidence) == 2
    assert len(items) == 1 and items[0].description == "Dịch vụ tư vấn"


def test_cloudflare_extractor_quota_4006_falls_back_to_rules(settings):
    settings = settings.model_copy(
        update={"cloudflare_account_id": "acc", "cloudflare_api_token": SecretStr("tok")}
    )

    def handler(request):
        return httpx.Response(
            429,
            json={
                "errors": [
                    {
                        "code": 4006,
                        "message": "you have used up your daily free allocation of 10,000 neurons",
                    }
                ]
            },
        )

    cf = CloudflareClient(settings, httpx.MockTransport(handler))
    try:
        extractor = CloudflareExtractor(cf)
        page = Page(number=1, text="Số hóa đơn: INV-1\nTổng thanh toán: 100.000\n", method="text")
        _, _, _, fields, _, engine, meta = extract_document(
            "invoice", [page], llm_extractor=extractor, mode="hybrid"
        )
        assert engine == "rules-v2"
        assert meta["llm_status"] == "fallback_rules"
        assert meta["llm_error_code"] == "provider_quota_exhausted"
        assert next(f for f in fields if f.key == "invoice_number").value == "INV-1"
    finally:
        cf.close()


def test_business_duplicate_invoice_detection_and_csv_batch_export(client):
    first_text = (
        "Số hóa đơn: MAY-DUP-01\n"
        "Ngày lập: 10/03/2026\n"
        "Bên bán: Mây Co\n"
        "Bên mua: Khách A\n"
        "Mã số thuế bên bán: 0101234567\n"
        "Đơn vị tiền tệ: VND\n"
        "Tiền trước thuế: 1.000.000\n"
        "Tiền thuế: 100.000\n"
        "Tổng thanh toán: 1.100.000\n"
        "| Tên hàng | SL | Đơn giá | Thành tiền |\n"
        "| --- | --- | --- | --- |\n"
        "| Dịch vụ A | 2 | 500.000 | 1.000.000 |\n"
    )
    second_text = first_text + "\nGhi chú: bản chụp lần 2\n"
    first = client.post(
        "/api/v1/documents/upload",
        files={"file": ("inv1.txt", first_text.encode("utf-8"))},
        data={"kind": "auto"},
    ).json()
    second = client.post(
        "/api/v1/documents/upload",
        files={"file": ("inv2.txt", second_text.encode("utf-8"))},
        data={"kind": "auto"},
    ).json()
    assert first["id"] != second["id"]
    assert first["kind"] == "invoice" and len(first["line_items"]) == 1
    assert "duplicate_invoice" in {check["code"] for check in second["checks"]}

    # Duyệt tài liệu đầu và xuất cả CSV đơn lẻ lẫn CSV hàng loạt.
    saved = client.put(f"/api/v1/documents/{first['id']}/review", json=review_payload(first)).json()
    approved = client.post(
        f"/api/v1/documents/{first['id']}/approve", json={"revision": saved["revision"]}
    ).json()
    assert approved["status"] == "approved"
    single_csv = client.get(f"/api/v1/documents/{first['id']}/export?format=csv")
    assert single_csv.status_code == 200 and "Dịch vụ A" in single_csv.text
    batch_csv = client.get("/api/v1/documents/export/batch?format=csv")
    assert batch_csv.status_code == 200 and "MAY-DUP-01" in batch_csv.text
    batch_json = client.get("/api/v1/documents/export/batch?format=json")
    assert batch_json.status_code == 200 and batch_json.json()["count"] == 1
    assert migration_head() == "0002"
