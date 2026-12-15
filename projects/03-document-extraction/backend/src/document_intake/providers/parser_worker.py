"""Process riêng đọc PDF/DOCX/ảnh với timeout từ process cha, không nhận URL hoặc lệnh tùy ý."""

import contextlib
import io
import json
import sys
import unicodedata
import warnings
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from document_intake.config import BACKEND_ROOT
from document_intake.domain.errors import AppError

MAX_PAGES = 10
MAX_TEXT = 150000
MAX_PIXELS = 12000000
MAX_DOCX_XML_BYTES = 10 * 1024 * 1024
WORD_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def canonical(text):
    return unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n")).replace(
        "\x00", ""
    )


def page(number, text, method, lines=None, width=None, height=None):
    text = canonical(text)
    if len(text) > 50000:
        raise AppError("text_too_large", "Một trang vượt giới hạn 50.000 ký tự.", 413)
    result = {"number": number, "text": text, "method": method, "lines": lines or []}
    if width is not None and height is not None:
        result["width"] = int(width)
        result["height"] = int(height)
    return result


def parse_docx(data: bytes) -> str:
    """Đọc văn bản và bảng từ DOCX bằng thư viện chuẩn, chặn zip bomb bằng giới hạn XML."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            if "word/document.xml" not in archive.namelist():
                raise AppError("invalid_docx", "File DOCX thiếu nội dung tài liệu.", 422)
            info = archive.getinfo("word/document.xml")
            if info.file_size > MAX_DOCX_XML_BYTES:
                raise AppError("docx_too_large", "Nội dung DOCX giải nén vượt giới hạn.", 413)
            xml_bytes = archive.read("word/document.xml")
            if len(xml_bytes) > MAX_DOCX_XML_BYTES:
                raise AppError("docx_too_large", "Nội dung DOCX giải nén vượt giới hạn.", 413)
    except zipfile.BadZipFile as exc:
        raise AppError("invalid_docx", "File DOCX bị hỏng hoặc không đúng định dạng.", 422) from exc

    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise AppError("invalid_docx", "XML trong file DOCX không hợp lệ.", 422) from exc

    body = root.find(f"{WORD_NS}body")
    if body is None:
        return ""

    def paragraph_text(element):
        return "".join(node.text or "" for node in element.iter(f"{WORD_NS}t")).strip()

    blocks = []
    for child in body:
        if child.tag == f"{WORD_NS}p":
            line = paragraph_text(child)
            if line:
                blocks.append(line)
        elif child.tag == f"{WORD_NS}tbl":
            for row in child.findall(f"{WORD_NS}tr"):
                cells = []
                for cell in row.findall(f"{WORD_NS}tc"):
                    cell_text = " ".join(
                        paragraph_text(p) for p in cell.findall(f"{WORD_NS}p") if paragraph_text(p)
                    )
                    cells.append(cell_text)
                if any(cells):
                    blocks.append(" | ".join(cells))
    return "\n".join(blocks)


def parse_file(path, extension, ocr_enabled, language):
    data = path.read_bytes()
    if extension in {".txt", ".md"}:
        try:
            pages = [page(1, data.decode("utf-8-sig"), "text")]
        except UnicodeDecodeError as error:
            raise AppError("invalid_encoding", "File văn bản cần mã hóa UTF-8.", 422) from error
    elif extension == ".docx":
        pages = [page(1, parse_docx(data), "docx")]
    else:
        ocr = None

        def recognize(image, number):
            nonlocal ocr
            if not ocr_enabled:
                raise AppError(
                    "ocr_required",
                    "Tài liệu có trang ảnh cần OCR. Bật PaddleOCR theo hướng dẫn hoặc thử PDF có chữ/TXT/DOCX.",
                    422,
                )
            if not (BACKEND_ROOT / "runtime" / "ocr-ready.json").is_file():
                raise AppError(
                    "ocr_not_prepared",
                    "Cần chạy document-intake prepare-ocr trước khi đọc ảnh.",
                    503,
                )
            import numpy as np

            from document_intake.providers.paddle import create_ocr, result_lines

            if ocr is None:
                ocr = create_ocr(language)
            results = list(ocr.predict(np.array(image.convert("RGB"))[:, :, ::-1]))
            if len(results) != 1:
                raise AppError("invalid_ocr", "OCR trả kết quả không hợp lệ.", 422)
            lines = result_lines(results[0])
            # Chuẩn hóa trước khi tính offset để quote luôn khớp văn bản canonical.
            position = 0
            for line in lines:
                line["text"] = canonical(line["text"])
                line["start"], line["end"] = position, position + len(line["text"])
                position = line["end"] + 1
            return page(
                number,
                "\n".join(line["text"] for line in lines),
                "paddleocr",
                lines,
                width=image.width,
                height=image.height,
            )

        if extension == ".pdf":
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(data), strict=False)
            if reader.is_encrypted:
                raise AppError("encrypted_pdf", "Chưa nhận PDF có mật khẩu.", 422)
            if not 1 <= len(reader.pages) <= MAX_PAGES:
                raise AppError("page_limit", "Nhận tối đa 10 trang/PDF.", 413)
            pages = []
            renderer = None
            try:
                for number, pdf_page in enumerate(reader.pages, 1):
                    content = pdf_page.get_contents()
                    if content is not None and len(content.get_data()) > 8 * 1024 * 1024:
                        raise AppError("complex_pdf", "Content stream PDF vượt giới hạn.", 413)
                    text = canonical(pdf_page.extract_text() or "")
                    if text.strip():
                        pages.append(page(number, text, "pypdf"))
                        continue
                    if not ocr_enabled:
                        raise AppError(
                            "ocr_required",
                            f"Trang {number} không có chữ trích được; cần bật OCR.",
                            422,
                        )
                    import pypdfium2 as pdfium

                    if renderer is None:
                        renderer = pdfium.PdfDocument(data)
                    rendered_page = renderer[number - 1]
                    width, height = rendered_page.get_size()
                    if width <= 0 or height <= 0:
                        raise AppError("invalid_page", "Kích thước trang không hợp lệ.", 422)
                    scale = min(2, (MAX_PIXELS / (width * height)) ** 0.5)
                    bitmap = rendered_page.render(scale=scale)
                    try:
                        pages.append(recognize(bitmap.to_pil(), number))
                    finally:
                        bitmap.close()
                        rendered_page.close()
            finally:
                if renderer is not None:
                    renderer.close()
        else:
            from PIL import Image

            Image.MAX_IMAGE_PIXELS = MAX_PIXELS
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as image:
                if image.format not in {"PNG", "JPEG"} or image.width * image.height > MAX_PIXELS:
                    raise AppError(
                        "image_limit", "Chỉ nhận PNG/JPEG tối đa 12 triệu điểm ảnh.", 422
                    )
                image.load()
                pages = [recognize(image, 1)]
    if sum(len(item["text"]) for item in pages) > MAX_TEXT:
        raise AppError("text_too_large", "Tài liệu vượt giới hạn 150.000 ký tự.", 413)
    if any(not item["text"].strip() for item in pages):
        raise AppError("no_text", "Có trang chưa đọc được chữ; không bỏ qua trang đó.", 422)
    return pages


def main():
    try:
        # Thư viện OCR có thể in log; stdout chỉ dành cho JSON giao tiếp.
        with contextlib.redirect_stdout(sys.stderr):
            pages = parse_file(Path(sys.argv[1]), sys.argv[2], sys.argv[3] == "1", sys.argv[4])
        result = {"pages": pages}
    except AppError as error:
        result = {"error": {"code": error.code, "message": error.message, "status": error.status}}
    except Exception:
        result = {
            "error": {
                "code": "parse_failed",
                "message": "Không đọc được tài liệu. Kiểm tra file và cấu hình OCR.",
                "status": 422,
            }
        }
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
