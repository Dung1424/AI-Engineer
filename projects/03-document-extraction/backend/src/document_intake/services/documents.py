import hashlib
import re
from threading import BoundedSemaphore

from document_intake.domain.errors import AppError
from document_intake.domain.validation import validate_fields
from document_intake.services.extraction import extract_fields


class DocumentService:
    def __init__(self, repository, parser):
        self.repository, self.parser = repository, parser
        self.parse_slots = BoundedSemaphore(2)

    def upload(self, owner, filename, kind, data):
        name = re.sub(
            r"[\x00-\x1f\x7f]", "", (filename or "document.txt").replace("\\", "/").split("/")[-1]
        )[:180]
        if not name:
            raise AppError("invalid_name", "Tên tài liệu không hợp lệ.", 422)
        fingerprint = hashlib.sha256(data).hexdigest()
        duplicate = self.repository.find_duplicate(owner, fingerprint, kind)
        if duplicate:
            return duplicate, False
        if not self.parse_slots.acquire(blocking=False):
            raise AppError("parser_busy", "Đang đọc hai tài liệu khác. Vui lòng thử lại sau.", 429)
        try:
            pages = self.parser.parse(name, data)
        finally:
            self.parse_slots.release()
        fields = extract_fields(kind, pages)
        validate_fields(kind, fields)
        return self.repository.create(owner, fingerprint, name, kind, data, pages, fields)

    def sample(self, owner, sample_id):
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
            owner, name, kind, (BACKEND_ROOT / "data" / "samples" / name).read_bytes()
        )

    def review(self, owner, document_id, request):
        def transform(kind, fields):
            edits = {edit.key: edit for edit in request.fields}
            if len(edits) != len(request.fields) or set(edits) != {field.key for field in fields}:
                raise AppError(
                    "invalid_fields",
                    "Gửi đủ các trường theo schema, không trùng hoặc thêm trường lạ.",
                    422,
                )
            for field in fields:
                edit = edits[field.key]
                field.value = (edit.value or "").strip() or None
                field.reviewed = edit.reviewed
            validate_fields(kind, fields)
            return fields, "needs_review"

        return self.repository.update(
            owner, document_id, request.revision, "review_saved", transform
        )

    def approve(self, owner, document_id, revision):
        def transform(kind, fields):
            checks = validate_fields(kind, fields)
            if any(check.severity == "error" for check in checks) or any(
                not field.reviewed for field in fields
            ):
                raise AppError(
                    "review_incomplete",
                    "Cần sửa lỗi và đối chiếu tất cả các trường trước khi xác nhận.",
                    409,
                )
            return fields, "approved"

        return self.repository.update(owner, document_id, revision, "approved", transform)

    def export(self, owner, document_id):
        document = self.repository.get(owner, document_id)
        if document.status != "approved":
            raise AppError("not_approved", "Chỉ xuất JSON sau khi xác nhận bản đã đối chiếu.", 409)
        return {
            "schema_version": 1,
            "document_id": document.id,
            "name": document.name,
            "kind": document.kind,
            "revision": document.revision,
            "status": document.status,
            "engine": document.engine,
            "fields": [field.model_dump() for field in document.fields],
            "checks": [check.model_dump() for check in document.checks],
            "review_note": "Đã được người dùng phiên local xác nhận; không phải chứng nhận tính xác thực tài liệu.",
        }
