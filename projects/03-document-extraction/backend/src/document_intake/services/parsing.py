import json
import subprocess
import sys
import tempfile
from pathlib import Path

from document_intake.domain.errors import AppError
from document_intake.domain.schemas import Page

MAX_UPLOAD = 4 * 1024 * 1024
ALLOWED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx", ".png", ".jpg", ".jpeg"}


class ParsingService:
    def __init__(self, settings):
        self.settings = settings

    def parse(self, filename, data):
        extension = Path(filename).suffix.lower()
        if extension not in ALLOWED_EXTENSIONS:
            raise AppError("unsupported_file", "Nhận TXT, MD, PDF, DOCX, PNG hoặc JPEG.", 415)
        if not data or len(data) > MAX_UPLOAD:
            raise AppError("file_size", "Nhận file có nội dung, tối đa 4 MiB.", 413)
        if extension == ".pdf" and not data.startswith(b"%PDF-"):
            raise AppError("invalid_pdf", "Nội dung không phải PDF.", 422)
        if extension == ".docx" and not data.startswith(b"PK\x03\x04"):
            raise AppError("invalid_docx", "Nội dung không phải file DOCX hợp lệ.", 422)
        if extension in {".png", ".jpg", ".jpeg"} and not (
            data.startswith(b"\x89PNG\r\n\x1a\n") or data.startswith(b"\xff\xd8\xff")
        ):
            raise AppError("invalid_image", "Nội dung không phải PNG/JPEG.", 422)
        with tempfile.TemporaryDirectory(prefix="intake-") as directory:
            path = Path(directory) / ("input" + extension)
            path.write_bytes(data)
            try:
                result = subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "document_intake.providers.parser_worker",
                        str(path),
                        extension,
                        "1" if self.settings.ocr_enabled else "0",
                        self.settings.ocr_language,
                    ],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    timeout=self.settings.parse_timeout_seconds,
                    check=False,
                )
            except subprocess.TimeoutExpired as error:
                raise AppError(
                    "parse_timeout", "Đọc tài liệu quá thời gian cho phép.", 422
                ) from error
        try:
            response = json.loads(result.stdout)
            if "error" in response:
                error = response["error"]
                raise AppError(error["code"], error["message"], error["status"])
            return [Page.model_validate(page) for page in response["pages"]]
        except (ValueError, KeyError) as error:
            raise AppError(
                "parse_failed", "Bộ đọc tài liệu không trả kết quả hợp lệ.", 422
            ) from error
