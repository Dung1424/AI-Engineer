"""Bài tự làm;đọc docstring và thử số nhỏ trước."""

import hashlib


def next_state(status, event):
    """Map happy/review:created+validate_ok,validated+aggregate_ok,aggregated+draft_ready,awaiting_review+approve/reject,approved+publish_ok;cancel ở trạng thái đang mở kể cả blocked. Trả status mới;sai ValueError."""
    raise NotImplementedError("Tự viết next_state theo docstring.")


def report_hash(markdown):
    """Nhận str không trắng,trả SHA256 UTF-8 hex;không chứng minh nguồn đúng. Sai ValueError."""
    raise NotImplementedError("Tự viết report_hash theo docstring.")
