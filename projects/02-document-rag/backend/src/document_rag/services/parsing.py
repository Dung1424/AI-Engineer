"""Chuyển file thành văn bản canonical; PDF chạy trong process có timeout."""

import hashlib
import json
import subprocess
import sys
import unicodedata
from pathlib import PurePosixPath

from document_rag.domain.entities import ParsedDocument
from document_rag.domain.errors import InputError

MAX_FILE_BYTES = 3 * 1024 * 1024
MAX_TEXT_CHARS = 200000


def parse_document(filename: str, content: bytes) -> ParsedDocument:
    filename = PurePosixPath(filename.replace("\\", "/")).name.strip()
    if not filename or len(filename) > 180 or "\x00" in filename:
        raise InputError("invalid_filename", "Tên file không hợp lệ hoặc quá dài.")
    extension = PurePosixPath(filename).suffix.lower().lstrip(".")
    if extension not in {"txt", "md", "pdf"}:
        raise InputError("unsupported_format", "Chỉ nhận TXT, Markdown hoặc PDF có lớp chữ.")
    if not content or len(content) > MAX_FILE_BYTES:
        raise InputError("file_size", "File cần có nội dung và không vượt 3 MB.")
    if extension == "pdf":
        try:
            process = subprocess.run(
                [sys.executable, "-m", "document_rag.services.pdf_worker"],
                input=content,
                capture_output=True,
                timeout=8,
                check=False,
            )
            if process.returncode != 0:
                raise ValueError("PDF không đọc được.")
            pages = json.loads(process.stdout)["pages"]
        except (subprocess.TimeoutExpired, ValueError, KeyError, TypeError) as exc:
            raise InputError(
                "pdf_unreadable",
                "Không đọc được PDF trong giới hạn xử lý. Dùng PDF có chữ, không mã hóa, tối đa 20 trang.",
            ) from exc
    else:
        try:
            pages = [content.decode("utf-8-sig")]
        except UnicodeDecodeError as exc:
            raise InputError("invalid_encoding", "File văn bản phải dùng UTF-8.") from exc
    pages = [
        unicodedata.normalize("NFC", page.replace("\r\n", "\n").replace("\r", "\n"))
        for page in pages
    ]
    if any("\x00" in page for page in pages):
        raise InputError("binary_text", "Nội dung không phải văn bản hợp lệ.")
    count = sum(len(page) for page in pages)
    if not any(page.strip() for page in pages):
        raise InputError(
            "empty_text", "Không tìm thấy văn bản. PDF scan cần OCR trước; repo này chưa có OCR."
        )
    if count > MAX_TEXT_CHARS:
        raise InputError("text_limit", "Văn bản trích xuất vượt 200.000 ký tự.")
    return ParsedDocument(filename, extension, hashlib.sha256(content).hexdigest(), pages)
