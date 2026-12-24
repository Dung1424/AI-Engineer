"""Chuẩn hóa văn nói tiếng Việt và tách vế câu tối ưu cho Streaming TTS độ trễ thấp."""

import re
from typing import List


def _format_vnd_for_speech(match: re.Match) -> str:
    raw_digits = re.sub(r"[^\d]", "", match.group(1))
    if not raw_digits:
        return match.group(0)
    amount = int(raw_digits)
    if amount >= 1_000_000 and amount % 1_000 == 0:
        millions = amount // 1_000_000
        thousands = (amount % 1_000_000) // 1_000
        if thousands == 0:
            return f"{millions} triệu đồng"
        return f"{millions} triệu {thousands} nghìn đồng"
    if amount >= 1_000 and amount % 1_000 == 0:
        return f"{amount // 1_000} nghìn đồng"
    return f"{amount} đồng"


def clean_for_speech(text: str) -> str:
    """Loại bỏ ký tự Markdown và chuyển định dạng mã đơn/tiền tệ sang cách đọc tự nhiên."""
    cleaned = text.strip()
    if not cleaned:
        return ""
    # Bỏ khối code và ký tự markdown phổ biến
    cleaned = re.sub(r"```.*?```", " ", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"`([^`]*)`", r"\1", cleaned)
    cleaned = re.sub(r"\*\*([^*]+)\*\*", r"\1", cleaned)
    cleaned = re.sub(r"\*([^*]+)\*", r"\1", cleaned)
    cleaned = re.sub(r"^\s*[-•*#>]+\s*", "", cleaned, flags=re.MULTILINE)
    # Chuyển các ký hiệu có dấu gạch chéo '/' sang văn nói tự nhiên (tránh TTS đọc thành "trên")
    cleaned = re.sub(r"\bAnh\s*/\s*[Cc]hị\b", "Anh chị", cleaned)
    cleaned = re.sub(r"\banh\s*/\s*chị\b", "anh chị", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\b24\s*/\s*7\b", "24 giờ mỗi ngày", cleaned)
    cleaned = re.sub(r"([A-Za-zÀ-ỹ]+)\s*/\s*([A-Za-zÀ-ỹ]+)", r"\1 hoặc \2", cleaned)
    # Đọc khung giờ tự nhiên (09:00 -> 9 giờ, 14:00 -> 14 giờ, 14:30 -> 14 giờ 30)
    cleaned = re.sub(r"\b0?(\d{1,2}):00\b", r"\1 giờ", cleaned)
    cleaned = re.sub(r"\b0?(\d{1,2}):(\d{2})\b", r"\1 giờ \2", cleaned)
    # Đọc số tiền Việt Nam tự nhiên (1.200.000đ -> 1 triệu 200 nghìn đồng)
    cleaned = re.sub(
        r"\b(\d{1,3}(?:[\.,]\d{3})+|\d{4,9})\s*(?:đồng|đ|vnd|VND)\b",
        _format_vnd_for_speech,
        cleaned,
    )
    # Tách nhẹ mã đơn ORD-901 thành ORD 901 để giọng TTS đọc rõ từng nhóm
    cleaned = re.sub(r"\bORD-(\d{3,6})\b", r"O R D \1", cleaned)
    cleaned = re.sub(r"\b(REF|APT)-(\d{3,6})\b", r"\1 \2", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def split_into_clauses(text: str, max_len: int = 120) -> List[str]:
    """Tách văn bản nói thành từng vế câu ngắn để phát âm thanh câu đầu ngay lập tức (TTFA thấp)."""
    spoken = clean_for_speech(text)
    if not spoken:
        return []
    # Tách theo câu hoàn chỉnh trước (. ! ? ;)
    raw_sentences = [part.strip() for part in re.split(r"(?<=[.!?;])\s+", spoken) if part.strip()]
    clauses: List[str] = []
    for sentence in raw_sentences:
        if len(sentence) <= max_len:
            clauses.append(sentence)
            continue
        # Nếu câu quá dài, tách tiếp theo dấu phẩy để câu đầu phát sớm
        subparts = [p.strip() for p in re.split(r"(?<=,)\s+", sentence) if p.strip()]
        buf = ""
        for sub in subparts:
            if not buf:
                buf = sub
            elif len(buf) + 1 + len(sub) <= max_len:
                buf = f"{buf} {sub}"
            else:
                clauses.append(buf)
                buf = sub
        if buf:
            clauses.append(buf)
    return clauses
