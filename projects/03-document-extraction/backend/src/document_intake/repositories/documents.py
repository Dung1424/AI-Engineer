"""Tất cả truy vấn có owner/workspace; revision và trùng nghiệp vụ được kiểm trong DB."""

import io
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import func, select

from document_intake.database import write_transaction
from document_intake.domain.errors import AppError
from document_intake.domain.schemas import (
    DocumentDetail,
    DocumentField,
    DocumentSummary,
    LineItem,
)
from document_intake.domain.validation import validate_fields
from document_intake.repositories.models import Document, ReviewEvent


def now():
    return datetime.now(timezone.utc).isoformat()


def fields_of(document):
    return [DocumentField.model_validate(field) for field in json.loads(document.fields_json)]


def line_items_of(document):
    raw = json.loads(document.line_items_json or "[]")
    return [LineItem.model_validate(item) for item in raw]


def _invoice_identity(fields):
    by_key = {
        field.key: (field.normalized or field.value or "").strip().lower() for field in fields
    }
    inv_no = by_key.get("invoice_number", "")
    if not inv_no:
        return None
    tax_id = by_key.get("tax_id", "")
    supplier = by_key.get("supplier", "")
    return (inv_no, tax_id or supplier)


class DocumentRepository:
    def __init__(self, session_factory, max_documents):
        self.session_factory, self.max_documents = session_factory, max_documents

    def row(self, session, owner, document_id):
        document = session.scalar(
            select(Document).where(Document.owner_id == owner, Document.id == document_id)
        )
        if document is None:
            raise AppError("not_found", "Không tìm thấy tài liệu trong kho này.", 404)
        return document

    def duplicate(self, session, owner, fingerprint, kind):
        return session.scalar(
            select(Document).where(
                Document.owner_id == owner,
                Document.fingerprint == fingerprint,
                Document.kind == kind,
            )
        )

    def find_duplicate(self, owner, fingerprint, kind):
        with self.session_factory() as session:
            row = self.duplicate(session, owner, fingerprint, kind)
            return self.detail(session, row) if row else None

    def find_business_duplicates(self, session, owner, document_id, kind, fields):
        """Phát hiện hóa đơn trùng theo (số hóa đơn, MST/bên bán) dù khác bytes file ảnh."""
        if kind != "invoice":
            return []
        identity = _invoice_identity(fields)
        if identity is None:
            return []
        others = session.scalars(
            select(Document).where(
                Document.owner_id == owner,
                Document.kind == "invoice",
                Document.id != document_id,
            )
        ).all()
        matches = []
        for other in others:
            other_fields = fields_of(other)
            if _invoice_identity(other_fields) == identity:
                matches.append({"id": other.id, "name": other.name})
        return matches

    def summary(self, row, session=None):
        fields = fields_of(row)
        items = line_items_of(row)
        dups = (
            self.find_business_duplicates(session, row.owner_id, row.id, row.kind, fields)
            if session is not None
            else []
        )
        checks = validate_fields(row.kind, fields, items, dups)
        return DocumentSummary(
            id=row.id,
            name=row.name,
            kind=row.kind,
            status=row.status,
            revision=row.revision,
            engine=row.engine,
            created_at=row.created_at,
            updated_at=row.updated_at,
            field_count=len(fields),
            reviewed_count=sum(field.reviewed for field in fields),
            error_count=sum(check.severity == "error" for check in checks),
            line_item_count=len(items),
            classified_kind=row.classified_kind,
            classification_confidence=row.classification_confidence,
            approved_by=row.approved_by,
            approved_at=row.approved_at,
            rejection_reason=row.rejection_reason,
        )

    def detail(self, session, row):
        fields = fields_of(row)
        items = line_items_of(row)
        dups = self.find_business_duplicates(session, row.owner_id, row.id, row.kind, fields)
        checks = validate_fields(row.kind, fields, items, dups)
        events = session.scalars(
            select(ReviewEvent)
            .where(ReviewEvent.document_id == row.id)
            .order_by(ReviewEvent.revision.desc())
        ).all()
        return DocumentDetail(
            **self.summary(row, session=session).model_dump(),
            pages=json.loads(row.pages_json),
            fields=fields,
            line_items=items,
            checks=checks,
            extraction_meta=json.loads(row.extraction_meta_json or "{}"),
            events=[
                {
                    "revision": event.revision,
                    "action": event.action,
                    "created_at": event.created_at,
                    "actor_email": event.actor_email,
                    "actor_role": event.actor_role,
                    "note": event.note,
                    "changes": json.loads(event.changes_json),
                }
                for event in events
            ],
        )

    def list(self, owner):
        with self.session_factory() as session:
            rows = session.scalars(
                select(Document)
                .where(Document.owner_id == owner)
                .order_by(Document.created_at.desc())
            ).all()
            return [self.summary(row, session=session) for row in rows]

    def list_approved(self, owner):
        with self.session_factory() as session:
            rows = session.scalars(
                select(Document)
                .where(Document.owner_id == owner, Document.status == "approved")
                .order_by(Document.updated_at.desc())
            ).all()
            return [self.detail(session, row) for row in rows]

    def get(self, owner, document_id):
        with self.session_factory() as session:
            return self.detail(session, self.row(session, owner, document_id))

    def original(self, owner, document_id):
        with self.session_factory() as session:
            row = self.row(session, owner, document_id)
            return row.name, row.original

    def preview_image(self, owner, document_id, page_number: int):
        """Trả về PNG/JPEG để UI vẽ khung bounding box lên ảnh hoặc trang PDF."""
        with self.session_factory() as session:
            row = self.row(session, owner, document_id)
            ext = Path(row.name).suffix.lower()
            if ext == ".png" and page_number == 1:
                return "image/png", row.original
            if ext in {".jpg", ".jpeg"} and page_number == 1:
                return "image/jpeg", row.original
            if ext == ".pdf":
                try:
                    import pypdfium2 as pdfium
                except ImportError as exc:
                    raise AppError(
                        "preview_unavailable",
                        "Cần cài pypdfium2 để xem ảnh trang PDF.",
                        404,
                    ) from exc
                pdf = pdfium.PdfDocument(row.original)
                try:
                    if not 1 <= page_number <= len(pdf):
                        raise AppError("not_found", "Không có trang này.", 404)
                    rendered = pdf[page_number - 1].render(scale=1.5)
                    try:
                        buf = io.BytesIO()
                        rendered.to_pil().save(buf, format="PNG")
                        return "image/png", buf.getvalue()
                    finally:
                        rendered.close()
                finally:
                    pdf.close()
            raise AppError(
                "preview_unavailable",
                "Tài liệu văn bản không có ảnh gốc; dùng chế độ xem văn bản nguồn.",
                404,
            )

    def create(
        self,
        owner,
        fingerprint,
        name,
        kind,
        data,
        pages,
        fields,
        line_items=None,
        engine_tag="rules-v2",
        classified_kind=None,
        classification_confidence=None,
        extraction_meta=None,
        actor=None,
    ):
        line_items = line_items or []
        with write_transaction(self.session_factory) as session:
            existing = self.duplicate(session, owner, fingerprint, kind)
            if existing:
                return self.detail(session, existing), False
            count = session.scalar(
                select(func.count()).select_from(Document).where(Document.owner_id == owner)
            )
            if count >= self.max_documents:
                raise AppError("library_full", "Kho đã đủ tài liệu. Xóa bớt trước khi thêm.", 409)
            created = now()
            row = Document(
                id=uuid.uuid4().hex,
                owner_id=owner,
                fingerprint=fingerprint,
                name=name,
                kind=kind,
                status="needs_review",
                revision=1,
                created_at=created,
                updated_at=created,
                engine=" + ".join(sorted({page.method for page in pages})) + f" / {engine_tag}",
                original=data,
                pages_json=json.dumps([page.model_dump() for page in pages], ensure_ascii=False),
                fields_json=json.dumps(
                    [field.model_dump() for field in fields], ensure_ascii=False
                ),
                line_items_json=json.dumps(
                    [item.model_dump() for item in line_items], ensure_ascii=False
                ),
                classified_kind=classified_kind,
                classification_confidence=classification_confidence,
                extraction_meta_json=json.dumps(extraction_meta or {}, ensure_ascii=False),
            )
            session.add(row)
            session.flush()
            session.add(
                ReviewEvent(
                    document_id=row.id,
                    revision=1,
                    action="extracted",
                    changes_json="[]",
                    actor_email=actor["email"] if actor else None,
                    actor_role=actor["role"] if actor else None,
                    created_at=created,
                )
            )
            session.flush()
            return self.detail(session, row), True

    def update(self, owner, document_id, revision, action, transform, actor=None, note=None):
        with write_transaction(self.session_factory) as session:
            row = self.row(session, owner, document_id)
            if row.revision != revision:
                raise AppError(
                    "revision_conflict",
                    "Tài liệu đã thay đổi ở cửa sổ khác. Tải lại bản mới trước khi lưu.",
                    409,
                )
            if row.revision >= 100:
                raise AppError(
                    "revision_limit", "Đã đạt giới hạn 100 phiên bản cho tài liệu local.", 409
                )
            before = fields_of(row)
            before_items = line_items_of(row)
            dups = self.find_business_duplicates(session, owner, row.id, row.kind, before)
            outcome = transform(row.kind, fields_of(row), line_items_of(row), dups)
            if len(outcome) == 2:
                fields, status = outcome
                items = before_items
            else:
                fields, items, status = outcome
            changes = [
                {
                    "key": old.key,
                    "before": old.value,
                    "after": new.value,
                    "reviewed_before": old.reviewed,
                    "reviewed_after": new.reviewed,
                }
                for old, new in zip(before, fields)
                if (old.value, old.reviewed) != (new.value, new.reviewed)
            ]
            if [item.model_dump() for item in before_items] != [
                item.model_dump() for item in items
            ]:
                changes.append(
                    {
                        "key": "line_items",
                        "before": f"{len(before_items)} dòng",
                        "after": f"{len(items)} dòng",
                        "reviewed_before": False,
                        "reviewed_after": False,
                    }
                )
            updated_at = now()
            row.fields_json = json.dumps(
                [field.model_dump() for field in fields], ensure_ascii=False
            )
            row.line_items_json = json.dumps(
                [item.model_dump() for item in items], ensure_ascii=False
            )
            row.revision += 1
            row.status = status
            row.updated_at = updated_at
            if status == "approved":
                row.approved_by = actor["email"] if actor else None
                row.approved_at = updated_at
                row.rejection_reason = None
            elif status == "rejected":
                row.rejection_reason = note
                row.approved_by = None
                row.approved_at = None
            else:
                row.approved_by = None
                row.approved_at = None
                row.rejection_reason = None
            session.add(
                ReviewEvent(
                    document_id=row.id,
                    revision=row.revision,
                    action=action,
                    changes_json=json.dumps(changes, ensure_ascii=False),
                    actor_email=actor["email"] if actor else None,
                    actor_role=actor["role"] if actor else None,
                    note=note,
                    created_at=updated_at,
                )
            )
            session.flush()
            return self.detail(session, row)

    def delete(self, owner, document_id, revision, actor=None):
        with write_transaction(self.session_factory) as session:
            row = self.row(session, owner, document_id)
            if actor and actor["role"] == "clerk" and row.status == "approved":
                raise AppError(
                    "forbidden",
                    "Vai trò nhập liệu (clerk) không được xóa tài liệu đã phê duyệt.",
                    403,
                )
            if row.revision != revision:
                raise AppError(
                    "revision_conflict",
                    "Tài liệu đã thay đổi ở cửa sổ khác. Tải lại trước khi xóa.",
                    409,
                )
            session.delete(row)
