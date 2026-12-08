"""Adapter PaddleOCR 3.x; không tham gia baseline đọc PDF có lớp chữ."""

import os

from document_intake.config import BACKEND_ROOT
from document_intake.domain.errors import AppError


def create_ocr(language):
    os.environ["PADDLE_PDX_CACHE_HOME"] = str(BACKEND_ROOT / "runtime" / "paddlex")
    try:
        from paddleocr import PaddleOCR
    except ImportError as error:
        raise AppError(
            "ocr_unavailable", "Chưa cài PaddleOCR. Xem docs/OCR_SETUP.md.", 503
        ) from error
    try:
        return PaddleOCR(
            lang=language,
            ocr_version="PP-OCRv3",
            device="cpu",
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
        )
    except Exception as error:
        raise AppError(
            "ocr_initialization_failed",
            "Chưa khởi tạo được model OCR. Kiểm kết nối nguồn model/cấu hình và xem docs/OCR_SETUP.md.",
            503,
        ) from error


def result_lines(result):
    """Giữ nguyên thứ tự dòng của OCR và điểm nhận dạng, không gọi đó là xác suất đúng."""
    lines = []
    position = 0
    texts, scores, boxes = result["rec_texts"], result["rec_scores"], result["rec_boxes"]
    if not len(texts) == len(scores) == len(boxes):
        raise ValueError("OCR trả số dòng/điểm/tọa độ không khớp.")
    for text, score, box in zip(texts, scores, boxes):
        text = str(text).replace("\n", " ").strip()
        if not text:
            continue
        lines.append(
            {
                "text": text,
                "start": position,
                "end": position + len(text),
                "score": float(score),
                "box": [float(value) for value in box],
            }
        )
        position += len(text) + 1
    return lines
