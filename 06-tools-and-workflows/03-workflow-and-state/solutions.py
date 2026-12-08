"""Đáp án chuyển trạng thái nhỏ và hash draft."""

import hashlib


def next_state(status, event):
    """Map happy/review:created+validate_ok,validated+aggregate_ok,aggregated+draft_ready,awaiting_review+approve/reject,approved+publish_ok;cancel ở trạng thái đang mở kể cả blocked. Trả status mới;sai ValueError."""
    transitions = {
        ("created", "validate_ok"): "validated",
        ("validated", "aggregate_ok"): "aggregated",
        ("aggregated", "draft_ready"): "awaiting_review",
        ("awaiting_review", "approve"): "approved",
        ("awaiting_review", "reject"): "rejected",
        ("approved", "publish_ok"): "completed",
    }
    if event == "cancel" and status in {
        "created",
        "validated",
        "aggregated",
        "awaiting_review",
        "approved",
        "blocked",
    }:
        return "cancelled"
    if (status, event) not in transitions:
        raise ValueError("Cạnh không hợp lệ.")
    return transitions[(status, event)]


def report_hash(markdown):
    """Nhận str không trắng,trả SHA256 UTF-8 hex;không chứng minh nguồn đúng. Sai ValueError."""
    if not isinstance(markdown, str) or not markdown.strip():
        raise ValueError("Cần report không rỗng.")
    return hashlib.sha256(markdown.encode("utf-8")).hexdigest()
