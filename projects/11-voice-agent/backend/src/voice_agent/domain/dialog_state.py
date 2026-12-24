"""Máy trạng thái hội thoại (DialogState): gom slot đa lượt, giữ đúng xưng hô và chốt xác nhận bằng lời."""

import re
from typing import Dict, Optional

from voice_agent.domain.fixtures import APPOINTMENT_SLOTS
from voice_agent.domain.policy import (
    extract_order_id,
    extract_phone_number,
    normalize_spoken_transcript,
)

AFFIRMATIVE_PATTERNS = [
    r"^(?:đúng|đúng rồi|đúng vậy|chuẩn|ok|okay|ổn|đồng ý|xác nhận|vâng|dạ đúng|ừ|có|làm đi|tạo đi|đặt đi)\b",
    r"\b(?:đồng ý|xác nhận giúp|đúng rồi em|đặt luôn đi|tạo phiếu luôn|tạo giúp)\b",
]

NEGATIVE_PATTERNS = [
    r"^(?:không|hủy|thôi|sai rồi|nhầm rồi|để sau|khoan)\b",
    r"\b(?:không phải|hủy bỏ|đổi lại|sai số|nhầm mã)\b",
]


def default_dialog_state() -> Dict[str, Optional[str]]:
    return {
        "caller_pronoun": "anh chị",
        "active_intent": "general",
        "order_id": None,
        "customer_name": None,
        "phone": None,
        "slot": None,
        "reason": None,
        "pending_confirmation": None,
    }


def detect_pronoun(text: str, current: str = "anh chị") -> str:
    lowered = f" {text.casefold()} "
    # Ưu tiên phát hiện ngôi tự xưng của khách ("anh muốn", "giúp anh", "chị muốn", "giúp chị")
    if re.search(
        r"\b(?:anh muốn|anh cần|anh vừa|anh mua|anh tên|anh là|giúp anh|cho anh|của anh)\b",
        lowered,
    ):
        return "anh"
    if re.search(
        r"\b(?:chị muốn|chị cần|chị vừa|chị mua|chị tên|chị là|giúp chị|cho chị|của chị)\b",
        lowered,
    ):
        return "chị"
    return current


def extract_appointment_slot(text: str) -> Optional[str]:
    lowered = text.casefold()
    for slot in APPOINTMENT_SLOTS:
        if slot.casefold() in lowered:
            return slot
    day = "ngày kia" if ("ngày kia" in lowered or "mốt" in lowered) else "ngày mai"
    if re.search(r"\b(?:16|4\s*giờ\s*chiều|16\s*giờ|16h)\b", lowered):
        return "16:00 ngày mai"
    if re.search(r"\b(?:14|2\s*giờ\s*chiều|14\s*giờ|14h|chiều)\b", lowered):
        return f"14:00 {day}"
    if re.search(r"\b(?:0?9|9\s*giờ|9h|sáng)\b", lowered):
        return f"09:00 {day}"
    return None


def extract_customer_name(text: str) -> Optional[str]:
    match = re.search(
        r"(?:tên\s+là|tên|mình\s+là|anh\s+là|chị\s+là|tôi\s+là)\s+([A-ZÀ-Ỹa-zà-ỹ\s]{2,32}?)(?:,| số| sđt| điện thoại| muốn| đặt| kiểm|\.|!|\?|$)",
        text,
        flags=re.IGNORECASE,
    )
    if match:
        candidate = " ".join(match.group(1).strip().split())
        if 2 <= len(candidate) <= 40 and not re.search(r"\d", candidate):
            return candidate
    return None


def is_affirmative(text: str) -> bool:
    cleaned = text.strip().casefold()
    return any(re.search(pat, cleaned, re.IGNORECASE) for pat in AFFIRMATIVE_PATTERNS)


def is_negative(text: str) -> bool:
    cleaned = text.strip().casefold()
    return any(re.search(pat, cleaned, re.IGNORECASE) for pat in NEGATIVE_PATTERNS)


def update_dialog_state(prev_state: Optional[dict], raw_text: str) -> Dict[str, Optional[str]]:
    """Cập nhật DialogState từ lượt nói mới của khách (gom slot liên tục qua nhiều lượt)."""
    state = dict(default_dialog_state())
    if isinstance(prev_state, dict):
        state.update({k: prev_state.get(k, v) for k, v in state.items()})

    text = normalize_spoken_transcript(raw_text)
    lowered = text.casefold()

    state["caller_pronoun"] = detect_pronoun(text, state.get("caller_pronoun") or "anh chị")

    # Nếu đang chờ xác nhận mà khách hủy/đổi -> xóa trạng thái chờ xác nhận
    if state.get("pending_confirmation") and is_negative(text):
        state["pending_confirmation"] = None

    # Phát hiện intent mới bằng pattern tiếng Việt tự nhiên (linh hoạt theo cách nói đời thường)
    if re.search(
        r"đặt\s*lịch|lịch\s*hẹn|hẹn\s*(?:lịch|kỹ\s*thuật|bảo\s*hành|thợ)|kỹ\s*thuật\s*viên|sửa\s*chữa",
        lowered,
    ):
        state["active_intent"] = "booking"
    elif re.search(
        r"hoàn\s*tiền|trả\s*(?:lại|hàng)|trừ\s*(?:tiền\s*2|trùng|2\s*lần)|rách|hỏng",
        lowered,
    ):
        state["active_intent"] = "refund"
    elif re.search(
        r"tra\s*(?:cứu)?\s*(?:mã\s*)?đơn|kiểm\s*tra\s*đơn|xem\s*(?:lại\s*)?đơn|tình\s*trạng\s*đơn|đơn\s*hàng|mã\s*đơn",
        lowered,
    ):
        if state.get("active_intent") != "refund":
            state["active_intent"] = "order_lookup"
    elif re.search(
        r"chính\s*sách|quy\s*định|giờ\s*làm\s*việc|mấy\s*giờ|giao\s*hàng|bảo\s*hành|đổi\s*trả",
        lowered,
    ):
        state["active_intent"] = "policy"

    # Trích xuất & cập nhật các slot bền vững
    oid = extract_order_id(text)
    if oid:
        if state.get("order_id") != oid and state.get("pending_confirmation") == "refund":
            state["pending_confirmation"] = None
        state["order_id"] = oid
        if state["active_intent"] == "general":
            state["active_intent"] = "order_lookup"

    phone = extract_phone_number(text)
    if phone:
        state["phone"] = phone

    slot = extract_appointment_slot(text)
    if slot:
        state["slot"] = slot
        if state["active_intent"] == "general" and not oid:
            state["active_intent"] = "booking"

    name = extract_customer_name(text)
    if name:
        state["customer_name"] = name

    if state["active_intent"] in ("booking", "refund") and len(text) >= 12:
        if not is_affirmative(text) and not is_negative(text):
            state["reason"] = text[:200]

    return state
