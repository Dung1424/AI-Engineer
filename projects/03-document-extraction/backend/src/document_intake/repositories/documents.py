"""Tất cả truy vấn có owner; revision được kiểm bên trong transaction ghi ngắn."""

import json
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select

from document_intake.database import write_transaction
from document_intake.domain.errors import AppError
from document_intake.domain.schemas import DocumentDetail, DocumentField, DocumentSummary
from document_intake.domain.validation import validate_fields
from document_intake.repositories.models import Document, ReviewEvent


def now():
    return datetime.now(timezone.utc).isoformat()


def fields_of(document):
    return [DocumentField.model_validate(field) for field in json.loads(document.fields_json)]


class DocumentRepository:
    def __init__(self, session_factory, max_documents):
        self.session_factory, self.max_documents = session_factory, max_documents

    def row(self, session, owner, document_id):
        document = session.scalar(
            select(Document).where(Document.owner_id == owner, Document.id == document_id)
        )
        if document is None:
            raise AppError("not_found", "Không tìm thấy tài liệu trong phiên này.", 404)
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

    def summary(self, row):
        fields = fields_of(row)
        checks = validate_fields(row.kind, fields)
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
        )

    def detail(self, session, row):
        fields = fields_of(row)
        checks = validate_fields(row.kind, fields)
        events = session.scalars(
            select(ReviewEvent)
            .where(ReviewEvent.document_id == row.id)
            .order_by(ReviewEvent.revision.desc())
        ).all()
        return DocumentDetail(
            **self.summary(row).model_dump(),
            pages=json.loads(row.pages_json),
            fields=fields,
            checks=checks,
            events=[
                {
                    "revision": event.revision,
                    "action": event.action,
                    "created_at": event.created_at,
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
            return [self.summary(row) for row in rows]

    def get(self, owner, document_id):
        with self.session_factory() as session:
            return self.detail(session, self.row(session, owner, document_id))

    def original(self, owner, document_id):
        with self.session_factory() as session:
            row = self.row(session, owner, document_id)
            return row.name, row.original

    def create(self, owner, fingerprint, name, kind, data, pages, fields):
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
                engine=" + ".join(sorted({page.method for page in pages})) + " / labels-v1",
                original=data,
                pages_json=json.dumps([page.model_dump() for page in pages], ensure_ascii=False),
                fields_json=json.dumps(
                    [field.model_dump() for field in fields], ensure_ascii=False
                ),
            )
            session.add(row)
            session.flush()
            session.add(
                ReviewEvent(
                    document_id=row.id,
                    revision=1,
                    action="extracted",
                    changes_json="[]",
                    created_at=created,
                )
            )
            session.flush()
            return self.detail(session, row), True

    def update(self, owner, document_id, revision, action, transform):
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
            fields, status = transform(row.kind, fields_of(row))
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
            row.fields_json = json.dumps(
                [field.model_dump() for field in fields], ensure_ascii=False
            )
            row.revision += 1
            row.status, row.updated_at = status, now()
            session.add(
                ReviewEvent(
                    document_id=row.id,
                    revision=row.revision,
                    action=action,
                    changes_json=json.dumps(changes, ensure_ascii=False),
                    created_at=row.updated_at,
                )
            )
            session.flush()
            return self.detail(session, row)

    def delete(self, owner, document_id, revision):
        with write_transaction(self.session_factory) as session:
            row = self.row(session, owner, document_id)
            if row.revision != revision:
                raise AppError(
                    "revision_conflict", "Tài liệu đã có bản mới; tải lại trước khi xóa.", 409
                )
            session.delete(row)
