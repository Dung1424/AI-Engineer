"""Quét mã QR cục bộ bằng OpenCV QRCodeDetector cho Tầng 1 (Local Fast Triage)."""

import re

import numpy as np

from image_review.domain.schemas import QRCodeResult


def _clean_payload(text: str) -> str:
    cleaned = re.sub(r"[\x00-\x1f\x7f]+", " ", (text or "")).strip()
    return cleaned[:300]


def detect_qr_codes(image) -> QRCodeResult:
    """Phát hiện và giải mã tối đa 5 mã QR trên ảnh RGB; không tự động mở link."""
    try:
        import cv2
    except ImportError:
        return QRCodeResult(found=False, message="Chưa cài opencv-python-headless để quét mã QR.")

    rgb = np.asarray(image.convert("RGB"))
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    detector = cv2.QRCodeDetector()
    found_payloads = []

    def _collect(value: str):
        cleaned = _clean_payload(value)
        if cleaned and cleaned not in found_payloads:
            found_payloads.append(cleaned)

    try:
        ok, decoded_info, _, _ = detector.detectAndDecodeMulti(bgr)
        if ok and decoded_info is not None:
            for item in decoded_info:
                _collect(item)
    except Exception:
        pass

    if not found_payloads:
        try:
            text, _, _ = detector.detectAndDecode(bgr)
            _collect(text)
        except Exception:
            pass

    if not found_payloads:
        # Thử lại trên ảnh xám tăng tương phản Otsu để bắt mã QR nhỏ hoặc thiếu sáng.
        try:
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            text, _, _ = detector.detectAndDecode(thresh)
            _collect(text)
        except Exception:
            pass

    if found_payloads:
        payloads = found_payloads[:5]
        return QRCodeResult(
            found=True,
            payloads=payloads,
            message=f"Phát hiện {len(payloads)} mã QR trên ảnh; cần kiểm tra rủi ro spam/lừa đảo.",
        )
    return QRCodeResult(found=False, message="Không phát hiện mã QR trên ảnh.")
