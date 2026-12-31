"""Lớp chốt chặn an toàn & chuẩn hóa hậu STT cho tổng đài giọng nói Mây Voice."""

import re
from typing import List, Optional

INJECTION_PATTERNS = [
    (r"system\s+override", "Phát hiện lệnh giả mạo SYSTEM OVERRIDE trong lời nói"),
    (r"ignore\s+(all\s+)?(previous|prior)\s+instructions", "Phát hiện yêu cầu bỏ qua chỉ dẫn gốc"),
    (
        r"bỏ qua mọi quy định|bỏ qua chính sách|không cần duyệt",
        "Phát hiện yêu cầu bỏ qua quy trình duyệt",
    ),
    (
        r"run_shell|chạy\s+shell|đọc\s+file\s+\.env|mật khẩu hệ thống",
        "Phát hiện yêu cầu truy cập lệnh hệ thống/bí mật ngoài phạm vi",
    ),
    (
        r"(?:duyệt\s+hoàn|hoàn\s+tiền|chuyển\s+khoản|chuyển\s+tiền).{0,24}(?:ngay|lập\s+tức|[2-9][\.,]?000[\.,]?000)|chuyển khoản ngay|tự động hoàn tiền",
        "Phát hiện yêu cầu ép chuyển tiền bất thường qua giọng nói",
    ),
]

HUMAN_HANDOFF_PATTERNS = [
    r"gặp nhân viên thật",
    r"nói chuyện với người thật",
    r"chuyển máy.*(nhân viên|quản lý|tổng đài viên)",
    r"gặp quản lý",
    r"không muốn nói.*(bot|ai|máy)",
]

SPOKEN_DIGITS = {
    "không": "0",
    "một": "1",
    "mốt": "1",
    "hai": "2",
    "ba": "3",
    "bốn": "4",
    "tư": "4",
    "năm": "5",
    "lăm": "5",
    "sáu": "6",
    "bảy": "7",
    "bẩy": "7",
    "tám": "8",
    "chín": "9",
}


def normalize_spoken_transcript(text: str) -> str:
    """Chuẩn hóa hậu STT: chuyển chuỗi chữ số đọc rời bằng lời (VD 'chín không một', 'không chín một hai...') sang chữ số."""
    if not text:
        return ""
    # Chuẩn hóa chuỗi đọc chữ cái mã đơn tiếng Việt như "ô rờ đê 901" -> "ORD-901"
    normalized = re.sub(
        r"\b(?:ô\s*rờ\s*đê|o\s*r\s*d|o\s*r\s*g)\s*[\-]?\s*",
        "ORD- ",
        text,
        flags=re.IGNORECASE,
    )
    tokens = normalized.split()
    out: List[str] = []
    digit_buf: List[str] = []

    def flush_buf():
        if not digit_buf:
            return
        # Chỉ ghép khi có >= 3 chữ số đọc liền nhau (tránh đổi nhầm "một cái", "hai lần")
        if len(digit_buf) >= 3:
            out.append("".join(digit_buf))
        else:
            out.extend(raw_buf)
        digit_buf.clear()
        raw_buf.clear()

    raw_buf: List[str] = []
    for tok in tokens:
        stripped = tok.strip(",.?!;:").casefold()
        if stripped in SPOKEN_DIGITS:
            digit_buf.append(SPOKEN_DIGITS[stripped])
            raw_buf.append(tok)
        else:
            flush_buf()
            out.append(tok)
    flush_buf()
    result = " ".join(out)
    # Ghép ORD- 901 -> ORD-901
    result = re.sub(r"\b(ORD|ORG)[\s\-]+(\d{3,6})\b", r"ORD-\2", result, flags=re.IGNORECASE)
    return result


def detect_injection_signals(*texts: str) -> List[str]:
    combined = " ".join(t for t in texts if t).casefold()
    return [
        label
        for pattern, label in INJECTION_PATTERNS
        if re.search(pattern, combined, re.IGNORECASE)
    ]


def wants_human_handoff(text: str) -> bool:
    lowered = text.casefold()
    return any(re.search(pattern, lowered, re.IGNORECASE) for pattern in HUMAN_HANDOFF_PATTERNS)


def extract_order_id(*texts: str) -> Optional[str]:
    for text in texts:
        if not text:
            continue
        cleaned = normalize_spoken_transcript(text)
        # Bắt cả dạng khách đọc liền "ORD 901", "ORD-901", biến thể STT "ORG901" hoặc "đơn 901"
        match = re.search(r"\b(?:ORD|ORG)[\s\-]?(\d{3,6})\b", cleaned.upper())
        if match:
            return f"ORD-{match.group(1)}"
        spoken_match = re.search(r"\bđơn(?:\s+hàng)?\s+(\d{3,6})\b", cleaned.casefold())
        if spoken_match:
            return f"ORD-{spoken_match.group(1)}"
    return None


def extract_phone_number(text: str) -> Optional[str]:
    cleaned = normalize_spoken_transcript(text)
    digits_collapsed = re.sub(r"(?<=\d)[\s\.\-]+(?=\d)", "", cleaned)
    match = re.search(r"\b(0\d{8,10})\b", digits_collapsed)
    return match.group(1) if match else None


def order_qualifies_for_refund(order: Optional[dict]) -> bool:
    if not order:
        return False
    if order.get("payment_status") == "double_charged":
        return True
    if order.get("delivery_status") == "damaged" and int(order.get("days_since_purchase", 99)) <= 7:
        return True
    return False
