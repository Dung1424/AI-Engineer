"""Tài liệu/chunks thuộc workspace; mỗi thay đổi làm tăng corpus revision."""

import json
from datetime import datetime, timezone

from sqlalchemy import delete, func, select

from document_rag.database import write_transaction
from document_rag.domain.errors import ConflictError, InputError, NotFoundError
from document_rag.repositories.models import Chunk, Document, IndexSnapshot, Question, Workspace
from document_rag.services.chunking import section_path


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def document_data(document, chunk_count):
    return {
        **{
            field: getattr(document, field)
            for field in [
                "id",
                "title",
                "filename",
                "format",
                "sha256",
                "character_count",
                "created_at",
                "family_id",
                "version",
                "is_active",
            ]
        },
        "page_count": len(json.loads(document.pages_json)),
        "chunk_count": chunk_count,
    }


def chunk_data(chunk, document):
    return {
        field: getattr(chunk, field)
        for field in ["id", "document_id", "ordinal", "page", "start", "end", "text"]
    } | {
        "title": document.title,
        "document_sha256": document.sha256,
        "section_path": section_path(
            json.loads(document.pages_json)[chunk.page - 1], chunk.start, chunk.end
        ),
    }


class LibraryRepository:
    def __init__(self, session_factory, settings):
        self.session_factory, self.settings = session_factory, settings

    def ensure_workspace(self, owner_id):
        with write_transaction(self.session_factory) as session:
            if session.get(Workspace, owner_id) is None:
                session.add(Workspace(id=owner_id, corpus_revision=0))

    def status(self, owner_id):
        with self.session_factory() as session:
            workspace = session.get(Workspace, owner_id)
            index = (
                session.get(IndexSnapshot, workspace.active_index_id)
                if workspace.active_index_id
                else None
            )
            documents = session.scalar(
                select(func.count())
                .select_from(Document)
                .where(Document.owner_id == owner_id, Document.is_active == 1)
            )
            chunks = session.scalar(
                select(func.count())
                .select_from(Chunk)
                .join(Document)
                .where(Document.owner_id == owner_id, Document.is_active == 1)
            )
            return {
                "corpus_revision": workspace.corpus_revision,
                "document_count": documents,
                "chunk_count": chunks,
                "index": {
                    "id": index.id,
                    "backend": index.backend,
                    "corpus_revision": index.corpus_revision,
                    "chunk_count": index.row_count,
                    "dimension": index.dimension,
                    "created_at": index.created_at,
                    "state": "ready"
                    if index.corpus_revision == workspace.corpus_revision
                    else "stale",
                }
                if index
                else None,
            }

    def list(self, owner_id):
        with self.session_factory() as session:
            rows = session.execute(
                select(Document, func.count(Chunk.id))
                .outerjoin(Chunk)
                .where(Document.owner_id == owner_id, Document.is_active == 1)
                .group_by(Document.id)
                .order_by(Document.created_at.desc(), Document.id)
            )
            return [document_data(document, count) for document, count in rows]

    def detail(self, owner_id, document_id):
        with self.session_factory() as session:
            document = session.scalar(
                select(Document).where(Document.id == document_id, Document.owner_id == owner_id)
            )
            if document is None:
                raise NotFoundError()
            chunks = session.scalars(
                select(Chunk).where(Chunk.document_id == document_id).order_by(Chunk.ordinal)
            ).all()
            return {
                **document_data(document, len(chunks)),
                "pages": json.loads(document.pages_json),
                "chunks": [chunk_data(chunk, document) for chunk in chunks],
            }

    def find_duplicate(self, owner_id, sha256):
        with self.session_factory() as session:
            document = session.scalar(
                select(Document).where(
                    Document.owner_id == owner_id,
                    Document.sha256 == sha256,
                    Document.is_active == 1,
                )
            )
            return document.id if document else None

    def add(self, owner_id, document_id, parsed, title, chunks, replace_id=None):
        with write_transaction(self.session_factory) as session:
            duplicate = session.scalar(
                select(Document).where(
                    Document.owner_id == owner_id, Document.sha256 == parsed.sha256
                )
            )
            previous = None
            if replace_id:
                previous = session.scalar(
                    select(Document).where(Document.id == replace_id, Document.owner_id == owner_id)
                )
                if previous is None:
                    raise NotFoundError()
                if not previous.is_active:
                    raise ConflictError(
                        "version_changed",
                        "Tài liệu đã có phiên bản mới. Tải lại danh sách trước khi cập nhật.",
                    )
            if duplicate:
                if not duplicate.is_active:
                    raise ConflictError(
                        "archived_duplicate",
                        "Nội dung này thuộc phiên bản đã lưu. Hãy tải nội dung mới hoặc mở phiên bản cũ từ lịch sử.",
                    )
                if previous and duplicate.id != previous.id:
                    raise ConflictError(
                        "document_duplicate", "Nội dung đã thuộc một tài liệu khác trong kho."
                    )
                return duplicate.id, True
            total, characters = session.execute(
                select(func.count(), func.coalesce(func.sum(Document.character_count), 0)).where(
                    Document.owner_id == owner_id
                )
            ).one()
            chunk_total = session.scalar(
                select(func.count())
                .select_from(Chunk)
                .join(Document)
                .where(Document.owner_id == owner_id)
            )
            if total >= self.settings.max_documents:
                raise InputError("document_limit", "Kho tài liệu đã đủ số file cho bản local này.")
            if (
                chunk_total + len(chunks) > self.settings.max_chunks
                or characters + sum(map(len, parsed.pages)) > self.settings.max_workspace_chars
            ):
                raise InputError(
                    "workspace_limit",
                    "Kho vượt giới hạn số chunk hoặc ký tự. Xóa bớt tài liệu trước khi thêm.",
                )
            if previous:
                previous.is_active = 0
                session.flush()
            document = Document(
                id=document_id,
                family_id=previous.family_id if previous else document_id,
                version=previous.version + 1 if previous else 1,
                is_active=1,
                owner_id=owner_id,
                title=title,
                filename=parsed.filename,
                format=parsed.format,
                sha256=parsed.sha256,
                pages_json=json.dumps(parsed.pages, ensure_ascii=False),
                character_count=sum(map(len, parsed.pages)),
                created_at=timestamp(),
            )
            session.add(document)
            session.flush()
            for chunk in chunks:
                session.add(
                    Chunk(
                        **{
                            key: chunk[key]
                            for key in [
                                "id",
                                "document_id",
                                "ordinal",
                                "page",
                                "start",
                                "end",
                                "text",
                            ]
                        }
                    )
                )
            session.get(Workspace, owner_id).corpus_revision += 1
            return document_id, False

    def delete(self, owner_id, document_id):
        with write_transaction(self.session_factory) as session:
            document = session.scalar(
                select(Document).where(Document.id == document_id, Document.owner_id == owner_id)
            )
            if document is None:
                raise NotFoundError()
            family_ids = set(
                session.scalars(
                    select(Document.id).where(
                        Document.owner_id == owner_id, Document.family_id == document.family_id
                    )
                )
            )
            # Xóa cả các lượt hỏi đã truy xuất bất kỳ phiên bản nào của file.
            questions = session.scalars(select(Question).where(Question.owner_id == owner_id))
            for question in questions:
                if family_ids.intersection(json.loads(question.used_documents_json)):
                    session.delete(question)
            session.execute(delete(Document).where(Document.id.in_(family_ids)))
            session.get(Workspace, owner_id).corpus_revision += 1

    def corpus(self, owner_id):
        with self.session_factory() as session:
            workspace = session.get(Workspace, owner_id)
            rows = session.execute(
                select(Chunk, Document)
                .join(Document)
                .where(Document.owner_id == owner_id, Document.is_active == 1)
                .order_by(Document.id, Chunk.ordinal)
            )
            return (
                workspace.corpus_revision,
                workspace.active_index_id,
                [chunk_data(chunk, document) for chunk, document in rows],
            )
