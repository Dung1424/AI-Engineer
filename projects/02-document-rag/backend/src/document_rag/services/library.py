"""Đọc/chuẩn hóa/chia đoạn bên ngoài transaction; repository lưu atomically."""

import re
import uuid
from pathlib import PurePosixPath

from document_rag.services.chunking import split_pages
from document_rag.services.parsing import parse_document


class LibraryService:
    def __init__(self, repository, settings):
        self.repository, self.settings = repository, settings

    def upload(self, owner_id, filename, content, replace_id=None):
        parsed = parse_document(filename, content)
        existing_id = self.repository.find_duplicate(owner_id, parsed.sha256)
        if existing_id and not replace_id:
            return {"document": self.repository.detail(owner_id, existing_id), "duplicate": True}
        document_id = uuid.uuid4().hex
        title = PurePosixPath(parsed.filename).stem[:160] or "Tài liệu"
        if parsed.format == "md":
            heading = re.search(r"^#\s+(.+)$", parsed.pages[0], flags=re.MULTILINE)
            if heading:
                title = heading.group(1).strip()[:160]
        chunks = split_pages(
            document_id,
            title,
            parsed.sha256,
            parsed.pages,
            self.settings.chunk_size,
            self.settings.chunk_overlap,
        )
        document_id, duplicate = self.repository.add(
            owner_id, document_id, parsed, title, chunks, replace_id
        )
        return {"document": self.repository.detail(owner_id, document_id), "duplicate": duplicate}
