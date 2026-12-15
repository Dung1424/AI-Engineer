"""Điều phối upload, trích xuất hybrid, đối chiếu, duyệt/từ chối và xuất JSON/CSV."""

import csv
import hashlib
import io
import re
from threading import BoundedSemaphore

from document_intake.domain.errors import AppError
from document_intake.domain.schemas import LineItem
from document_intake.domain.validation import validate_fields
from document_intake.services.extraction import extract_document


class DocumentService:
    def __init__(self, repository, parser, extractor=None, extraction_mode="hybrid"):
        self.repository = repository
        self.parser = parser
        self.extractor = extractor
        self.extraction_mode = extraction_mode
        self.parse_slots = BoundedSemaphore(2)

    def upload(self, owner, filename, kind, data, actor=None):
        name = re.sub(
            r"[\x00-\x1f\x7f]", "", (filename or "document.txt").replace("\\", "/").split("/")[-1]
        )[:180]
        if not name:
            raise AppError("invalid_name", "Tên tài liệu không hợp lệ.", 422)
        fingerprint = hashlib.sha256(data).hexdigest()
        if kind != "auto":
            duplicate = self.repository.find_duplicate(owner, fingerprint, kind)
            if duplicate:
                return duplicate, False
        if not self.parse_slots.acquire(blocking=False):
            raise AppError("parser_busy", "Đang đọc hai tài liệu khác. Vui lòng thử lại sau.", 429)
        try:
            pages = self.parser.parse(name, data)
        finally:
            self.parse_slots.release()
        (
            resolved_kind,
            classified_kind,
            confidence,
            fields,
            line_items,
            engine_tag,
            meta,
        ) = extract_document(kind, pages, llm_extractor=self.extractor, mode=self.extraction_mode)
        if kind == "auto":
            duplicate = self.repository.find_duplicate(owner, fingerprint, resolved_kind)
            if duplicate:
                return duplicate, False
        validate_fields(resolved_kind, fields, line_items)
        return self.repository.create(
            owner,
            fingerprint,
            name,
            resolved_kind,
            data,
            pages,
            fields,
            line_items=line_items,
            engine_tag=engine_tag,
            classified_kind=classified_kind,
            classification_confidence=confidence,
            extraction_meta=meta,
            actor=actor,
        )

    def sample(self, owner, sample_id, actor=None):
        samples = {
            "invoice": ("invoice-clean.txt", "invoice"),
            "invoice-error": ("invoice-mismatch.txt", "invoice"),
            "contract": ("contract-service.txt", "contract"),
        }
        if sample_id not in samples:
            raise AppError("sample_not_found", "Không có tài liệu mẫu này.", 404)
        name, kind = samples[sample_id]
        from document_intake.config import BACKEND_ROOT

        return self.upload(
            owner,
            name,
            kind,
            (BACKEND_ROOT / "data" / "samples" / name).read_bytes(),
            actor=actor,
        )

    def review(self, owner, document_id, request, actor=None):
        def transform(kind, fields, current_items, dups):
            edits = {edit.key: edit for edit in request.fields}
            if len(edits) != len(request.fields) or set(edits) != {field.key for field in fields}:
                raise AppError(
                    "invalid_fields",
                    "Gửi đủ các trường theo schema, không trùng hoặc thêm trường lạ.",
                    422,
                )
            for field in fields:
                edit = edits[field.key]
                new_value = (edit.value or "").strip() or None
                if new_value != field.value and new_value != field.suggested_value:
                    field.source = "manual"
                field.value = new_value
                field.reviewed = edit.reviewed
            items = current_items
            if request.line_items is not None:
                items = [
                    LineItem(
                        description=item.description.strip(),
                        quantity=(item.quantity or "").strip() or None,
                        unit_price=(item.unit_price or "").strip() or None,
                        amount=(item.amount or "").strip() or None,
                        tax_rate=(item.tax_rate or "").strip() or None,
                        evidence=(current_items[idx].evidence if idx < len(current_items) else []),
                    )
                    for idx, item in enumerate(request.line_items)
                ]
            validate_fields(kind, fields, items, dups)
            return fields, items, "needs_review"

        return self.repository.update(
            owner, document_id, request.revision, "review_saved", transform, actor=actor
        )

    def approve(self, owner, document_id, revision, actor=None):
        def transform(kind, fields, current_items, dups):
            checks = validate_fields(kind, fields, current_items, dups)
            if any(check.severity == "error" for check in checks) or any(
                not field.reviewed for field in fields
            ):
                raise AppError(
                    "review_incomplete",
                    "Cần sửa lỗi và đối chiếu tất cả các trường trước khi xác nhận.",
                    409,
                )
            return fields, current_items, "approved"

        return self.repository.update(
            owner, document_id, revision, "approved", transform, actor=actor
        )

    def reject(self, owner, document_id, revision, reason, actor=None):
        cleaned = reason.strip()
        if len(cleaned) < 3:
            raise AppError("invalid_reason", "Cần ghi rõ lý do từ chối (tối thiểu 3 ký tự).", 422)

        def transform(kind, fields, current_items, dups):
            validate_fields(kind, fields, current_items, dups)
            return fields, current_items, "rejected"

        return self.repository.update(
            owner,
            document_id,
            revision,
            "rejected",
            transform,
            actor=actor,
            note=cleaned,
        )

    def export(self, owner, document_id):
        document = self.repository.get(owner, document_id)
        if document.status != "approved":
            raise AppError(
                "not_approved", "Chỉ xuất dữ liệu sau khi xác nhận bản đã đối chiếu.", 409
            )
        return self._export_payload(document)

    @staticmethod
    def _export_payload(document):
        return {
            "schema_version": 2,
            "document_id": document.id,
            "name": document.name,
            "kind": document.kind,
            "classified_kind": document.classified_kind,
            "classification_confidence": document.classification_confidence,
            "revision": document.revision,
            "status": document.status,
            "engine": document.engine,
            "approved_by": document.approved_by,
            "approved_at": document.approved_at,
            "fields": [field.model_dump() for field in document.fields],
            "line_items": [item.model_dump() for item in document.line_items],
            "checks": [check.model_dump() for check in document.checks],
            "extraction_meta": document.extraction_meta,
            "review_note": "Đã được người dùng xác nhận trong phiên làm việc; không phải chứng nhận tính pháp lý.",
        }

    def export_csv(self, owner, document_id) -> str:
        document = self.repository.get(owner, document_id)
        if document.status != "approved":
            raise AppError("not_approved", "Chỉ xuất CSV sau khi xác nhận bản đã đối chiếu.", 409)
        return self._documents_to_csv([document])

    def export_batch(self, owner, fmt: str = "csv"):
        documents = self.repository.list_approved(owner)
        if not documents:
            raise AppError(
                "no_approved_documents", "Chưa có tài liệu nào đã được phê duyệt để xuất.", 409
            )
        if fmt == "json":
            return {
                "schema_version": 2,
                "count": len(documents),
                "items": [self._export_payload(d) for d in documents],
            }
        return self._documents_to_csv(documents)

    @staticmethod
    def _documents_to_csv(documents) -> str:
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            [
                "document_id",
                "name",
                "kind",
                "revision",
                "approved_by",
                "approved_at",
                "section",
                "key_or_description",
                "value_or_amount",
                "normalized",
                "quantity",
                "unit_price",
                "tax_rate",
                "source",
            ]
        )
        for doc in documents:
            for field in doc.fields:
                writer.writerow(
                    [
                        doc.id,
                        doc.name,
                        doc.kind,
                        doc.revision,
                        doc.approved_by or "",
                        doc.approved_at or "",
                        "field",
                        field.key,
                        field.value or "",
                        field.normalized or "",
                        "",
                        "",
                        "",
                        field.source,
                    ]
                )
            for item in doc.line_items:
                writer.writerow(
                    [
                        doc.id,
                        doc.name,
                        doc.kind,
                        doc.revision,
                        doc.approved_by or "",
                        doc.approved_at or "",
                        "line_item",
                        item.description,
                        item.amount or "",
                        item.normalized_amount or "",
                        item.quantity or "",
                        item.unit_price or "",
                        item.tax_rate or "",
                        "extracted",
                    ]
                )
        # BOM UTF-8 giúp Microsoft Excel mở đúng tiếng Việt có dấu.
        return "\ufeff" + buffer.getvalue()
